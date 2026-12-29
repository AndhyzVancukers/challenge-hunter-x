import argparse

from .coordinator import solve
from .solvers import aes, debugger, ecc, programming, reverse, screenshot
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
    p = sub.add_parser("aes-ecb", help="dekripsi AES-ECB dari hex kunci+ciphertext")
    p.add_argument("key_hex")
    p.add_argument("ct_hex")
    p = sub.add_parser("ecdlp", help="ECDLP kecil: a b p gx gy qx qy")
    p.add_argument("params", nargs=7, type=int)
    p = sub.add_parser("serve", help="HTTP API lokal (token via env CHX_API_TOKEN)")
    p.add_argument("--host", default=None,
                   help="default 127.0.0.1; 0.0.0.0 hanya dengan token+HTTPS")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--db", default="challenge_hunter_x.db")
    p.add_argument("--cert", default=None, help="sertifikat TLS untuk HTTPS")
    p.add_argument("--key", default=None, help="private key TLS")
    p = sub.add_parser("reverse", help="analisis statis ELF/PE (tidak menjalankan binary)")
    p.add_argument("path")
    p = sub.add_parser("mcp", help="MCP server subset minimal via stdio")
    p.add_argument("--db", default="challenge_hunter_x.db")
    args = parser.parse_args()

    if args.cmd == "serve":
        from . import api
        api.serve(host=args.host, port=args.port, db=args.db,
                  certfile=args.cert, keyfile=args.key)
        return
    if args.cmd == "mcp":
        from . import mcp_server
        mcp_server.serve_stdio(db=args.db)
        return

    if args.cmd == "reverse":
        try:
            print(reverse.format_report(reverse.analyze_file(args.path)))
        except (OSError, ValueError) as exc:
            print(f"Gagal menganalisis: {exc}")
        return
    if args.cmd == "aes-ecb":
        for s in aes.solve_aes_ecb_hex(args.key_hex, args.ct_hex):
            mark = "VERIFIED" if s.verified else "candidate"
            print(f"[{mark}] {s.method}: {s.answer} ({s.explanation})")
        return
    if args.cmd == "ecdlp":
        a, b, p_, gx, gy, qx, qy = args.params
        for s in ecc.solve_ecdlp(a, b, p_, (gx, gy), (qx, qy)):
            mark = "VERIFIED" if s.verified else "candidate"
            print(f"[{mark}] {s.method}: k={s.answer} ({s.explanation})")
        return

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
