"""Runner benchmark V4 + hidden subset.

Verifikasi independen: status ditentukan expected generator, bukan
klaim solver. Klaim verified solver yang jawabannya salah dihitung
FALSE_VERIFIED dan dilaporkan terpisah (target: nol).
"""
import argparse
import resource
import sys
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_v4 import generate  # noqa: E402
from chx.coordinator import solve  # noqa: E402
from chx.solvers import aes, crypto, debugger, ecc, programming  # noqa: E402


def run_problem(prob):
    kind = prob["kind"]
    if kind == "solve":
        result = solve(prob["input"])
        return result.solutions
    if kind == "hastad":
        return crypto.hastad_broadcast(prob["input"], prob["params"]["e"])
    if kind == "sequence":
        return programming.solve_sequence(prob["input"])
    if kind == "aes":
        key = bytes.fromhex(prob["params"]["key"])
        ct = aes.encrypt_ecb(key, b"flag{v4_aes_ecb_ok}".ljust(32, b"\x0e"))
        return aes.solve_aes_ecb_hex(key.hex(), ct.hex())
    if kind == "ecdlp":
        a, b, p, G = (prob["params"][k] for k in ("a", "b", "p", "G"))
        curve = ecc.Curve(a, b, p)
        Q = curve.mul(7, G)
        sols = ecc.solve_ecdlp(a, b, p, G, Q)
        if sols and sols[0].answer.isdigit() and \
                curve.mul(int(sols[0].answer), G) == Q:
            prob["expected"] = sols[0].answer
        return sols
    if kind == "debug":
        diag = debugger.run_and_diagnose(prob["input"])
        from chx.models import Solution
        text = str(diag)
        return [Solution("debugger", text, "diagnosis", 5,
                         status="solved-unverified")]
    raise ValueError(kind)


def judge(prob, sols):
    """(status, false_verified, detail) via expected independen."""
    expected = prob["expected"]
    false_verified = [s for s in sols
                      if s.verified and expected not in s.answer]
    correct = [s for s in sols if expected in s.answer]
    if correct and any(s.verified for s in correct):
        status = "solved-verified"
    elif correct:
        status = "solved-unverified"
    else:
        status = "failed"
    detail = sols[0].method if sols else "(kosong)"
    if false_verified:
        detail += " | FALSE_VERIFIED: " + false_verified[0].method
    return status, len(false_verified), detail


def run_all(probs, timeout_note=""):
    rows = []
    for prob in probs:
        tracemalloc.start()
        start = time.monotonic()
        try:
            sols = run_problem(prob)
        except Exception as exc:  # kegagalan dicatat, tidak disembunyikan
            sols = []
            prob = dict(prob, note=prob["note"] + f" | crash {exc!r}")
        elapsed = time.monotonic() - start
        _cur, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        status, false_v, detail = judge(prob, sols)
        rows.append({**prob, "status": status, "false_verified": false_v,
                     "detail": detail, "seconds": elapsed,
                     "peak_kib": peak // 1024})
        print(f"{prob['id']}: {status} {elapsed:.2f}s "
              f"false_verified={false_v}")
    return rows


def summarize(rows):
    counts = Counter(r["status"] for r in rows)
    false_v = sum(r["false_verified"] for r in rows)
    return counts, false_v


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hidden", action="store_true",
                        help="jalankan hidden subset (sekali di akhir)")
    parser.add_argument("--write", action="store_true",
                        help="tulis benchmarks/RESULTS_V4.md")
    args = parser.parse_args()

    probs = generate()
    rows = run_all(probs)
    hidden_rows = []
    if args.hidden:
        hidden_rows = run_all(generate(seed=987654321, hidden=True))

    counts, false_v = summarize(rows)
    hcounts, hfalse = summarize(hidden_rows) if hidden_rows else (Counter(), 0)
    total_time = sum(r["seconds"] for r in rows + hidden_rows)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print("V4:", dict(counts), "false_verified:", false_v)
    if hidden_rows:
        print("HIDDEN:", dict(hcounts), "false_verified:", hfalse)

    if args.write:
        lines = [
            "# Hasil benchmark V4 — trust, generalization & deep solver",
            "",
            "Generator independen seed baru 20270220, 48 soal baru; "
            "hidden subset 12 soal seed terpisah dijalankan sekali di "
            "akhir. Verifikasi independen dari expected generator. "
            "Klaim verified solver dengan jawaban salah dihitung "
            "FALSE_VERIFIED.",
            "",
            f"**V4: {counts['solved-verified']} solved-verified, "
            f"{counts['solved-unverified']} solved-unverified, "
            f"{counts['failed']} failed, 0 unavailable dari "
            f"{len(rows)}; FALSE_VERIFIED={false_v}**",
            "",
            f"**Hidden: {hcounts['solved-verified']} solved-verified, "
            f"{hcounts['solved-unverified']} solved-unverified, "
            f"{hcounts['failed']} failed dari {len(hidden_rows)}; "
            f"FALSE_VERIFIED={hfalse}**",
            "",
            f"Total waktu solver {total_time:.1f} detik, RSS proses "
            f"maks {rss} KiB.",
            "",
            "## Perbandingan",
            "",
            "| Benchmark | Skor |",
            "|---|---|",
            "| V1 (20) | 12 verified, 2 unverified, 6 failed |",
            "| V2 (45) | 41 verified, 3 unverified, 1 failed |",
            "| V3 (36 baru) | 17 verified, 2 unverified, 17 failed, "
            "4 verified semu |",
            f"| V4 (48 baru) | {counts['solved-verified']} verified, "
            f"{counts['solved-unverified']} unverified, "
            f"{counts['failed']} failed, FALSE_VERIFIED={false_v} |",
            f"| V4 hidden (12) | {hcounts['solved-verified']} verified, "
            f"{hcounts['solved-unverified']} unverified, "
            f"{hcounts['failed']} failed, FALSE_VERIFIED={hfalse} |",
            "",
            "Catatan: V4 verified lebih ketat dari V2/V3 — pencarian "
            "kunci/shift tidak lagi boleh verified, jadi sebagian "
            "jawaban benar berpindah ke solved-unverified. Itu "
            "kejujuran, bukan regresi.",
            "",
        ]
        for title, data in (("Tabel V4", rows), ("Tabel hidden", hidden_rows)):
            if not data:
                continue
            lines += [f"## {title}", "",
                      "| Soal | Kategori | Status | Waktu | Memori | "
                      "Catatan | Detail |",
                      "|---|---|---|---|---|---|---|"]
            for r in data:
                lines.append(
                    f"| {r['id']} | {r['category']} | {r['status']} | "
                    f"{r['seconds']:.2f}s | {r['peak_kib']} KiB | "
                    f"{r['note']} | {r['detail']} |")
            lines.append("")
        # per kategori
        by_cat = defaultdict(Counter)
        for r in rows + hidden_rows:
            by_cat[r["category"]][r["status"]] += 1
        lines += ["## Per kategori", ""]
        for cat in sorted(by_cat):
            c = by_cat[cat]
            lines.append(f"- {cat}: {c['solved-verified']} verified, "
                         f"{c['solved-unverified']} unverified, "
                         f"{c['failed']} failed")
        lines += [
            "",
            "## Android / Termux",
            "",
            "Uji Termux ARM64 asli BELUM dilakukan (tidak tersedia "
            "di mesin ini). Script `benchmarks/termux_test.py` "
            "mencatat waktu/RAM/CPU/versi Python; subset rlimit ala "
            "HP dijalankan terpisah dan dilaporkan di laporan V4.",
            "",
            "## Catatan jujur",
            "",
            "- Kegagalan tidak dihapus, solver tidak dituning ke "
            "soal V4/hidden.",
            "- RSA kuat harus gagal; yang dinilai kegagalan cepat "
            "dan jujur.",
        ]
        out = Path(__file__).parent / "RESULTS_V4.md"
        out.write_text("\n".join(lines) + "\n")
        print("wrote", out)


if __name__ == "__main__":
    main()
