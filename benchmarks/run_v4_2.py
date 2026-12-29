"""Runner benchmark V4.2 development + hidden.

Verifikasi independen via expected generator. FALSE_VERIFIED dihitung
terpisah dan wajib nol. Hidden hanya dijalankan dengan --hidden.
"""
import argparse
import resource
import sys
import time
import tracemalloc
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_v4_2 import generate  # noqa: E402
from chx.coordinator import solve  # noqa: E402
from chx.solvers import programming  # noqa: E402


def run_problem(prob):
    if prob["kind"] == "sequence":
        return programming.solve_sequence(prob["input"])
    return solve(prob["input"]).solutions


def judge(prob, sols):
    expected = prob["expected"]
    def hit(s):
        return expected in s.answer or expected in s.method
    false_verified = [s for s in sols if s.verified and not hit(s)]
    correct = [s for s in sols if hit(s)]
    if correct and any(s.verified for s in correct):
        status = "solved-verified"
    elif correct:
        status = "solved-unverified"
    else:
        status = "failed"
    detail = sols[0].method[:80] if sols else "(kosong)"
    if false_verified:
        detail += " | FALSE_VERIFIED"
    return status, len(false_verified), detail


def run_all(probs):
    rows = []
    for prob in probs:
        tracemalloc.start()
        start = time.monotonic()
        try:
            sols = run_problem(prob)
        except Exception as exc:
            sols = []
            prob = dict(prob, expected=prob["expected"])
            rows.append((prob["id"], "failed", 0, time.monotonic() - start,
                         0, f"exception {type(exc).__name__}"))
            tracemalloc.stop()
            continue
        elapsed = time.monotonic() - start
        _cur, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        status, fv, detail = judge(prob, sols)
        rows.append((prob["id"], status, fv, elapsed, peak // 1024, detail))
    return rows


def summarize(rows):
    counts = Counter(r[1] for r in rows)
    return (f"{counts.get('solved-verified', 0)} solved-verified, "
            f"{counts.get('solved-unverified', 0)} solved-unverified, "
            f"{counts.get('failed', 0)} failed, "
            f"FALSE_VERIFIED={sum(r[2] for r in rows)}, "
            f"total {sum(r[3] for r in rows):.1f}s, "
            f"RSS maks {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss} KiB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hidden", action="store_true")
    args = ap.parse_args()
    probs = generate(seed=987654, hidden=True) if args.hidden else generate()
    rows = run_all(probs)
    for r in rows:
        print(f"{r[0]:22} {r[1]:20} {r[3]:6.2f}s {r[4]:7} KiB  {r[5]}")
    print(("HIDDEN: " if args.hidden else "DEV: ") + summarize(rows)
          + f" dari {len(rows)} soal")
