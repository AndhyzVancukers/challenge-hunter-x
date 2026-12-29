"""Programming solver dasar: pola deret, brute force kecil terbatas, dan
runner solusi Python dengan assert verifikasi.

Semua pencarian dibatasi (bounded) agar hemat komputasi dan aman di
Termux ARM64. Solusi hanya verified bila assert/uji internal lolos.
"""
import itertools
import string

from ..models import Solution
from .debugger import run_code


def solve_sequence(seq):
    """Deteksi pola deret: aritmetika, geometri, kuadrat, Fibonacci-like.
    Mengembalikan Solution dengan suku berikutnya, terverifikasi dengan
    mencocokkan seluruh suku yang diberikan."""
    sols = []
    if len(seq) < 3:
        return sols
    diffs = [b - a for a, b in zip(seq, seq[1:])]
    if len(set(diffs)) == 1:
        nxt = seq[-1] + diffs[0]
        sols.append(Solution("sequence arithmetic", str(nxt),
                             f"beda tetap {diffs[0]}", 10, True,
                             "semua beda sama"))
    if all(a != 0 for a in seq):
        ratios = [b / a for a, b in zip(seq, seq[1:])]
        if len(set(ratios)) == 1:
            nxt = seq[-1] * ratios[0]
            if float(nxt).is_integer():
                nxt = int(nxt)
            sols.append(Solution("sequence geometric", str(nxt),
                                 f"rasio tetap {ratios[0]}", 10, True,
                                 "semua rasio sama"))
    # Kuadrat: beda kedua tetap.
    d2 = [b - a for a, b in zip(diffs, diffs[1:])]
    if len(d2) >= 1 and len(set(d2)) == 1 and len(set(diffs)) > 1:
        nxt = seq[-1] + diffs[-1] + d2[0]
        sols.append(Solution("sequence quadratic", str(nxt),
                             f"beda kedua tetap {d2[0]}", 9, True,
                             "beda kedua konstan"))
    if all(seq[i] == seq[i - 1] + seq[i - 2] for i in range(2, len(seq))):
        nxt = seq[-1] + seq[-2]
        sols.append(Solution("sequence fibonacci-like", str(nxt),
                             "suku = jumlah dua suku sebelumnya", 9, True,
                             "cocok untuk semua suku"))
    return sols


def brute_force_pin(check, length=4, charset=string.digits, limit=200_000):
    """Brute force terbatas: cari kandidat pertama yang lolos check().
    Berhenti setelah limit percobaan. Mengembalikan Solution atau []."""
    tried = 0
    for combo in itertools.product(charset, repeat=length):
        tried += 1
        if tried > limit:
            return [Solution("brute force", "tidak ketemu dalam batas",
                             f"batas {limit} percobaan tercapai", 0, False,
                             f"{tried - 1} percobaan")]
        candidate = "".join(combo)
        if check(candidate):
            return [Solution("brute force", candidate,
                             f"ketemu setelah {tried} percobaan", 10, True,
                             "check() lolos")]
    return [Solution("brute force", "tidak ketemu",
                     "seluruh ruang kandidat habis", 0, False,
                     f"{tried} percobaan")]


def run_solution(code, tests, timeout=5):
    """Jalankan kode solusi + assert verifikasi di subprocess terbatas.

    tests: daftar string assert, mis. "assert f(2) == 4".
    Verified hanya bila semua assert lolos (exit code 0)."""
    full = code + "\n" + "\n".join(tests) + "\nprint('ALL_TESTS_PASS')\n"
    run = run_code(full, timeout=timeout)
    ok = run["ok"] and "ALL_TESTS_PASS" in run["stdout"]
    return Solution(
        "programming runner", run["stdout"].strip()[:500],
        f"{len(tests)} assert verifikasi", 10 if ok else 0, ok,
        "semua assert lolos" if ok else run["stderr"].strip()[-300:],
    )
