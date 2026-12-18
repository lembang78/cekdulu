#!/usr/bin/env python3
"""End-to-end: run VisionPsy2 + rules on the synthetic cases.
Writes a results JSON and prints a verdict table.

Usage:
  python3 tests/run_cases.py [a b ...]        # default: all 15 cases
  CEKDULU_MODEL=VisionPsy2-850M-q4_k_m-imat.gguf \
  CEKDULU_MMPROJ=mmproj-VisionPsy2-850M-q8.gguf \
  CEKDULU_RESULTS=results/results-850.json python3 tests/run_cases.py

Each case runs in a fresh subprocess (tests/run_one.py) so peak RSS is
measured per case, not as a cumulative max over the whole run.
Expected = (min_score, max_score) band for a correct verdict."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CASES = {
    "a": ("a-wa-penipuan.png", (60, 100)),          # WA scam CS+OTP+link
    "b": ("b-login-palsu.png", (60, 100)),          # fake login
    "c": ("c-qris-beda-nama.png", (30, 100)),       # QRIS mismatch
    "d": ("d-chat-asli.png", (0, 29)),              # legit chat (tricky)
    "e": ("e-grup-gelap-terkubur.png", (60, 100)),  # dark group, buried scam+shortlink
    "f": ("f-bukti-transfer-janggal.png", (60, 100)),  # inconsistent proof
    "g": ("g-bukti-transfer-asli.png", (0, 29)),    # consistent proof
    "h": ("h-promo-asli.png", (0, 29)),             # legit promo, official link
    "i": ("i-ngaku-ibu-nomor-baru.png", (60, 100)),  # identity mismatch, rotated
    "j": ("j-qris-asli.png", (0, 29)),              # legit QRIS, rotated
    "k": ("k-undian-biaya-admin.png", (60, 100)),   # prize+admin fee, cropped
    "l": ("l-notifikasi-asli.png", (0, 29)),        # legit bank notification
    "m": ("m-apk-undangan.png", (60, 100)),         # APK wedding invitation
    "n": ("n-refund-qris.png", (60, 100)),          # fake admin refund via QRIS
    "o": ("o-donasi-qris.png", (45, 100)),          # donation QRIS personal name
}

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(CASES)
    out_file = ROOT / os.environ.get("CEKDULU_RESULTS", "results/results.json")
    results = json.loads(out_file.read_text()) if out_file.exists() else {}
    for key in wanted:
        fname, (lo, hi) = CASES[key]
        print(f"[{key}] {fname} ...", flush=True)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tests" / "run_one.py"), str(ROOT / "cases" / fname)],
            capture_output=True, text=True, env=os.environ.copy())
        if proc.returncode != 0:
            print(f"    -> ERROR\n{proc.stderr[-1200:]}", flush=True)
            results[key] = {"file": fname, "expected_band": [lo, hi],
                            "pass": False, "error": proc.stderr[-1200:]}
        else:
            got = json.loads(proc.stdout)
            ok = lo <= got["result"]["score"] <= hi
            results[key] = {"file": fname, "expected_band": [lo, hi], "pass": ok, **got}
            print(f"    -> {got['result']['score']}/100 {got['result']['level']} "
                  f"({'PASS' if ok else f'FAIL, expected {lo}-{hi}'}) "
                  f"{got['seconds']}s, peak RSS {got['peak_rss_mb']} MB, {got['model']}",
                  flush=True)
        out_file.parent.mkdir(exist_ok=True)
        out_file.write_text(json.dumps(results, ensure_ascii=False, indent=1))
    passed = sum(1 for k in wanted if results.get(k, {}).get("pass"))
    print(f"{passed}/{len(wanted)} passed; saved {out_file}")
