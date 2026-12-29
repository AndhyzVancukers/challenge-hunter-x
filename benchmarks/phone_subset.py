"""Jalankan satu soal V3 dengan rlimit ala HP. Bukan Termux asli."""
import json
import os
import resource
import sys

resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024,) * 2)
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from generate_v3 import build_cases_v3  # noqa: E402
from run import _dispatch  # noqa: E402
from run_v3 import _independent_hit  # noqa: E402


def main():
    case_id = sys.argv[1]
    case = next(c for c in build_cases_v3() if c["id"] == case_id)
    try:
        sols, extra = _dispatch(case)
        hit = _independent_hit(case, sols, extra)
        claim = any(getattr(s, "verified", False) for s in sols)
        status = ("solved-verified" if hit is not None and claim else
                  "solved-unverified" if hit is not None else "failed")
        print(json.dumps({"status": status,
                          "detail": getattr(hit, "method", "")}))
    except Exception as exc:
        print(json.dumps({"status": "failed",
                          "detail": f"{type(exc).__name__}: {exc}"[:100]}))


if __name__ == "__main__":
    main()
