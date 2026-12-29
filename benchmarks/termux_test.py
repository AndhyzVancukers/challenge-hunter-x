"""Script pengujian ARM64/Termux untuk CHALLENGE HUNTER X.

Jalankan di HP Android (Termux):
  pkg install python git
  git clone https://github.com/AndhyzVancukers/challenge-hunter-x
  cd challenge-hunter-x && python benchmarks/termux_test.py

Mencatat versi Python, arsitektur, CPU, waktu, dan RAM puncak.
Di mesin non-Android script ini hanya melaporkan lingkungan apa
adanya; itu BUKAN uji Termux asli.
"""
import os
import platform
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def main():
    print(f"python: {sys.version.split()[0]}")
    print(f"platform: {platform.platform()}")
    print(f"machine: {platform.machine()}")
    print(f"cpu_count: {os.cpu_count()}")
    is_termux = "com.termux" in os.environ.get("PREFIX", "")
    print(f"termux: {is_termux}")
    if not is_termux:
        print("CATATAN: ini bukan Termux asli; hasil di bawah hanya "
              "lingkungan mesin ini.")

    from generate_v4 import generate
    from run_v4 import run_all, summarize

    probs = generate()[:12]
    start = time.monotonic()
    rows = run_all(probs)
    elapsed = time.monotonic() - start
    counts, false_v = summarize(rows)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(f"subset 12 soal: {dict(counts)} false_verified={false_v}")
    print(f"waktu total: {elapsed:.1f}s, RSS maks: {rss} KiB")


if __name__ == "__main__":
    main()
