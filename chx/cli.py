import argparse

from .coordinator import solve
from .solvers import debugger, programming, screenshot
from .solvers.math_solver import optional_backends
from .store import Store


def _print_result(result):
    print(f"Kategori: {result.challenge.category}")
    for s in result.solutions[:5]:
        mark = "VERIFIED" if s.verified else "candidate"
        print(f"[{mark}] {s.method} (skor {s.score:.1f}): {s.answer}")
        print(f"    {s.explanation}" + (f" | bukti: {s.evidence}" if s.evidence else ""))


def main():
    parser = argparse.ArgumentParser(prog="challenge-hunter-x")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("solve")
    p.add_argument("text")
    p.add_argument("--db", default="challenge_hunter_x.db")
    sub.add_parser("backends")
    p = sub.add_parser("screenshot", help="OCR gambar soal lalu selesaikan")
    p.add_argument("path")
    p.add_argument("--db", default="challenge_hunter_x.db")
    p = sub.add_parser("debug", help="jalankan kode Python dan diagnosis error")
    p.add_argument("code")
    p.add_argument("--timeout", type=int, default=5)
    p = sub.add_parser("sequence", help="tebak suku berikutnya deret angka")
    p.add_argument("numbers", help="angka dipisah koma, mis. 2,4,8,16")
    args = parser.parse_args()

    if args.cmd == "backends":
        print({**optional_backends(), "ocr": screenshot.ocr_backend()})
        return
    if args.cmd == "screenshot":
        res = screenshot.solve_screenshot(args.path, store=Store(args.db))
        if res["error"]:
            print(f"OCR tidak tersedia: {res['error']}")
            return
        print(f"Backend OCR: {res['backend']}")
        print(f"Teks OCR: {res['ocr_text'].strip()[:500]}")
        for result in res["results"]:
            _print_result(result)
        return
    if args.cmd == "debug":
        out = debugger.run_and_diagnose(args.code, timeout=args.timeout)
        if out["ok"]:
            print(f"OK, output:\n{out['stdout']}")
            return
        d = out["diagnosis"]
        print(f"Error: {d['error_type']}: {d['message']}"
              + (f" (baris {d['line']})" if d["line"] else ""))
        print(f"Saran: {d['suggestion']}")
        if out["fix"]:
            print(f"Perbaikan terverifikasi ({out['fix']['note']}):")
            print(out["fix"]["code"])
            print(f"Output setelah perbaikan:\n{out['fix']['stdout']}")
        return
    if args.cmd == "sequence":
        seq = [float(x) if "." in x else int(x)
               for x in args.numbers.split(",") if x.strip()]
        for s in programming.solve_sequence(seq):
            mark = "VERIFIED" if s.verified else "candidate"
            print(f"[{mark}] {s.method}: suku berikutnya {s.answer} "
                  f"({s.explanation})")
        return
    _print_result(solve(args.text, store=Store(args.db)))


if __name__ == "__main__":
    main()
