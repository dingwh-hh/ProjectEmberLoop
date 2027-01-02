# -*- coding: utf-8 -*-
"""IT-015 S4-C: positive / negative selftest for art/scripts/art_checks.py.

Zero new dependencies (stdlib + numpy + Pillow only). Never writes inside the
repository: every negative case copies `client/Art/Sprites` into a fresh
`tempfile.mkdtemp(prefix="art_selftest_")` directory, injects on the copy,
drives `art_checks.py` through `ART_SPRITES_DIR` in a subprocess, and removes
the copy in `finally`.

Cases (6 counted T0-T5 + restore re-run check T6):
  T0  positive: unmodified sprites, no ART_SPRITES_DIR -> exit 0, all_ok= 1,
      windows=4/4, prop_roof_ok= 2, prop_body_baseline_ok= 4.
  T1  <= 2 px isolated neon: inject 1 safe pixel -> isolated<=2px= 1,
      scene_neon_cluster_ok= 0, exit 1 (prints inject_xy=(x,y)).
  T2  single cluster below lower bound: inject a 3 px horizontal run of safe
      pixels -> min_px= 3, scene_neon_cluster_ok= 0, exit 1.
  T3  building 01 body interior 1 px changed to an adjacent existing body
      colour (colour count unchanged) -> prop_roof_ok= 1, all_ok= 0, exit 1.
  T4  gate constant loosened (SCENE_NEON_PCT_RANGE=(0.5, 6.0) in-process) ->
      gate_consts_not_loosened= 0, exit 1.
  T5  L-6 empty-body report() does not crash: transparent 72x72 RGBA via
      `python -c` -> returns False, stdout has body_bbox=(none), exit 0.
  T6  restore re-run: after all temp dirs are gone, sprites pass again
      (exit 0, all_ok= 1) and `git status --porcelain -- client/Art/Sprites`
      is unchanged vs the pre-selftest baseline (the selftest never mutates
      sprites; intentional uncommitted iteration sprite reworks are tolerated).

Usage (from anywhere; paths anchor at the repo root):
    python art/scripts/art_selftest.py
  -> exit 0 with `selftest_ok= 1` when every case matches; exit 1 otherwise.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART_SCRIPTS = ROOT / "art" / "scripts"
ART_CHECKS = ART_SCRIPTS / "art_checks.py"
SPRITES = ROOT / "client" / "Art" / "Sprites"
SCENE_REL = Path("Scenes") / "scene_street_01.png"
BLDG01_REL = Path("Props") / "prop_street_building_01.png"
PROP_SIDE_SHADOW = (0x16, 0x1D, 0x2B)
PROP_SHADOW = (0x10, 0x15, 0x1D)
NEON_INJECT = (255, 255, 255)
NEON_CHANNEL_MIN = 200
TIMEOUT_SEC = 120

# Read-only mirrors of art_checks.py geometry constants (used only to pick safe
# injection pixels and keep the copy manipulations away from gated regions).
OLD_NEON_BARS = ((40, 44, 56, 7), (673, 48, 48, 8), (225, 44, 10, 40), (481, 466, 36, 11))
LIGHT_BOX = (353, 60, 25, 16)
NEON_WINDOW_GROUPS = ((68, 4), (616, 4), (224, 513), (584, 513))
NEON_WINDOW_SIZE = 20
GRID_STEP = 32
SAFE_WINDOW_RADIUS = 3
EDGE_MARGIN = 8

CODE_T4 = (
    "import sys\n"
    "sys.path.insert(0, __SCRIPTS__)\n"
    "import art_checks as ac\n"
    "ac.SCENE_NEON_PCT_RANGE = (0.5, 6.0)\n"
    "sys.exit(ac.main())\n"
)
CODE_T5 = (
    "import sys\n"
    "from PIL import Image\n"
    "sys.path.insert(0, __SCRIPTS__)\n"
    "import build_props_street_qwen as bp\n"
    "im = Image.new('RGBA', (72, 72), (0, 0, 0, 0))\n"
    "ok = bp.report('prop_street_building_01.png', im)\n"
    "print('report_returned= %d' % int(bool(ok)))\n"
    "sys.exit(0)\n"
).replace("__SCRIPTS__", "@@SCRIPTS@@")


def _code(template):
    return template.replace("@@SCRIPTS@@", repr(str(ART_SCRIPTS))).replace(
        "__SCRIPTS__", repr(str(ART_SCRIPTS)))


def run_py(args, sprites_dir=None):
    env = os.environ.copy()
    if sprites_dir is None:
        env.pop("ART_SPRITES_DIR", None)
    else:
        env["ART_SPRITES_DIR"] = str(sprites_dir)
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_SEC,
    )


GIT_BASELINE = None


def sprites_status():
    gp = subprocess.run(
        ["git", "status", "--porcelain", "--", "client/Art/Sprites"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=TIMEOUT_SEC)
    return gp.returncode, gp.stdout


def run_checks(sprites_dir=None):
    return run_py([str(ART_CHECKS)], sprites_dir=sprites_dir)


def parse_kv(text):
    """Parse line-leading `key= value` pairs (first occurrence wins)."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=\s*(.*?)\s*$", line)
        if m and m.group(1) not in out:
            out[m.group(1)] = m.group(2)
    return out


def find_int(text, key):
    m = re.search(r"(?<![A-Za-z0-9_])%s=\s*(-?\d+)" % re.escape(key), text)
    return int(m.group(1)) if m else None


def find_windows(text):
    m = re.search(r"windows=(\d+)/(\d+)", text)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def _window_sum(mask, r):
    """Sum of mask in the (2r+1)x(2r+1) window centred at every pixel."""
    h, w = mask.shape
    pad = np.zeros((h + 2 * r, w + 2 * r), dtype=np.int32)
    pad[r:r + h, r:r + w] = mask
    cs = np.zeros((pad.shape[0] + 1, pad.shape[1] + 1), dtype=np.int32)
    cs[1:, 1:] = pad.cumsum(0).cumsum(1)
    n = 2 * r + 1
    return cs[n:, n:] - cs[:-n, n:] - cs[n:, :-n] + cs[:-n, :-n]


def _safe_pixel_mask(arr):
    """Pixels where injecting neon creates an isolated cluster of its own:
    opaque, non-neon, 3 px neighbourhood neon-free, outside the old bar / light
    box / window-group rectangles (with a 4 px clearance), and off the 32 px
    grid lines and the image border."""
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    h, w = alpha.shape
    neon = (rgb.max(axis=2) >= NEON_CHANNEL_MIN) & (alpha >= 128)
    blocked = np.zeros((h, w), dtype=bool)
    clearance = 4
    rects = []
    for x, y, rw, rh in OLD_NEON_BARS:
        rects.append((x, y, rw, rh))
    lx, ly, lw, lh = LIGHT_BOX
    rects.append((lx, ly, lw, lh))
    for gx, gy in NEON_WINDOW_GROUPS:
        rects.append((gx, gy, NEON_WINDOW_SIZE, NEON_WINDOW_SIZE))
    for x, y, rw, rh in rects:
        blocked[max(0, y - clearance):min(h, y + rh + clearance),
                max(0, x - clearance):min(w, x + rw + clearance)] = True
    ss = _window_sum(neon, SAFE_WINDOW_RADIUS)
    yy, xx = np.indices((h, w))
    on_grid = (xx % GRID_STEP == 0) | (yy % GRID_STEP == 0)
    inside = ((xx >= EDGE_MARGIN) & (xx < w - EDGE_MARGIN)
              & (yy >= EDGE_MARGIN) & (yy < h - EDGE_MARGIN))
    return (alpha == 255) & ~neon & ~blocked & ~on_grid & inside & (ss == 0)


def find_single_pixel(arr):
    ys, xs = np.nonzero(_safe_pixel_mask(arr))
    if ys.size == 0:
        return None
    return int(xs[0]), int(ys[0])


def find_horizontal_run(arr, run):
    safe = _safe_pixel_mask(arr)
    if safe.shape[1] < run:
        return None
    comb = safe[:, :safe.shape[1] - run + 1].copy()
    for k in range(1, run):
        comb &= safe[:, k:safe.shape[1] - run + 1 + k]
    ys, xs = np.nonzero(comb)
    if ys.size == 0:
        return None
    return int(xs[0]), int(ys[0])


def inject_neon(path, x, y, run=1):
    arr = np.array(Image.open(path).convert("RGBA"))
    arr[y, x:x + run, 0:3] = np.array(NEON_INJECT, dtype=np.uint8)
    arr[y, x:x + run, 3] = 255
    Image.fromarray(arr, "RGBA").save(path, format="PNG")


def pick_body_pixel(path):
    """Interior body pixel and a 4-neighbour of a different existing colour:
    both colours occur elsewhere (so colour count is unchanged) and neither is
    a shadow colour; picks the pair with the smallest RGB difference."""
    arr = np.array(Image.open(path).convert("RGBA"))
    h, w = arr.shape[:2]
    bw, bh = w - 8, h - 8
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    shadow_cols = {PROP_SIDE_SHADOW, PROP_SHADOW}
    cols, counts = np.unique(rgb[alpha == 255], axis=0, return_counts=True)
    cnt = {tuple(int(v) for v in c): int(n) for c, n in zip(cols, counts)}
    best = None
    for y in range(1, bh - 1):
        for x in range(1, bw - 1):
            if alpha[y, x] != 255:
                continue
            pc = tuple(int(v) for v in rgb[y, x])
            if pc in shadow_cols or cnt.get(pc, 0) < 2:
                continue
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                ny, nx = y + dy, x + dx
                if not (1 <= ny < bh - 1 and 1 <= nx < bw - 1):
                    continue
                if alpha[ny, nx] != 255:
                    continue
                qc = tuple(int(v) for v in rgb[ny, nx])
                if qc == pc or qc in shadow_cols:
                    continue
                d = sum(abs(int(a) - int(b)) for a, b in zip(pc, qc))
                if best is None or d < best[0]:
                    best = (d, x, y, qc)
    return best


def copy_sprites(tmp_root):
    dst = tmp_root / "Sprites"
    shutil.copytree(SPRITES, dst)
    return dst


def report_line(idx, ok, detail=""):
    print("T%d_ok= %d%s" % (idx, int(bool(ok)), ("  " + detail) if detail else ""))
    return bool(ok)


# --- cases -------------------------------------------------------------------
def case_t0():
    r = run_checks(None)
    kv = parse_kv(r.stdout)
    w_ok, w_tot = find_windows(r.stdout)
    ok = (r.returncode == 0 and kv.get("all_ok") == "1"
          and (w_ok, w_tot) == (4, 4)
          and kv.get("prop_roof_ok") == "2"
          and kv.get("prop_body_baseline_ok") == "4")
    detail = ("exit=%d all_ok=%s windows=%s/%s prop_roof_ok=%s prop_body_baseline_ok=%s"
              % (r.returncode, kv.get("all_ok"), w_ok, w_tot,
                 kv.get("prop_roof_ok"), kv.get("prop_body_baseline_ok")))
    return report_line(0, ok, detail)


def case_t1():
    tmp_root = Path(tempfile.mkdtemp(prefix="art_selftest_"))
    try:
        sprites = copy_sprites(tmp_root)
        scene = sprites / SCENE_REL
        arr = np.array(Image.open(scene).convert("RGBA"))
        xy = find_single_pixel(arr)
        if xy is None:
            return report_line(1, False, "no safe pixel found")
        x, y = xy
        inject_neon(scene, x, y, run=1)
        r = run_checks(sprites)
        isolated = find_int(r.stdout, "isolated<=2px")
        cluster_ok = find_int(r.stdout, "scene_neon_cluster_ok")
        ok = (r.returncode == 1 and isolated == 1 and cluster_ok == 0)
        detail = ("inject_xy=(%d,%d) exit=%d isolated<=2px=%s scene_neon_cluster_ok=%s"
                  % (x, y, r.returncode, isolated, cluster_ok))
        return report_line(1, ok, detail)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def case_t2():
    tmp_root = Path(tempfile.mkdtemp(prefix="art_selftest_"))
    try:
        sprites = copy_sprites(tmp_root)
        scene = sprites / SCENE_REL
        arr = np.array(Image.open(scene).convert("RGBA"))
        run = 3
        xy = find_horizontal_run(arr, run)
        if xy is None:
            return report_line(2, False, "no safe %d px run found" % run)
        x, y = xy
        inject_neon(scene, x, y, run=run)
        r = run_checks(sprites)
        min_px = find_int(r.stdout, "min_px")
        cluster_ok = find_int(r.stdout, "scene_neon_cluster_ok")
        ok = (r.returncode == 1 and min_px == 3 and cluster_ok == 0)
        detail = ("inject_xy=(%d,%d) run=%d exit=%d min_px=%s scene_neon_cluster_ok=%s"
                  % (x, y, run, r.returncode, min_px, cluster_ok))
        return report_line(2, ok, detail)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def case_t3():
    tmp_root = Path(tempfile.mkdtemp(prefix="art_selftest_"))
    try:
        sprites = copy_sprites(tmp_root)
        path = sprites / BLDG01_REL
        pick = pick_body_pixel(path)
        if pick is None:
            return report_line(3, False, "no interior body pixel pair found")
        _d, x, y, qc = pick
        arr = np.array(Image.open(path).convert("RGBA"))
        arr[y, x, 0:3] = np.array(qc, dtype=np.uint8)
        Image.fromarray(arr, "RGBA").save(path, format="PNG")
        r = run_checks(sprites)
        kv = parse_kv(r.stdout)
        ok = (r.returncode == 1 and kv.get("prop_roof_ok") == "1"
              and kv.get("all_ok") == "0")
        detail = ("inject_xy=(%d,%d) new_rgb=%s exit=%d prop_roof_ok=%s all_ok=%s"
                  % (x, y, list(qc), r.returncode,
                     kv.get("prop_roof_ok"), kv.get("all_ok")))
        return report_line(3, ok, detail)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def case_t4():
    r = run_py(["-c", _code(CODE_T4)], sprites_dir=None)
    loosened = find_int(r.stdout, "gate_consts_not_loosened")
    layout_ok = find_int(r.stdout, "scene_neon_layout_ok")
    ok = (r.returncode == 1 and loosened == 0)
    detail = ("exit=%d gate_consts_not_loosened=%s scene_neon_layout_ok=%s"
              % (r.returncode, loosened, layout_ok))
    return report_line(4, ok, detail)


def case_t5():
    r = run_py(["-c", _code(CODE_T5)], sprites_dir=None)
    kv = parse_kv(r.stdout)
    has_none = "body_bbox=(none)" in r.stdout
    ok = (r.returncode == 0 and kv.get("report_returned") == "0" and has_none)
    detail = ("exit=%d report_returned=%s body_bbox_none=%d"
              % (r.returncode, kv.get("report_returned"), int(has_none)))
    return report_line(5, ok, detail)


def case_t6():
    r = run_checks(None)
    kv = parse_kv(r.stdout)
    rc, out = sprites_status()
    unchanged = (rc == 0 and GIT_BASELINE is not None
                 and rc == GIT_BASELINE[0] and out == GIT_BASELINE[1])
    ok = (r.returncode == 0 and kv.get("all_ok") == "1" and unchanged)
    print("restore_ok= %d  exit=%d all_ok=%s git_unchanged=%d git_dirty_lines=%d"
          % (int(ok), r.returncode, kv.get("all_ok"), int(unchanged),
             len(out.strip().splitlines())))
    return ok


def main():
    global GIT_BASELINE
    print("art/scripts/art_selftest.py - IT-015 S4-C selftest "
          "(6 negative/positive cases + restore re-run)")
    GIT_BASELINE = sprites_status()
    results = []
    for fn in (case_t0, case_t1, case_t2, case_t3, case_t4, case_t5):
        try:
            results.append(fn())
        except Exception as exc:  # noqa: BLE001 - a crashing case is a failed case
            results.append(report_line(int(fn.__name__.split("_")[1][1:]),
                                       False, "exception: %r" % (exc,)))
    passed = sum(1 for x in results if x)
    failed = len(results) - passed
    print("selftest_cases= %d passed= %d failed= %d" % (len(results), passed, failed))
    try:
        restore_ok = case_t6()
    except Exception as exc:  # noqa: BLE001
        print("restore_ok= 0  exception: %r" % (exc,))
        restore_ok = False
    selftest_ok = bool(failed == 0 and restore_ok)
    print("selftest_ok= %d" % int(selftest_ok))
    return 0 if selftest_ok else 1


if __name__ == "__main__":
    sys.exit(main())
