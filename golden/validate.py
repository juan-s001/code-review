#!/usr/bin/env python3
"""Validate every golden manifest. Thin wrapper around runner.validate_all.

    python3 golden/validate.py
    # same as: python3 golden/runner.py validate
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from runner import validate_all  # noqa: E402


def main() -> int:
    cases, errs = validate_all()
    if errs:
        print(f"VALIDATION FAILED ({len(errs)} error(s)):")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(f"Validation OK: {len(cases)} cases (GC-01..GC-26), all required "
          f"fields present, verdicts valid, files present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
