import argparse

from .coordinator import solve
from .solvers.math_solver import optional_backends
from .store import Store


def main():
    parser = argparse.ArgumentParser(prog="challenge-hunter-x")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("solve")
    p.add_argument("text")
    p.add_argument("--db", default="challenge_hunter_x.db")
    sub.add_parser("backends")
    args = parser.parse_args()

    if args.cmd == "backends":
        print(optional_backends())
        return
    result = solve(args.text, store=Store(args.db))
    print(f"Kategori: {result.challenge.category}")
    for s in result.solutions[:5]:
        mark = "VERIFIED" if s.verified else "candidate"
        print(f"[{mark}] {s.method} (skor {s.score:.1f}): {s.answer}")
        print(f"    {s.explanation}" + (f" | bukti: {s.evidence}" if s.evidence else ""))


if __name__ == "__main__":
    main()
