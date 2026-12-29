"""Programming solver dasar: pola deret, brute force kecil terbatas, dan
runner solusi Python dengan assert verifikasi.

Semua pencarian dibatasi (bounded) agar hemat komputasi dan aman di
Termux ARM64. Solusi hanya verified bila assert/uji internal lolos.
"""
import itertools
import math
import string
from fractions import Fraction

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

    # Prima: suku adalah bilangan prima berurutan (offset bebas).
    primes = _primes_upto(max(max(seq) * 3 + 100, 10000)) if all(
        isinstance(x, int) and x > 0 for x in seq) else []
    if primes and all(x in primes for x in seq):
        idx = [primes.index(x) for x in seq]
        if idx == list(range(idx[0], idx[0] + len(seq))):
            sols.append(Solution(
                "sequence primes", str(primes[idx[0] + len(seq)]),
                "bilangan prima berurutan", 10, True,
                "semua suku prima berurutan"))
        # Prime-indexed: suku ke-i adalah prima ke-(offset+i) dikali pola
        # indeks tetap sudah tercakup di atas; prime gaps di bawah.
    # Prime gaps: suku adalah selisih prima berurutan dari suatu awal.
    if primes and len(seq) >= 4:
        gaps = [b - a for a, b in zip(primes, primes[1:])]
        for start in range(len(gaps) - len(seq)):
            if gaps[start:start + len(seq)] == list(seq):
                sols.append(Solution(
                    "sequence prime gaps", str(gaps[start + len(seq)]),
                    f"selisih prima mulai dari {primes[start]}", 8, True,
                    "cocok dengan selisih prima berurutan"))
                break
    # Polinomial derajat <=3: beda hingga ke-d konstan (validasi semua).
    for degree in (3,):
        row = list(seq)
        for _ in range(degree):
            row = [b - a for a, b in zip(row, row[1:])]
        if len(row) >= 2 and len(set(row)) == 1 and row[0] != 0:
            # Ekstrapolasi Newton maju.
            rows = [list(seq)]
            for _ in range(degree):
                rows.append([b - a for a, b in zip(rows[-1], rows[-1][1:])])
            nxt = sum(rows[d][0] * math.comb(len(seq), d)
                      for d in range(degree + 1))
            sols.append(Solution(
                f"sequence polynomial degree {degree}", str(nxt),
                f"beda hingga ke-{degree} konstan {row[0]}", 8, True,
                "beda hingga konstan untuk semua suku"))
    # Alternating: subderet genap/ganjil masing-masing aritmetika.
    if len(seq) >= 5:
        even, odd = seq[0::2], seq[1::2]
        def _arith(part):
            d = [b - a for a, b in zip(part, part[1:])]
            return d[0] if d and len(set(d)) == 1 else None
        d_even, d_odd = _arith(even), _arith(odd)
        if d_even is not None and d_odd is not None \
                and len(set(diffs)) > 1:
            nxt = (even[-1] + d_even) if len(seq) % 2 == 0 \
                else (odd[-1] + d_odd)
            sols.append(Solution(
                "sequence alternating arithmetic", str(nxt),
                f"subderet genap beda {d_even}, ganjil beda {d_odd}",
                8, True, "kedua subderet aritmetika"))
    # Rekursif linear orde-2: a(n)=p*a(n-1)+q*a(n-2), p,q rasional.
    if len(seq) >= 5:
        # Selesaikan p,q dari dua persamaan pertama, validasi sisanya.
        a1, a2, a3, a4 = seq[0], seq[1], seq[2], seq[3]
        det = a2 * a2 - a1 * a3
        if det != 0:
            p = Fraction(a3 * a2 - a1 * a4, det)
            q = Fraction(a2 * a4 - a3 * a3, det)
            if all(seq[i] == p * seq[i - 1] + q * seq[i - 2]
                   for i in range(2, len(seq))) and not (
                    p == 1 and q == 1):
                nxt = p * seq[-1] + q * seq[-2]
                nxt = int(nxt) if nxt.denominator == 1 else float(nxt)
                sols.append(Solution(
                    "sequence linear recurrence", str(nxt),
                    f"a(n) = {p}*a(n-1) + {q}*a(n-2)", 8, True,
                    "rekurensi cocok untuk semua suku"))
    # Kandidat berperingkat; pola sederhana didahulukan, ambiguitas
    # dinyatakan: lebih dari satu pola cocok bukan jawaban pasti tunggal.
    sols.sort(key=lambda s: s.score, reverse=True)
    if len(sols) > 1:
        for s in sols:
            s.explanation += f" ({len(sols)} pola cocok; peringkat skor)"
    return sols


def _primes_upto(limit):
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = b"\x00" * len(sieve[i * i::i])
    return [i for i, is_p in enumerate(sieve) if is_p]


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
