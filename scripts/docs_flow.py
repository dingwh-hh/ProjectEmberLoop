#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs_flow.py — ProjectEmberLoop 语雀文档流程封装（阶段 6 文档产出接入）。

封装语雀新库 dingwh-0ud9t/rvo321（ProjectEmberLoop）的写入 / 状态 / 归档流程，
按 workflow-doc-format v1.0 执行：先拉取留备份 → 本地修改 → 整篇回写 → 立即读回复核。
永不删除语雀文档；不触碰 Handbook/Prompts 区。

用法（在仓库根 ProjectEmberLoop 下执行）：
    python scripts/docs_flow.py pull <slug>
    python scripts/docs_flow.py push <slug> <local.md>
    python scripts/docs_flow.py set-status <slug> <状态> --column <Idea|Pending|Finished> [--confirm]
    python scripts/docs_flow.py archive <slug> [--confirm] [--user-exempt] [--exempt-reason "..."]
    python scripts/docs_flow.py import-ac <slug> [--format full|brief] [--kind design] [--group G-XXX]
                                         [--layer L4] [--out <path>] [--execute]

子命令说明：
  pull <slug>
      拉取语雀最新正文到 .cache/yuque/<slug>.md（文件头注明「缓存，以语雀为准」），
      并在 .cache/yuque/<slug>.bak.md 留备份（有旧缓存时备份旧缓存，否则备份本次远端快照）。
  push <slug> <local.md>
      读取本地文件（自动去掉缓存头）整篇回写语雀；回写前把「回写前的远端旧正文」备份到
      <slug>.bak.md（不是复制本地已改缓存）。回写后立即读回正文逐字比对，完全一致才成功，
      不一致退出码 4。
  set-status <slug> <状态> --column <栏>
      状态仅允许：草稿 / 评审中 / 已完成 / 已归档；分栏仅允许：Idea / Pending / Finished。
      状态与分栏映射固定：草稿→Idea，评审中→Pending，已完成→Pending，已归档→Finished；
      状态与分栏在同一次命令内一起更新并复核。置「已完成」或「已归档」必须显式 --confirm。
      置「已归档」与 archive 走同一套归档前置检查（Open 为空、验证债清或用户豁免、
      关联文档引用已更新），不得绕过。常青文档（wiki-* / workflow-*）不可改状态。
      移栏失败或复核失败时自动回滚正文状态并尽量恢复原分栏，避免半完成。
  archive <slug>
      归档前逐项检查：仅设计文档（<域>- 前缀且头部有 所属域）、### Open 为空、
      验证债已清或用户豁免（--user-exempt）、关联文档引用已更新、--confirm 已提供。
      任一不满足 → 拒绝并输出原因，退出码 3，文档状态与分栏不变；永不删除文档。
      全部满足 → 状态改「已归档」并移入 Finished，一次完成并复核（失败自动回滚）。
  import-ac <slug>
      读取 .cache/yuque/<slug>.md 的验收表，默认只输出等价命令
      `node .opencode/plugins/scheduler/cli.mjs ac import --doc ...`，不写任何文件、不入库；
      加 --execute 才生成 body-only 临时文件并实际执行入库。

退出码：
  0  成功（push 含读回复核逐字一致；set-status / archive 含状态与分栏复核）
  1  运行错误（语雀 API 失败、文件读取失败等）
  2  参数错误（非法状态 / 非法分栏 / 状态与分栏不匹配）
  3  前置条件拒绝（archive 条件不满足、set-status 置已归档条件不满足、缺 --confirm、缓存不存在等）
  4  读回复核失败或移栏失败（push 正文与本地不一致，或状态 / 分栏复核失败；已尽力回滚）

环境变量：
  YUQUE_NAMESPACE   覆盖默认语雀库（默认 dingwh-0ud9t/rvo321）
  YUQUE_SKILL_DIR   覆盖 yuque-skill/scripts 目录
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
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = REPO_ROOT / ".cache" / "yuque"
DEFAULT_NAMESPACE = os.environ.get("YUQUE_NAMESPACE", "dingwh-0ud9t/rvo321")
REPO_TITLE = "ProjectEmberLoop"
SKILL_DIR = Path(
    os.environ.get("YUQUE_SKILL_DIR")
    or (Path.home() / ".agents" / "skills" / "yuque-skill" / "scripts")
)
CLI_MJS = REPO_ROOT / ".opencode" / "plugins" / "scheduler" / "cli.mjs"

STATUSES = ("草稿", "评审中", "已完成", "已归档")
STATUS_COLUMN = {"草稿": "Idea", "评审中": "Pending", "已完成": "Pending", "已归档": "Finished"}
COLUMNS = ("Idea", "Pending", "Finished")
DOMAINS = ("system", "gameplay", "combat", "ui", "art", "numeric", "level")
LEGACY_SPEC_SLUGS = (
    "workflow-iteration-protocol",
    "workflow-iteration-prompt-templates",
    "workflow-doc-format",
)
VERIFY_DEBT_MARKERS = ("待 CI 验证", "待人工看截图", "未覆盖（待人工", "验证债未清")
CACHE_MARK = "缓存，以语雀为准"


def _client():
    if str(SKILL_DIR) not in sys.path:
        sys.path.insert(0, str(SKILL_DIR))
    try:
        from yuque_client import YuqueClient, YuqueError  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise SystemExit(f"无法加载语雀客户端（{SKILL_DIR}）：{exc}")
    return YuqueClient(), YuqueError


def _out(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now_iso() -> str:
    return _dt.datetime.now().astimezone().isoformat(timespec="seconds")


def _today() -> str:
    return _dt.date.today().isoformat()


def _cache_paths(slug: str):
    return CACHE_DIR / f"{slug}.md", CACHE_DIR / f"{slug}.bak.md"


def _build_cache_text(slug: str, body: str, updated_at: str = "") -> str:
    header = [
        "<!--",
        CACHE_MARK,
        f"来源库：{DEFAULT_NAMESPACE}（{REPO_TITLE}）",
        f"文档：{slug}",
        f"语雀 updated_at：{updated_at or '未知'}",
        f"抓取时间：{_now_iso()}",
        "-->",
        "",
        "",
    ]
    return "\n".join(header) + body


def strip_cache_header(text: str) -> str:
    """去掉 .cache/yuque 缓存文件头，返回正文（与语雀正文逐字对应）。"""
    if text.startswith("\ufeff"):
        text = text[1:]
    if text.startswith("<!--") and CACHE_MARK in text.split("-->", 1)[0]:
        end = text.find("-->")
        rest = text[end + 3:]
        for sep in ("\r\n\r\n", "\n\n", "\r\n", "\n"):
            if rest.startswith(sep):
                return rest[len(sep):]
        return rest
    return text


def _write_remote_backup(slug: str, remote_body: str, updated_at: str) -> Path:
    """把远端旧正文写入 <slug>.bak.md（带缓存头）。"""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _, bak = _cache_paths(slug)
    bak.write_text(_build_cache_text(slug, remote_body, updated_at), encoding="utf-8", newline="")
    return bak


def _write_pull_backup(slug: str, existing_cache: Path | None, remote_body: str, updated_at: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    _, bak = _cache_paths(slug)
    if existing_cache and existing_cache.is_file():
        shutil.copyfile(existing_cache, bak)
    else:
        bak.write_text(_build_cache_text(slug, remote_body, updated_at), encoding="utf-8", newline="")
    return bak


def _replace_status(body: str, status: str, touch_date: bool = True) -> str:
    new, n = re.subn(r"(?m)^([-+]\s*状态：).*$", lambda m: m.group(1) + status, body, count=1)
    if n == 0:
        raise ValueError("正文缺少「- 状态：」字段")
    if touch_date:
        new = re.sub(r"(?m)^([-+]\s*最后更新：).*$", lambda m: m.group(1) + _today(), new, count=1)
    return new


def _status_of(body: str) -> str:
    m = re.search(r"(?m)^[-+]\s*状态：\s*(.+?)\s*$", body)
    return m.group(1).strip() if m else ""


def _field_of(body: str, name: str) -> str:
    m = re.search(rf"(?m)^[-+]\s*{re.escape(name)}：\s*(.*?)\s*$", body)
    return m.group(1).strip() if m else ""


def _toc_nodes(client, ns: str) -> list:
    return client.get_toc(ns)


def _find_column(nodes: list, column: str):
    for n in nodes:
        if not n.get("parent_uuid") and str(n.get("title", "")).strip().lower() == column.lower():
            return n
    return None


def _find_doc_node(nodes: list, slug: str, doc_id=None):
    for n in nodes:
        url = str(n.get("url") or "")
        if n.get("type") == "DOC" and (url.endswith("/" + slug) or str(n.get("title", "")) == slug):
            return n
        if doc_id is not None and n.get("type") == "DOC" and str(n.get("doc_id")) == str(doc_id):
            return n
    return None


def _toc_move(client, ns: str, slug: str, doc_id, col: dict, node) -> None:
    """把文档节点移入 col 分栏。

    语雀 v2 TOC 实际支持动作（实测）：移动已有节点用 appendChild（node_uuid + target_uuid）；
    未挂 TOC 的新文档用 appendNode（doc_ids + target_uuid + action_mode=child）。
    注意：yuque-skill toc.py 的 move 子命令发 moveNode 会被本接口拒绝（422 action invalid），
    故这里直接使用实测可用的 appendChild / appendNode。
    """
    if node and node.get("parent_uuid") == col.get("uuid"):
        return
    if node:
        client.update_toc(ns, {
            "action": "appendChild",
            "node_uuid": node["uuid"],
            "target_uuid": col["uuid"],
        })
        return
    client.update_toc(ns, {
        "action": "appendNode",
        "action_mode": "child",
        "type": "DOC",
        "doc_ids": [int(doc_id)],
        "target_uuid": col["uuid"],
    })


def _verify_column(client, ns: str, slug: str, doc_id, column: str) -> bool:
    nodes = _toc_nodes(client, ns)
    col = _find_column(nodes, column)
    node = _find_doc_node(nodes, slug, doc_id)
    return bool(col and node and node.get("parent_uuid") == col.get("uuid"))


def _apply_status(client, ns: str, slug: str, doc_id, old_body: str, new_body: str,
                  target_status: str, column: str) -> dict:
    """更新正文状态并移栏；移栏或复核失败时回滚正文并尽量恢复原分栏，避免半完成。"""
    nodes = _toc_nodes(client, ns)
    col = _find_column(nodes, column)
    if not col:
        return {"ok": False, "stage": "preflight", "error": f"TOC 缺少顶层分栏：{column}",
                "rolled_back": False, "moved": False}
    node = _find_doc_node(nodes, slug, doc_id)
    prev_parent = (node or {}).get("parent_uuid") or None

    client.update_doc(ns, int(doc_id), body=new_body)
    moved = False
    try:
        _toc_move(client, ns, slug, doc_id, col, node)
        moved = bool(node and prev_parent != col["uuid"])
        rb = client.get_doc(ns, slug, raw=True)
        got_status = _status_of(rb.get("body", "") or "")
        in_col = _verify_column(client, ns, slug, doc_id, column)
        if got_status != target_status or not in_col:
            raise RuntimeError(
                f"复核不一致：status={got_status!r} expected={target_status!r} column_verified={in_col}"
            )
        return {"ok": True, "moved": moved, "rolled_back": False,
                "readback_status": got_status, "column_verified": in_col}
    except Exception as exc:
        # 回滚：正文恢复旧内容；若已移动且原父节点存在，把节点移回原分栏
        rollback = {"body_restored": False, "toc_restored": None}
        try:
            client.update_doc(ns, int(doc_id), body=old_body)
            rollback["body_restored"] = True
        except Exception as rexc:
            rollback["body_restore_error"] = str(rexc)
        if moved and prev_parent:
            try:
                client.update_toc(ns, {
                    "action": "appendChild",
                    "node_uuid": node["uuid"],
                    "target_uuid": prev_parent,
                })
                rollback["toc_restored"] = True
            except Exception as texc:
                rollback["toc_restore_error"] = str(texc)
        elif moved:
            rollback["toc_restored"] = False
        return {"ok": False, "stage": "move_or_verify", "error": str(exc),
                "rolled_back": rollback.get("body_restored", False), "rollback": rollback,
                "moved": moved}


def cmd_pull(args, client, YuqueError) -> int:
    slug = args.slug
    doc = client.get_doc(args.namespace, slug, raw=True)
    if not doc:
        _out({"ok": False, "action": "pull", "slug": slug, "error": "文档不存在"})
        return 1
    body = doc.get("body", "") or ""
    updated_at = str(doc.get("updated_at") or "")
    cache_path, _ = _cache_paths(slug)
    bak = _write_pull_backup(slug, cache_path if cache_path.is_file() else None, body, updated_at)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(_build_cache_text(slug, body, updated_at), encoding="utf-8", newline="")
    _out({
        "ok": True, "action": "pull", "slug": slug,
        "cache": str(cache_path.relative_to(REPO_ROOT)),
        "backup": str(bak.relative_to(REPO_ROOT)),
        "body_chars": len(body), "body_sha256": _sha(body),
        "header_has_mark": CACHE_MARK in cache_path.read_text(encoding="utf-8"),
        "updated_at": updated_at,
    })
    return 0


def cmd_push(args, client, YuqueError) -> int:
    slug = args.slug
    local = Path(args.local_file)
    if not local.is_absolute():
        local = (REPO_ROOT / local).resolve()
    if not local.is_file():
        _out({"ok": False, "action": "push", "slug": slug, "error": f"本地文件不存在：{local}"})
        return 1
    raw_text = local.read_text(encoding="utf-8")
    body = strip_cache_header(raw_text)

    cur = client.get_doc(args.namespace, slug, raw=True)
    if not cur or not cur.get("id"):
        _out({"ok": False, "action": "push", "slug": slug, "error": "文档不存在"})
        return 1
    doc_id = cur["id"]
    old_remote_body = cur.get("body", "") or ""
    # 备份回写前的远端旧正文（不是本地已改缓存）
    bak = _write_remote_backup(slug, old_remote_body, str(cur.get("updated_at") or ""))
    backup_body = strip_cache_header(bak.read_text(encoding="utf-8"))

    client.update_doc(args.namespace, int(doc_id), body=body)
    rb = client.get_doc(args.namespace, slug, raw=True)
    remote_body = rb.get("body", "") or ""
    match = remote_body == body
    if not match:
        idx = next((i for i, (a, b) in enumerate(zip(body, remote_body)) if a != b),
                   min(len(body), len(remote_body)))
        _out({
            "ok": False, "action": "push", "slug": slug, "verified": False,
            "match": False, "local_body_chars": len(body), "remote_body_chars": len(remote_body),
            "first_diff_at": idx,
            "local_snippet": repr(body[max(0, idx - 20): idx + 40]),
            "remote_snippet": repr(remote_body[max(0, idx - 20): idx + 40]),
            "backup": str(bak.relative_to(REPO_ROOT)),
            "backup_is_pre_write_remote": backup_body == old_remote_body,
        })
        return 4

    cache_path, _ = _cache_paths(slug)
    if local.resolve() != cache_path.resolve():
        cache_path.write_text(_build_cache_text(slug, remote_body, str(rb.get("updated_at") or "")),
                              encoding="utf-8", newline="")
    _out({
        "ok": True, "action": "push", "slug": slug, "verified": True,
        "match": "byte-for-byte",
        "local_file": str(local.relative_to(REPO_ROOT)) if str(local).startswith(str(REPO_ROOT)) else str(local),
        "body_chars": len(body),
        "local_body_sha256": _sha(body),
        "remote_body_sha256": _sha(remote_body),
        "backup": str(bak.relative_to(REPO_ROOT)),
        "backup_body_sha256": _sha(backup_body),
        "backup_is_pre_write_remote": backup_body == old_remote_body,
        "cache": str(cache_path.relative_to(REPO_ROOT)),
    })
    return 0


def _open_section_lines(body: str):
    lines = body.replace("\r\n", "\n").split("\n")
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^###\s+Open\s*$", ln.strip()):
            start = i + 1
            break
    if start is None:
        return None
    section = []
    for ln in lines[start:]:
        if re.match(r"^#{1,3}\s+", ln.strip()):
            break
        section.append(ln)
    return section


def _open_is_empty(body: str):
    section = _open_section_lines(body)
    if section is None:
        return False, "缺少 ### Open 章节"
    meaningful = []
    for ln in section:
        s = ln.strip()
        if not s:
            continue
        if re.match(r"^[-*+]?\s*(无|（无）|\(无\))\s*$", s):
            continue
        if re.match(r"^<!--.*-->$", s):
            continue
        meaningful.append(s)
    if meaningful:
        return False, "Open 非空：" + meaningful[0][:80]
    return True, ""


def _archive_reasons(client, ns: str, slug: str, body: str, *, confirm: bool,
                     user_exempt: bool, check_already: bool = True) -> list:
    reasons = []
    domain = _field_of(body, "所属域")
    prefix = slug.split("-", 1)[0]
    if slug.startswith(("wiki-", "workflow-")) or prefix not in DOMAINS or domain not in DOMAINS:
        reasons.append(f"仅生命周期设计文档可归档（slug 前缀需为 {'/'.join(DOMAINS)} 且头部有合法 所属域）")
    cur_status = _status_of(body)
    if check_already and cur_status == "已归档":
        reasons.append("文档已是「已归档」，无需重复归档")
    ok_open, open_msg = _open_is_empty(body)
    if not ok_open:
        reasons.append(open_msg)
    debt_hits = [m for m in VERIFY_DEBT_MARKERS if m in body]
    if debt_hits and not user_exempt:
        reasons.append("验证债未清：" + "、".join(debt_hits) + "（清理或由用户显式 --user-exempt 豁免）")
    related_raw = _field_of(body, "关联文档")
    if not related_raw:
        reasons.append("关联文档引用未更新：缺少「关联文档」字段")
    elif re.search(r"待更新|待补|TODO", related_raw, re.I):
        reasons.append(f"关联文档引用未更新：{related_raw}")
    else:
        tokens = [t for t in re.split(r"[、,，;；\s]+", related_raw) if t]
        try:
            repo_docs = client.list_docs(ns)
            known = set()
            for d in repo_docs:
                known.add(str(d.get("slug") or ""))
                known.add(str(d.get("title") or ""))
            known.update(LEGACY_SPEC_SLUGS)
            for n in _toc_nodes(client, ns):
                known.add(str(n.get("title") or ""))
        except Exception:
            known = set(LEGACY_SPEC_SLUGS)
        unresolved = [t for t in tokens if t not in ("无", "-", "空") and t != slug and t not in known]
        if unresolved:
            reasons.append("关联文档引用未更新：未解析引用 " + "、".join(unresolved))
    if not confirm:
        reasons.append("置「已归档」需用户确认：请显式传 --confirm")
    return reasons


def cmd_set_status(args, client, YuqueError) -> int:
    slug, status, column = args.slug, args.status, args.column
    if status not in STATUSES:
        _out({"ok": False, "action": "set-status", "slug": slug,
              "error": f"非法状态：{status}，仅允许 {' / '.join(STATUSES)}"})
        return 2
    if column not in COLUMNS:
        _out({"ok": False, "action": "set-status", "slug": slug,
              "error": f"非法分栏：{column}，仅允许 {' / '.join(COLUMNS)}"})
        return 2
    if STATUS_COLUMN[status] != column:
        _out({"ok": False, "action": "set-status", "slug": slug,
              "error": f"状态与分栏不匹配：{status} 必须在 {STATUS_COLUMN[status]}，收到 --column {column}"})
        return 2
    if slug.startswith(("wiki-", "workflow-")):
        _out({"ok": False, "action": "set-status", "slug": slug,
              "error": "常青文档（wiki-* / workflow-*）不可改状态"})
        return 3
    if status in ("已完成", "已归档") and not args.confirm:
        _out({"ok": False, "action": "set-status", "slug": slug, "rejected": True,
              "reason": f"置「{status}」需用户确认：请显式传 --confirm", "status_unchanged": True})
        return 3

    doc = client.get_doc(args.namespace, slug, raw=True)
    if not doc or not doc.get("id"):
        _out({"ok": False, "action": "set-status", "slug": slug, "error": "文档不存在"})
        return 1
    body = doc.get("body", "") or ""
    doc_id = doc["id"]

    if status == "已归档":
        # 置「已归档」必须走 archive 同一套前置检查，不得绕过
        reasons = _archive_reasons(
            client, args.namespace, slug, body,
            confirm=bool(args.confirm),
            user_exempt=bool(getattr(args, "user_exempt", False)),
            check_already=True,
        )
        if reasons:
            _out({
                "ok": False, "action": "set-status", "slug": slug, "rejected": True,
                "reasons": reasons, "status_unchanged": True,
                "current_status": _status_of(body), "doc_id": doc_id,
            })
            return 3
    elif not _field_of(body, "所属域"):
        _out({"ok": False, "action": "set-status", "slug": slug, "rejected": True,
              "reason": "非生命周期设计文档（缺少 所属域 字段）", "status_unchanged": True})
        return 3

    try:
        new_body = _replace_status(body, status)
    except ValueError as exc:
        _out({"ok": False, "action": "set-status", "slug": slug, "error": str(exc)})
        return 1

    res = _apply_status(client, args.namespace, slug, doc_id, body, new_body, status, column)
    payload = {
        "ok": res.get("ok", False), "action": "set-status", "slug": slug,
        "status": status, "column": column,
        "moved": res.get("moved"), "confirmed": bool(args.confirm),
        "rolled_back": res.get("rolled_back", False),
    }
    if res.get("ok"):
        payload["readback_status"] = res.get("readback_status")
        payload["column_verified"] = res.get("column_verified")
    else:
        payload["error"] = res.get("error")
        payload["stage"] = res.get("stage")
        payload["rollback"] = res.get("rollback")
    _out(payload)
    return 0 if res.get("ok") else 4


def cmd_archive(args, client, YuqueError) -> int:
    slug = args.slug
    doc = client.get_doc(args.namespace, slug, raw=True)
    if not doc or not doc.get("id"):
        _out({"ok": False, "action": "archive", "slug": slug, "error": "文档不存在"})
        return 1
    body = doc.get("body", "") or ""
    doc_id = doc["id"]
    reasons = _archive_reasons(
        client, args.namespace, slug, body,
        confirm=bool(args.confirm), user_exempt=bool(args.user_exempt), check_already=True,
    )
    if reasons:
        _out({
            "ok": False, "action": "archive", "slug": slug, "rejected": True,
            "reasons": reasons, "status_unchanged": True,
            "current_status": _status_of(body), "doc_id": doc_id,
            "exemption": (args.exempt_reason or "用户豁免") if args.user_exempt else None,
        })
        return 3

    new_body = _replace_status(body, "已归档")
    res = _apply_status(client, args.namespace, slug, doc_id, body, new_body, "已归档", "Finished")
    payload = {
        "ok": res.get("ok", False), "action": "archive", "slug": slug,
        "archived": res.get("ok", False), "column": "Finished",
        "moved": res.get("moved"), "rolled_back": res.get("rolled_back", False),
        "exemption": args.exempt_reason if args.user_exempt else None,
    }
    if res.get("ok"):
        payload["status"] = res.get("readback_status")
        payload["column_verified"] = res.get("column_verified")
    else:
        payload["error"] = res.get("error")
        payload["stage"] = res.get("stage")
        payload["rollback"] = res.get("rollback")
    _out(payload)
    return 0 if res.get("ok") else 4


def cmd_import_ac(args, client, YuqueError) -> int:
    slug = args.slug
    cache_path, _ = _cache_paths(slug)
    if not cache_path.is_file():
        _out({"ok": False, "action": "import-ac", "slug": slug,
              "error": f"缓存不存在：{cache_path.relative_to(REPO_ROOT)}，先执行 pull {slug}"})
        return 3
    body = strip_cache_header(cache_path.read_text(encoding="utf-8"))
    body_path = CACHE_DIR / f"{slug}.body.md"
    rel_doc = str(body_path.relative_to(REPO_ROOT)).replace("\\", "/")
    cmd = ["node", str(CLI_MJS.relative_to(REPO_ROOT)).replace("\\", "/"),
           "ac", "import", "--doc", rel_doc, "--kind", args.kind, "--format", args.format]
    if args.group:
        cmd += ["--group", args.group]
    if args.layer:
        cmd += ["--layer", args.layer]
    if args.out:
        cmd += ["--out", args.out]
    printable = " ".join(cmd)

    if not args.execute:
        # 默认只输出等价命令：不写任何文件、不入库
        _out({
            "ok": True, "action": "import-ac", "mode": "print-command", "slug": slug,
            "doc": rel_doc, "command": printable, "executed": False,
            "body_file_written": False, "body_file_exists": body_path.is_file(),
            "note": "默认只输出等价命令，不写文件、不改 scheduler/** 与既有 changelog；加 --execute 生成 body 文件并执行入库",
        })
        return 0

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    body_path.write_text(body, encoding="utf-8", newline="")
    res = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    _out({
        "ok": res.returncode == 0, "action": "import-ac", "mode": "execute", "slug": slug,
        "command": printable, "exit_code": res.returncode,
        "body_file_written": True, "body_file": rel_doc,
        "stdout": (res.stdout or "").strip()[-4000:],
        "stderr": (res.stderr or "").strip()[-2000:],
    })
    return res.returncode


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="docs_flow.py",
        description="ProjectEmberLoop 语雀文档流程封装（pull / push / set-status / archive / import-ac）",
        epilog="退出码：0 成功；1 运行错误；2 参数错误；3 前置条件拒绝；4 读回复核失败",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("pull", help="拉取最新正文到 .cache/yuque/<slug>.md 并留 .bak.md")
    s.add_argument("slug")
    s.add_argument("--namespace", default=DEFAULT_NAMESPACE)
    s.set_defaults(func=cmd_pull)

    s = sub.add_parser("push", help="整篇回写并立即读回复核（逐字一致才成功；备份回写前远端旧正文）")
    s.add_argument("slug")
    s.add_argument("local_file")
    s.add_argument("--namespace", default=DEFAULT_NAMESPACE)
    s.set_defaults(func=cmd_push)

    s = sub.add_parser("set-status", help="改状态并移栏（同一次动作）；已完成/已归档需 --confirm；已归档走 archive 检查")
    s.add_argument("slug")
    s.add_argument("status", help="草稿 / 评审中 / 已完成 / 已归档")
    s.add_argument("--column", required=True, help="Idea / Pending / Finished")
    s.add_argument("--confirm", action="store_true", help="用户已确认置已完成/已归档")
    s.add_argument("--user-exempt", action="store_true", help="置已归档时用户豁免验证债")
    s.add_argument("--exempt-reason", default="", help="豁免理由")
    s.add_argument("--namespace", default=DEFAULT_NAMESPACE)
    s.set_defaults(func=cmd_set_status)

    s = sub.add_parser("archive", help="归档前检查；不满足则拒绝；永不删除文档")
    s.add_argument("slug")
    s.add_argument("--confirm", action="store_true", help="用户已确认归档")
    s.add_argument("--user-exempt", action="store_true", help="用户已豁免验证债")
    s.add_argument("--exempt-reason", default="", help="豁免理由")
    s.add_argument("--namespace", default=DEFAULT_NAMESPACE)
    s.set_defaults(func=cmd_archive)

    s = sub.add_parser("import-ac", help="输出/执行验收表入库命令（默认只输出命令，不写文件）")
    s.add_argument("slug")
    s.add_argument("--format", default="full", choices=["full", "brief"])
    s.add_argument("--kind", default="design")
    s.add_argument("--group", default="")
    s.add_argument("--layer", default="")
    s.add_argument("--out", default="")
    s.add_argument("--execute", action="store_true", help="生成 body-only 文件并实际执行入库（会改 scheduler/spec 与 changelog）")
    s.set_defaults(func=cmd_import_ac)

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    client, YuqueError = _client()
    try:
        return args.func(args, client, YuqueError)
    except YuqueError as e:
        _out({"ok": False, "action": args.cmd, "error": str(e), "status": getattr(e, "status", None)})
        return 1
    except Exception as e:  # pragma: no cover
        _out({"ok": False, "action": args.cmd, "error": f"{type(e).__name__}: {e}"})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
