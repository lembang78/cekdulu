#!/usr/bin/env python3
"""Run one case image through extract+rules, print JSON.
Fresh process per case so peak RSS is per-case. Used by run_cases.py."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from extract import extract  # noqa: E402
from rules import score      # noqa: E402

if __name__ == "__main__":
    got = extract(sys.argv[1])
    print(json.dumps({**got, "result": score(got["extraction"])},
                     ensure_ascii=False))
