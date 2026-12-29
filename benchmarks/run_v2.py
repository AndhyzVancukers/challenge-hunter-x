"""Runner benchmark V2 CHALLENGE HUNTER X.

Menjalankan 20 soal V1 (generate.py) + 25 soal baru V2
(generate_v2.py) lewat API publik proyek. Mencatat status
solved-verified / solved-unverified / failed / unavailable, runtime,
dan memori puncak (tracemalloc) per soal. Hasil ditulis ke
benchmarks/RESULTS_V2.md dengan perbandingan V1 vs V2. Kegagalan
tidak dihapus.
"""
import os
import resource
import signal
import sys
import time
import tracemalloc
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from generate import build_cases  # noqa: E402
from generate_v2 import build_cases_v2  # noqa: E402
from run import _dispatch, _score, _Timeout, _alarm, TIMEOUT  # noqa: E402


def _run(cases):
    rows = []
    for case in cases:
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(TIMEOUT)
        tracemalloc.start()
        start = time.time()
        try:
            sols, extra = _dispatch(case)
            status, detail = _score(case, sols, extra)
        except _Timeout:
            status, detail = "failed", f"timeout >{TIMEOUT}s"
        except Exception as exc:
            status, detail = "failed", f"crash {type(exc).__name__}: {exc}"
        finally:
            signal.alarm(0)
        _current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rows.append({**case, "status": status, "detail": detail,
                     "seconds": round(time.time() - start, 2),
                     "peak_kb": round(peak / 1024)})
        print(f"{case['id']:28s} {status:18s} {rows[-1]['seconds']:6.2f}s "
              f"{rows[-1]['peak_kb']:7d}KiB  {detail}")
    return rows


def _table(rows):
    lines = ["| Soal | Kategori | Status | Waktu | Memori puncak | Detail |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        detail = str(r["detail"]).replace("|", "/")[:90]
        lines.append(f"| {r['id']} | {r['category']} | {r['status']} | "
                     f"{r['seconds']:.2f}s | {r['peak_kb']} KiB | {detail} |")
    return "\n".join(lines)


def main():
    old_rows = _run(build_cases())
    new_rows = _run(build_cases_v2())
    old_count = Counter(r["status"] for r in old_rows)
    new_count = Counter(r["status"] for r in new_rows)
    total = old_count + new_count
    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    total_seconds = sum(r["seconds"] for r in old_rows + new_rows)
    max_peak = max(r["peak_kb"] for r in old_rows + new_rows)

    def fmt(counter, n):
        return (f"{counter['solved-verified']} solved-verified, "
                f"{counter['solved-unverified']} solved-unverified, "
                f"{counter['failed']} failed, "
                f"{counter['unavailable']} unavailable dari {n}")

    report = f"""# Hasil benchmark V2 — BRUTAL UPGRADE

Dijalankan dengan `.venv/bin/python benchmarks/run_v2.py` (RapidOCR
tersedia). 20 soal V1 yang sama persis (seed 20261229) dijalankan
ulang, ditambah 25 soal baru V2 (seed 20261230: 5 Hastad angka besar,
5 cipher berlapis, 5 Vigenere, 5 repeating XOR, 5 deret). Generator
independen; solver hanya menerima input soal. Timeout {TIMEOUT} detik
per soal. Memori puncak per soal via tracemalloc; RSS proses maksimum
{rss_kb} KiB. Total waktu solver {total_seconds:.1f} detik, memori
puncak per soal terbesar {max_peak} KiB.

**Skor V2 total: {fmt(total, 45)}**

## Perbandingan V1 vs V2

| Benchmark | Skor |
|---|---|
| V1 (20 soal, sebelum upgrade) | 12 solved-verified, 2 solved-unverified, 6 failed, 0 unavailable dari 20 |
| V2 pada 20 soal lama yang sama | {fmt(old_count, 20)} |
| V2 pada 25 soal baru | {fmt(new_count, 25)} |
| V2 total 45 soal | {fmt(total, 45)} |

## 20 soal lama

{_table(old_rows)}

## 25 soal baru V2

{_table(new_rows)}

## Catatan jujur

- Kegagalan tidak dihapus: soal yang gagal tetap tercatat failed
  dengan sebabnya di tabel.
- RSA 1024-bit kuat tetap tidak terpecahkan (memang tidak diklaim
  bisa); yang berubah adalah kegagalannya kini cepat dan dilaporkan
  jujur dalam anggaran waktu, bukan timeout 30 detik.
- Solusi statistik (Vigenere/XOR teks Inggris tanpa flag) yang benar
  tetapi tanpa bukti verifikasi tetap solved-unverified.
"""
    out = os.path.join(os.path.dirname(__file__), "RESULTS_V2.md")
    with open(out, "w") as fh:
        fh.write(report)
    print(fmt(total, 45))
    print(f"total waktu: {total_seconds:.1f}s, RSS maks: {rss_kb} KiB")
    print(f"ditulis ke {out}")
    return old_rows, new_rows


if __name__ == "__main__":
    main()
