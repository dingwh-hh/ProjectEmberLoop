#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AC 判据执行器（《游戏自动化-完整方案》§12.7）。

职责：
  1. 读取 AC 清单（--manifest）：AC 条目数组，或含 ac / acs / entries / items 数组字段的对象
     （合并清单里的 retired 等元字段忽略；条目字段见 §12.7.2）。
  2. 白名单（§12.9 红线 3）：只执行清单顶层 allowed_commands 列出的命令（去首尾空白后整串相等）；
     allowed_commands 缺失或命令未列入 → 不执行、按 fail 处理，并在
     docs/evidence/scheduler/audit.jsonl 追加一条 decision=deny、policy_denied=1 的审计记录。
  3. 逐条在仓库根执行 entry.command（Windows 走 powershell -Command，其它平台走 sh -c）。
  4. 从 stdout + stderr 解析 `key= value` / `key=value` 输出键值。
     反制 ①：只认输出值不认退出码——退出码只记录（exit_code），pass / fail 只由 expect 判定；
     期望键在输出中找不到 = 输出格式不符，按 fail 处理。
  5. 按 entry.expect（{key, op, value}）比较，落盘：
       - verdicts JSON（--out）：数组，每个元素是 §12.7 的 verdict 记录（字段与
         scheduler/spec/run.schema.json 的 $defs.verdict 一致）；同一 ac_id 旧记录进 history；
       - 原始输出证据：docs/evidence/scheduler/<ac_id>-<run_id>.txt（--evidence-dir 可覆盖；
         文件名含 run_id，同一 ac_id 重跑不会覆盖前一次证据）。
     ac_rev = 条目内容短哈希（条目已带 rev 字段时直接沿用；否则按条目全部内容算 7 位 sha256）。
  6. stdout 固定两行（供 CLI / 调度器解析），逐条明细走 stderr：
       verdict= pass|fail
       task_status= done|failed

用法：
  python scheduler/verify.py --manifest scheduler/spec/ac.manifest.json \
      --out docs/evidence/scheduler/verdicts-selfcheck.json

退出码：0 = 判据已执行完毕（结果看 stdout 的 verdict= / task_status=）；
        2 = 用法错误或 manifest 不可读 / 不合法。
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_EVIDENCE_DIR = "docs/evidence/scheduler"
DEFAULT_TIMEOUT_S = 600.0
DEFAULT_TASK_ID = "T-verify"
DEFAULT_SOURCE = "scheduler/spec/ac.manifest.json"

_INT_RE = re.compile(r"^[+-]?\d+$")
_FLOAT_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?$")

# `key= value` / `key=value`：键为标识符；值取方括号数组、花括号对象、引号字符串或首个空白前 token。
# 用 [ \t]* 而非 \s*，避免跨行把下一行内容当成值。
_KV_RE = re.compile(
    r"(?<![\w.-])([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*"
    r"(?:(\[[^\]\r\n]*\]|\{[^}\r\n]*\}|\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s]+))?"
)


class ManifestError(Exception):
    """清单不可读或结构不合法。"""


# --------------------------------------------------------------------------- #
# 输出解析与断言比较
# --------------------------------------------------------------------------- #

def decode_bytes(data: bytes | None) -> str:
    """子进程输出字节解码（BOM → UTF-8 → GBK → CP1252 → 替换），换行统一成 LF。"""
    if not data:
        return ""
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        text = data.decode("utf-16", errors="replace")
    else:
        text = ""
        for enc in ("utf-8", "gbk", "cp1252"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            text = data.decode("utf-8", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def coerce_value(raw: str) -> Any:
    """把输出里的值 token 转成类型化值：bool / None / 数字 / 列表 / 对象 / 字符串。"""
    s = raw.strip()
    if s == "":
        return ""
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low == "null" or s == "None":
        return None
    if s[0] == "[" and s[-1] == "]":
        inner = s[1:-1].strip()
        if not inner:
            return []
        try:
            return json.loads(s)
        except ValueError:
            items: list[Any] = []
            for part in inner.split(","):
                t = part.strip()
                if t == "":
                    continue
                if len(t) >= 2 and t[0] == t[-1] and t[0] in ("'", '"'):
                    items.append(t[1:-1])
                else:
                    items.append(coerce_value(t))
            return items
    if s[0] == "{" and s[-1] == "}":
        try:
            return json.loads(s)
        except ValueError:
            return s
    if _INT_RE.match(s):
        return int(s)
    if _FLOAT_RE.match(s):
        return float(s)
    return s


def parse_kv(text: str) -> dict[str, Any]:
    """从任意文本提取全部 key= value 键值；同名键后出现的覆盖先出现的。"""
    observed: dict[str, Any] = {}
    for m in _KV_RE.finditer(text):
        key = m.group(1)
        raw = m.group(2)
        observed[key] = "" if raw is None else coerce_value(raw)
    return observed


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low == "true":
            return True
        if low == "false":
            return False
    return None


def _as_number(value: Any) -> float | int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        t = value.strip()
        if _INT_RE.match(t):
            return int(t)
        if _FLOAT_RE.match(t):
            return float(t)
    return None


def values_equal(got: Any, want: Any) -> bool:
    """类型宽松相等：bool 归一、数字与数字字符串按数值比、列表逐项比、其余字符串形态比。"""
    got_b, want_b = _as_bool(got), _as_bool(want)
    if got_b is not None and want_b is not None:
        return got_b == want_b
    got_n, want_n = _as_number(got), _as_number(want)
    if got_n is not None and want_n is not None:
        return got_n == want_n
    if isinstance(got, list) or isinstance(want, list):
        got_l = got if isinstance(got, list) else [got]
        want_l = want if isinstance(want, list) else [want]
        return len(got_l) == len(want_l) and all(
            values_equal(a, b) for a, b in zip(got_l, want_l)
        )
    if isinstance(got, dict) or isinstance(want, dict):
        return got == want
    return got == want or str(got) == str(want)


def _compare_order(got: Any, want: Any, op: str) -> bool:
    got_n, want_n = _as_number(got), _as_number(want)
    if got_n is None or want_n is None:
        return False
    if op == ">":
        return got_n > want_n
    if op == ">=":
        return got_n >= want_n
    if op == "<":
        return got_n < want_n
    return got_n <= want_n


def _contains(container: Any, item: Any) -> bool:
    if isinstance(container, list):
        return any(values_equal(x, item) for x in container)
    if isinstance(container, str):
        return str(item) in container
    return str(item) in str(container)


def evaluate_expect(observed: dict[str, Any], expect: Any) -> tuple[bool, str]:
    """按 expect 判定 observed。返回 (是否达标, 人类可读的判定说明)。

    expect 为 {key, op, value}；防御性支持 expect 为数组（全部达标才算达标）。
    op：== / != / > / >= / < / <= / contains（观测值包含期望值）/ in（观测值属于期望列表）/
        matches（正则）。
    """
    if isinstance(expect, list):
        ok_all = True
        details: list[str] = []
        for item in expect:
            ok, detail = evaluate_expect(observed, item)
            ok_all = ok_all and ok
            details.append(detail)
        return ok_all, "; ".join(details)
    if not isinstance(expect, dict):
        return False, "expect 不是对象（输出格式不符按 fail 处理）"
    key = expect.get("key")
    op = expect.get("op", "==")
    want = expect.get("value")
    if not isinstance(key, str) or key == "":
        return False, "expect.key 缺失"
    if not isinstance(op, str) or op == "":
        return False, "expect.op 缺失"
    if key not in observed:
        return False, f"输出中未找到键 {key}（输出格式不符按 fail 处理）"
    got = observed[key]
    if op == "==":
        ok = values_equal(got, want)
    elif op == "!=":
        ok = not values_equal(got, want)
    elif op in (">", ">=", "<", "<="):
        ok = _compare_order(got, want, op)
    elif op == "contains":
        ok = _contains(got, want)
    elif op == "in":
        ok = _contains(want, got)
    elif op == "matches":
        try:
            ok = re.search(str(want), str(got)) is not None
        except re.error:
            ok = False
    else:
        return False, f"未知比较符 {op}"
    verdict_word = "OK" if ok else "MISMATCH"
    return ok, f"{key}: got={got!r} {op} want={want!r} -> {verdict_word}"


# --------------------------------------------------------------------------- #
# 清单加载与条目辅助
# --------------------------------------------------------------------------- #

def load_manifest_doc(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """读 AC 清单与 allowed_commands 白名单（§12.9 红线 3）。

    返回 (entries, allowed_commands)。allowed_commands 只认清单顶层数组；
    缺失时返回空列表（fail-closed：白名单为空 = 任何命令都不执行）。
    """
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ManifestError(f"无法读取 manifest {path}: {exc}") from exc
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise ManifestError(f"manifest 不是合法 JSON: {exc}") from exc

    allowed_raw = data.get("allowed_commands") if isinstance(data, dict) else None
    allowed: list[str] = []
    if isinstance(allowed_raw, list):
        allowed = [x.strip() for x in allowed_raw if isinstance(x, str) and x.strip()]

    entries: Any = None
    if isinstance(data, list):
        entries = data
    elif isinstance(data, dict):
        for key in ("ac", "acs", "entries", "items", "manifest", "ac_list", "records"):
            candidate = data.get(key)
            if isinstance(candidate, list):
                entries = candidate
                break
        if entries is None:
            for candidate in data.values():
                if (
                    isinstance(candidate, list)
                    and candidate
                    and all(isinstance(x, dict) and "id" in x for x in candidate)
                ):
                    entries = candidate
                    break
        if entries is None and "id" in data and "command" in data:
            entries = [data]
    if entries is None:
        raise ManifestError("manifest 结构无法识别：既不是 AC 数组，也没有 ac/acs/entries/items 数组字段")
    if not all(isinstance(e, dict) for e in entries):
        raise ManifestError("manifest 数组元素必须都是 JSON 对象")
    return entries, allowed


def load_manifest(path: Path) -> list[dict[str, Any]]:
    """读 AC 清单条目（兼容旧调用方；白名单用 load_manifest_doc）。"""
    return load_manifest_doc(path)[0]


def command_allowed(command: str, allowed_commands: list[str]) -> bool:
    """命令是否在白名单内：去首尾空白后整串相等（不允许模型临时拼命令绕过清单）。"""
    cmd = command.strip()
    if not cmd:
        return False
    return any(cmd == item for item in allowed_commands)


def entry_rev(entry: dict[str, Any]) -> str:
    """AC 条目内容短哈希（§12.7.4）：条目自带 rev 时沿用，否则按条目全部内容（除 rev）算 7 位 sha256。"""
    existing = entry.get("rev")
    if isinstance(existing, str) and existing:
        return existing
    payload = {k: v for k, v in entry.items() if k != "rev"}
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:7]


def entry_source(entry: dict[str, Any]) -> str:
    """verdict.source 必须是字符串（run.schema.json）；清单里 source 为对象时压成 doc#Lline。"""
    src = entry.get("source")
    if isinstance(src, str) and src:
        return src
    if isinstance(src, dict):
        doc = src.get("doc") or src.get("path")
        line = src.get("line")
        if isinstance(doc, str) and doc:
            return f"{doc}#L{line}" if line not in (None, "") else doc
        kind = src.get("kind")
        if isinstance(kind, str) and kind:
            return f"kind={kind}"
    return DEFAULT_SOURCE


def safe_filename(name: str) -> str:
    """把 ac_id 转成可用文件名（只保留字母数字与 ._-）。"""
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name).strip("._")
    return cleaned or "AC"


# --------------------------------------------------------------------------- #
# 环境：git build 信息、run_id、命令执行
# --------------------------------------------------------------------------- #

def _git(root: Path, args: list[str]) -> str | None:
    try:
        cp = subprocess.run(
            ["git", *args],
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if cp.returncode != 0:
        return None
    return decode_bytes(cp.stdout).strip()


DIRTY_EXCLUDED_PREFIXES = ("docs/evidence/", ".delegations/")


def _is_dirty_status_line(line: str) -> bool:
    """git status --porcelain 单行是否构成 dirty：排除 docs/evidence/** 与 .delegations/**。"""
    if len(line) < 3:
        return False
    path = line[2:].lstrip()  # 跳过 XY 状态列（首行可能已被整体 strip 掉前导空格）
    if " -> " in path:  # 重命名/复制行取新路径
        path = path.split(" -> ", 1)[1]
    if len(path) >= 2 and path[0] == '"' and path[-1] == '"':
        path = path[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    norm = path.replace("\\", "/")
    return bool(norm) and not any(norm.startswith(prefix) for prefix in DIRTY_EXCLUDED_PREFIXES)


def git_build(root: Path) -> dict[str, Any]:
    """build = {head: git 短 sha, dirty: git status --porcelain -uall 排除 docs/evidence/** 与 .delegations/** 后是否非空}；
    非 git 仓库 head=unknown。"""
    head = _git(root, ["rev-parse", "--short=7", "HEAD"])
    status = _git(root, ["status", "--porcelain", "-uall"])
    dirty = bool(status) and any(_is_dirty_status_line(line) for line in status.splitlines())
    return {
        "head": head if head else "unknown",
        "dirty": dirty,
    }


def next_run_id(search_dirs: list[Path], date_str: str, extra_ids: list[str]) -> str:
    """生成 run-<YYYY-MM-DD>-NNN：扫描证据目录、输出目录的已用文件名与已有 verdicts 的 run_id，取最大 +1。"""
    pat = re.compile(rf"run-{re.escape(date_str)}-(\d+)")
    seq = 0
    for directory in search_dirs:
        try:
            children = list(directory.iterdir()) if directory.is_dir() else []
        except OSError:
            continue
        for child in children:
            m = pat.search(child.name)
            if m:
                seq = max(seq, int(m.group(1)))
    for run_id in extra_ids:
        m = pat.search(run_id)
        if m:
            seq = max(seq, int(m.group(1)))
    return f"run-{date_str}-{seq + 1:03d}"


@dataclass
class CmdResult:
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int
    timed_out: bool = False
    launch_error: str | None = None


def _kill_tree(proc: subprocess.Popen[bytes]) -> None:
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
                check=False,
            )
            return
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        proc.kill()
    except OSError:
        pass


def run_command(command: str, cwd: Path, timeout_s: float) -> CmdResult:
    """在仓库根执行一条判据命令，捕获 stdout / stderr / 退出码 / 耗时。"""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"  # 让 python 子命令输出可稳定按 UTF-8 解码
    env.setdefault("PYTHONUTF8", "1")

    if os.name == "nt":
        shell = shutil.which("powershell") or shutil.which("pwsh") or "powershell"
        argv = [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", command]
    else:
        shell = shutil.which("bash") or "/bin/sh"
        argv = [shell, "-c", command]

    started = time.perf_counter()

    def elapsed_ms() -> int:
        return int(round((time.perf_counter() - started) * 1000))

    try:
        proc = subprocess.Popen(
            argv,
            cwd=str(cwd),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as exc:
        return CmdResult(-1, "", "", elapsed_ms(), launch_error=f"无法启动命令: {exc}")

    try:
        out_b, err_b = proc.communicate(timeout=timeout_s)
        return CmdResult(proc.returncode if proc.returncode is not None else -1,
                         decode_bytes(out_b), decode_bytes(err_b), elapsed_ms())
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        try:
            out_b, err_b = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            out_b, err_b = b"", b""
        stderr = decode_bytes(err_b) + f"\n[verify] 命令超时（>{timeout_s:g}s），已终止进程树"
        return CmdResult(-1, decode_bytes(out_b), stderr, elapsed_ms(), timed_out=True)


# --------------------------------------------------------------------------- #
# 单条 AC 执行与证据落盘
# --------------------------------------------------------------------------- #

@dataclass
class RunContext:
    root: Path
    evidence_dir: Path
    run_id: str
    task_id: str
    timeout_s: float
    build: dict[str, Any]
    ran_at: str
    allowed_commands: list[str]


def _append_policy_audit(root: Path, record: dict[str, Any]) -> str:
    """追加策略审计到 docs/evidence/scheduler/audit.jsonl；返回相对仓库根的路径。"""
    audit_file = root / "docs" / "evidence" / "scheduler" / "audit.jsonl"
    try:
        audit_file.parent.mkdir(parents=True, exist_ok=True)
        with audit_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        return _output_ref(audit_file, root)
    except OSError:
        return "docs/evidence/scheduler/audit.jsonl"


def _output_ref(evidence_file: Path, root: Path) -> str:
    try:
        return evidence_file.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return evidence_file.resolve().as_posix()


def _write_evidence(
    evidence_file: Path,
    verdict: dict[str, Any],
    check_detail: str,
    extra_note: str | None,
    stdout: str,
    stderr: str,
) -> None:
    lines: list[str] = [
        f"AC: {verdict['ac_id']}",
        f"result: {verdict['result']}",
        f"run_id: {verdict['run_id']}",
        f"ac_rev: {verdict['ac_rev']}",
        f"executed_by_task: {verdict['executed_by_task']}",
        f"owner_group: {verdict['owner_group']}",
        f"ran_at: {verdict['ran_at']}",
        f"build: head={verdict['build']['head']} dirty={str(verdict['build']['dirty']).lower()}",
        f"command: {verdict['command']}",
        f"expect: {json.dumps(verdict['expect'], ensure_ascii=False)}",
        f"check: {check_detail}",
    ]
    if extra_note:
        lines.append(f"note: {extra_note}")
    lines.extend(
        [
            f"exit_code: {verdict['exit_code']}",
            f"duration_ms: {verdict['duration_ms']}",
            f"observed: {json.dumps(verdict['observed'], ensure_ascii=False)}",
            "",
            "--- stdout ---",
            stdout.rstrip("\n"),
            "",
            "--- stderr ---",
            stderr.rstrip("\n"),
            "",
        ]
    )
    evidence_file.parent.mkdir(parents=True, exist_ok=True)
    evidence_file.write_text("\n".join(lines), encoding="utf-8")


def verify_entry(entry: dict[str, Any], ctx: RunContext, index: int) -> tuple[dict[str, Any], bool]:
    """执行一条 AC：白名单预检 → 跑命令 → 解析输出 → 按 expect 判定 → 写证据。

    返回 (verdict 记录, 是否触发 policy_denied)。
    """
    raw_id = entry.get("id")
    ac_id = raw_id.strip() if isinstance(raw_id, str) and raw_id.strip() else f"AC-INVALID-{index}"

    command = entry.get("command")
    command_text = command if isinstance(command, str) else ("" if command is None else json.dumps(command, ensure_ascii=False))
    expect = entry.get("expect")
    expect_normalized: Any = expect if isinstance(expect, (dict, list)) else {
        "key": "",
        "op": "==",
        "value": None,
    }

    verdict: dict[str, Any] = {
        "ac_id": ac_id,
        "result": "fail",
        "executed_by_task": ctx.task_id,
        "owner_group": str(entry.get("group") or "G-UNKNOWN"),
        "ac_rev": entry_rev(entry),
        "run_id": ctx.run_id,
        "build_head": ctx.build["head"],
        "ran_at": ctx.ran_at,
        "output_ref": "",
        "source": entry_source(entry),
        "command": command_text,
        "expect": expect_normalized,
        "exit_code": -1,
        "observed": {},
        "build": {"head": ctx.build["head"], "dirty": ctx.build["dirty"]},
        "duration_ms": 0,
    }

    evidence_file = ctx.evidence_dir / f"{safe_filename(ac_id)}-{safe_filename(ctx.run_id)}.txt"
    verdict["output_ref"] = _output_ref(evidence_file, ctx.root)

    # 结构预检：command / expect 缺失时仍逐条给出 verdict（fail），不因单条坏条目中断整批。
    precheck_note: str | None = None
    if not isinstance(command, str) or not command.strip():
        precheck_note = "条目缺少 command，无法执行（按 fail 处理）"
    elif not isinstance(expect, (dict, list)):
        precheck_note = "条目 expect 不是 {key, op, value} 对象（按 fail 处理）"

    if precheck_note is not None:
        verdict["observed"] = {}
        verdict["exit_code"] = -1
        verdict["duration_ms"] = 0
        _write_evidence(evidence_file, verdict, precheck_note, precheck_note, "", "")
        return verdict, False

    # 红线 3（§12.9）：未列入 manifest.allowed_commands 的命令不执行，按 fail 处理并写审计。
    cmd_text = command.strip()
    if not command_allowed(cmd_text, ctx.allowed_commands):
        audit_ref = _append_policy_audit(
            ctx.root,
            {
                "ts": ctx.ran_at,
                "event": "policy",
                "rule": "allowed_commands",
                "task_id": ctx.task_id,
                "ac_id": ac_id,
                "run_id": ctx.run_id,
                "action": "shell",
                "resource": cmd_text,
                "decision": "deny",
                "policy_denied": 1,
                "reason": "command_not_in_allowed_commands",
            },
        )
        detail = "policy_denied: 命令不在 manifest.allowed_commands 白名单，未执行（按 fail 处理）"
        note = f"policy_denied= 1; rule=allowed_commands; audit={audit_ref}"
        verdict["observed"] = {}
        verdict["exit_code"] = -1
        verdict["duration_ms"] = 0
        _write_evidence(evidence_file, verdict, detail, note, "", "")
        return verdict, True

    result = run_command(cmd_text, ctx.root, ctx.timeout_s)
    verdict["exit_code"] = result.exit_code
    verdict["duration_ms"] = result.duration_ms

    combined = result.stdout + ("\n" if result.stdout and not result.stdout.endswith("\n") else "")
    combined += result.stderr
    observed = parse_kv(combined)
    verdict["observed"] = observed

    if result.launch_error:
        ok, detail = False, result.launch_error
    else:
        ok, detail = evaluate_expect(observed, expect)
    verdict["result"] = "pass" if ok else "fail"

    note_parts: list[str] = []
    if result.timed_out:
        note_parts.append(f"timeout>{ctx.timeout_s:g}s")
    if result.launch_error:
        note_parts.append(result.launch_error)
    if not observed:
        note_parts.append("输出未解析到任何 key= value 键值（输出格式不符按 fail 处理）")
    if result.exit_code != 0:
        note_parts.append(f"exit_code={result.exit_code}（退出码只作辅助，不参与判定）")
    note = "; ".join(note_parts) or None

    _write_evidence(evidence_file, verdict, detail, note, result.stdout, result.stderr)
    return verdict, False


# --------------------------------------------------------------------------- #
# verdicts 落盘：同 ac_id 旧条进 history
# --------------------------------------------------------------------------- #

def load_previous_verdicts(out_path: Path) -> dict[str, dict[str, Any]]:
    """读已有 verdicts 文件（数组或 {verdicts: [...]}），返回 ac_id → 最近一条。"""
    if not out_path.is_file():
        return {}
    try:
        data = json.loads(out_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    items: Any = data
    if isinstance(data, dict):
        items = data.get("verdicts", [])
    if not isinstance(items, list):
        return {}
    previous: dict[str, dict[str, Any]] = {}
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("ac_id"), str):
            previous[item["ac_id"]] = item
    return previous


def merge_history(verdicts: list[dict[str, Any]], previous: dict[str, dict[str, Any]]) -> None:
    """同一 ac_id 的旧 verdict 追加进新记录的 history（只追加不删除，旧→新顺序）。"""
    for verdict in verdicts:
        old = previous.get(verdict["ac_id"])
        if not old:
            continue
        history = list(old.get("history") or []) if isinstance(old.get("history"), list) else []
        history.append({k: v for k, v in old.items() if k != "history"})
        verdict["history"] = history


# --------------------------------------------------------------------------- #
# CLI 入口
# --------------------------------------------------------------------------- #

def _resolve_input(value: str, root: Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    cwd_path = Path.cwd() / path
    if cwd_path.exists():
        return cwd_path
    return root / path


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="verify.py",
        description="AC 判据执行器（§12.7）：跑命令、按 expect 解析输出值、写 verdicts 与证据。",
    )
    parser.add_argument("--manifest", required=True, help="AC 清单路径（ac.manifest.json 或其分片/样本）")
    parser.add_argument("--out", required=True, help="verdicts JSON 输出路径")
    parser.add_argument(
        "--task-id",
        default=os.environ.get("SCHEDULER_TASK_ID", DEFAULT_TASK_ID),
        help=f"写入 executed_by_task 的任务 id（默认 {DEFAULT_TASK_ID}，可用环境变量 SCHEDULER_TASK_ID）",
    )
    parser.add_argument("--run-id", default=None, help="本次运行 id；缺省自动生成 run-<日期>-<序号>")
    parser.add_argument(
        "--evidence-dir",
        default=DEFAULT_EVIDENCE_DIR,
        help=f"原始输出证据目录（相对仓库根，默认 {DEFAULT_EVIDENCE_DIR}）",
    )
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, help="单条命令超时秒数")
    parser.add_argument("--root", default=None, help="仓库根（缺省为 verify.py 所在工作区根）")
    return parser.parse_args(argv)


def _configure_stdio() -> None:
    """stdout / stderr 固定 UTF-8，避免 Windows 控制台代码页把中文与 key= value 行编坏。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    args = parse_args(argv)
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent

    manifest_path = _resolve_input(args.manifest, root)
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = Path.cwd() / out_path
    evidence_dir = Path(args.evidence_dir)
    if not evidence_dir.is_absolute():
        evidence_dir = root / evidence_dir

    try:
        entries, allowed_commands = load_manifest_doc(manifest_path)
    except ManifestError as exc:
        print(f"[verify] {exc}", file=sys.stderr)
        print("verdict= fail")
        print("task_status= failed")
        return 2

    now = _dt.datetime.now().astimezone()
    previous = load_previous_verdicts(out_path)
    previous_run_ids = [str(item.get("run_id", "")) for item in previous.values()]
    run_id = args.run_id or next_run_id(
        [evidence_dir, out_path.parent], now.strftime("%Y-%m-%d"), previous_run_ids
    )
    ctx = RunContext(
        root=root,
        evidence_dir=evidence_dir,
        run_id=run_id,
        task_id=args.task_id,
        timeout_s=args.timeout,
        build=git_build(root),
        ran_at=now.isoformat(timespec="seconds"),
        allowed_commands=allowed_commands,
    )

    print(
        f"[verify] run_id={run_id} manifest={manifest_path} ac_count={len(entries)} "
        f"allowed_commands={len(allowed_commands)} "
        f"build_head={ctx.build['head']} dirty={str(ctx.build['dirty']).lower()}",
        file=sys.stderr,
    )
    if not allowed_commands:
        print("[verify] manifest 未声明 allowed_commands（白名单为空：全部判据按 policy_denied 处理）", file=sys.stderr)

    verdicts: list[dict[str, Any]] = []
    policy_denied = 0
    for index, entry in enumerate(entries, start=1):
        verdict, denied = verify_entry(entry, ctx, index)
        verdicts.append(verdict)
        if denied:
            policy_denied += 1
        detail = f"exit_code={verdict['exit_code']} duration_ms={verdict['duration_ms']}"
        if denied:
            detail += " policy_denied=1"
        print(
            f"[verify] {index}/{len(entries)} {verdict['ac_id']} result={verdict['result']} {detail} "
            f"evidence={verdict['output_ref']}",
            file=sys.stderr,
        )

    merge_history(verdicts, previous)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(verdicts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    failed = [v["ac_id"] for v in verdicts if v["result"] != "pass"]
    all_ok = bool(verdicts) and not failed
    if not verdicts:
        print("[verify] manifest 里没有 AC 条目：无输出值可判定，按 fail 处理", file=sys.stderr)
    else:
        print(f"[verify] out={out_path} pass={len(verdicts) - len(failed)} fail={len(failed)}", file=sys.stderr)
        if failed:
            print(f"[verify] failed_ac= {json.dumps(failed, ensure_ascii=False)}", file=sys.stderr)
    if policy_denied:
        print(f"[verify] policy_denied= {policy_denied}", file=sys.stderr)

    print(f"verdict= {'pass' if all_ok else 'fail'}")
    print(f"task_status= {'done' if all_ok else 'failed'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
