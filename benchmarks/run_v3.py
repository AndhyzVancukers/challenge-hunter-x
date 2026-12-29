"""Runner benchmark V3 — generalisasi, verifikasi independen.

Status ditentukan verifikasi independen generator (expected), bukan
klaim solver: solved-verified hanya bila jawaban benar DAN solver
mengklaim verified; benar tanpa klaim = solved-unverified; klaim
verified tetapi salah = failed (dicatat sebagai klaim semu).
Subset batas sumber daya ala HP dijalankan subprocess terpisah dengan
rlimit (lihat phone_subset.py) — BUKAN uji Termux asli.
"""
import json
import os
import resource
import signal
import subprocess
import sys
import time
import tracemalloc
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from generate_v3 import build_cases_v3  # noqa: E402
from run import _dispatch, _Timeout, _alarm  # noqa: E402

TIMEOUT = 30


def _independent_hit(case, sols, extra):
    expected, check = case["expected"], case["check"]
    if check == "roots":
        for s in sols:
            try:
                if sorted(float(x) for x in s.answer.split(",")) == \
                        sorted(expected):
                    return s
            except ValueError:
                continue
        return None
    if check == "debug_fix":
        dbg = extra.get("debug") or {}
        if dbg.get("fix") and expected in dbg["fix"]["stdout"]:
            return dbg["fix"]
        return None
    if expected == "binary-0-255":
        return None  # solver teks tidak bisa membuktikan biner utuh
    for s in sols:
        if expected in s.answer:
            return s
    return None


def _run(cases):
    rows = []
    for case in cases:
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(TIMEOUT)
        tracemalloc.start()
        start = time.time()
        claim = False
        try:
            sols, extra = _dispatch(case)
            claim = any(getattr(s, "verified", False) for s in sols)
            hit = _independent_hit(case, sols, extra)
            if hit is not None:
                status = ("solved-verified" if claim or
                          case["check"] == "debug_fix"
                          else "solved-unverified")
                detail = getattr(hit, "method", "fix terverifikasi")
            elif claim:
                status = "failed"
                detail = "KLAIM VERIFIED SEMU: solver verified, " \
                         "verifikasi independen gagal"
            else:
                status = "failed"
                best = sols[0].answer[:70] if sols else "(kosong)"
                detail = f"terbaik: {best}"
        except _Timeout:
            status, detail = "failed", f"timeout >{TIMEOUT}s"
        except Exception as exc:
            status, detail = "failed", f"crash {type(exc).__name__}: {exc}"
        finally:
            signal.alarm(0)
        _cur, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rows.append({**case, "status": status, "detail": detail,
                     "seconds": round(time.time() - start, 2),
                     "peak_kb": round(peak / 1024)})
        print(f"{case['id']:26s} {status:18s} "
              f"{rows[-1]['seconds']:6.2f}s {rows[-1]['peak_kb']:7d}KiB "
              f"{detail}")
    return rows


def _phone_subset(cases, limit=12):
    """Subset subprocess rlimit ala HP: AS 512MiB, CPU 10s, wall 15s."""
    out = []
    for case in cases[:limit]:
        start = time.time()
        try:
            proc = subprocess.run(
                [sys.executable,
                 os.path.join(os.path.dirname(__file__),
                              "phone_subset.py"), case["id"]],
                capture_output=True, text=True, timeout=15)
            line = proc.stdout.strip().splitlines()[-1] \
                if proc.stdout.strip() else "{}"
            data = json.loads(line)
            out.append((case["id"], data.get("status", "failed"),
                        round(time.time() - start, 2),
                        data.get("detail", proc.stderr[-80:])))
        except subprocess.TimeoutExpired:
            out.append((case["id"], "failed", 15.0,
                        "timeout subset HP 15s"))
    return out


def main():
    cases = build_cases_v3()
    rows = _run(cases)
    phone = _phone_subset(cases)
    count = Counter(r["status"] for r in rows)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    total_s = sum(r["seconds"] for r in rows)
    max_peak = max(r["peak_kb"] for r in rows)

    def fmt(c, n):
        return (f"{c['solved-verified']} solved-verified, "
                f"{c['solved-unverified']} solved-unverified, "
                f"{c['failed']} failed, {c['unavailable']} unavailable "
                f"dari {n}")

    table = "\n".join(
        ["| Soal | Kategori | Status | Waktu | Memori | Catatan soal | Detail |",
         "|---|---|---|---|---|---|---|"] +
        [f"| {r['id']} | {r['category']} | {r['status']} | "
         f"{r['seconds']:.2f}s | {r['peak_kb']} KiB | {r['note']} | "
         f"{str(r['detail']).replace('|', '/')[:80]} |" for r in rows])
    phone_table = "\n".join(
        ["| Soal | Status subset | Waktu | Detail |", "|---|---|---|---|"] +
        [f"| {i} | {s} | {t:.2f}s | {str(d).replace('|', '/')[:80]} |"
         for i, s, t, d in phone])
    by_cat = {}
    for r in rows:
        by_cat.setdefault(r["category"], Counter())[r["status"]] += 1
    cat_lines = "\n".join(
        f"- {cat}: {fmt(c, sum(c.values()))}"
        for cat, c in sorted(by_cat.items()))

    report = f"""# Hasil benchmark V3 — generalisasi & stress test

Generator independen seed BARU 20270115, 36 soal baru, tidak memakai
ulang soal/paragraf V1/V2. Verifikasi independen: status ditentukan
jawaban generator, bukan klaim solver. Timeout {TIMEOUT} detik/soal.
Total waktu solver {total_s:.1f} detik, memori puncak per soal
terbesar {max_peak} KiB (tracemalloc), RSS proses maks {rss} KiB.
Audit pendahulu: `benchmarks/AUDIT_V3.md`.

**Skor V3: {fmt(count, len(rows))}**

## Per kategori

{cat_lines}

## Perbandingan

| Benchmark | Skor |
|---|---|
| V1 (20 soal) | 12 verified, 2 unverified, 6 failed |
| V2 (45 soal, termasuk soal lama) | 41 verified, 3 unverified, 1 failed |
| V3 (36 soal baru, seed baru) | {fmt(count, len(rows))} |

V3 sengaja lebih sulit dan tidak dikenal solver; skornya tidak
sebanding langsung dengan V2 dan tidak diklaim sebagai peningkatan.

## Tabel V3

{table}

## Subset batas sumber daya ala HP (bukan Termux asli)

12 soal pertama dijalankan ulang di subprocess dengan
`resource.setrlimit`: memori virtual 512 MiB, CPU 10 detik, wall
timeout 15 detik. Ini menyerupai batas HP, BUKAN pengujian Android
Termux ARM64 asli — lingkungan itu tidak tersedia di mesin ini dan
uji aslinya belum dilakukan.

{phone_table}

Untuk uji Termux asli di HP Andhy:
`pkg install python git && git clone https://github.com/AndhyzVancukers/challenge-hunter-x && cd challenge-hunter-x && python benchmarks/run_v3.py`
lalu bandingkan tabelnya dengan hasil di atas.

## Catatan jujur

- Kegagalan tidak dihapus dan tidak dituning ke soal V3.
- RSA kuat 2048-bit memang harus gagal; yang dinilai adalah
  kegagalan cepat dan jujur.
- Klaim verified solver yang tidak lolos verifikasi independen
  dicatat failed sebagai klaim semu bila terjadi.
"""
    out = os.path.join(os.path.dirname(__file__), "RESULTS_V3.md")
    with open(out, "w") as fh:
        fh.write(report)
    print(fmt(count, len(rows)))
    print(f"total {total_s:.1f}s RSS maks {rss} KiB -> {out}")
    return rows


if __name__ == "__main__":
    main()
