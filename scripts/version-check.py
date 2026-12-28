#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thin entry: delegates to the framework copy in ~/.config/opencode/scripts/version-check.py."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

IMPL = Path.home() / ".config" / "opencode" / "scripts" / "version-check.py"


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    if not IMPL.is_file():
        print(f"error= global version-check.py not found: {IMPL}", file=sys.stderr)
        print("versions_ok= False")
        return 2
    sys.argv = [str(IMPL), "--root", str(root), *sys.argv[1:]]
    runpy.run_path(str(IMPL), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
