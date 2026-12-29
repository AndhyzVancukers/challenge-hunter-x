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
    """Deteksi pola deret. Pola yang cocok ke semua suku adalah bukti
    kuat tetapi BUKAN verifikasi suku berikutnya (ambiguitas selalu
    mungkin), jadi statusnya solved-unverified."""
    sols = []
    if len(seq) < 3:
        return sols
    diffs = [b - a for a, b in zip(seq, seq[1:])]
    if len(set(diffs)) == 1:
        nxt = seq[-1] + diffs[0]
        sols.append(Solution("sequence arithmetic", str(nxt),
                             f"beda tetap {diffs[0]}", 10, False,
                             "semua beda sama"))
    if all(a != 0 for a in seq):
        ratios = [b / a for a, b in zip(seq, seq[1:])]
        if len(set(ratios)) == 1:
            nxt = seq[-1] * ratios[0]
            if float(nxt).is_integer():
                nxt = int(nxt)
            sols.append(Solution("sequence geometric", str(nxt),
                                 f"rasio tetap {ratios[0]}", 10, False,
                                 "semua rasio sama"))
    # Kuadrat: beda kedua tetap.
    d2 = [b - a for a, b in zip(diffs, diffs[1:])]
    if len(d2) >= 1 and len(set(d2)) == 1 and len(set(diffs)) > 1:
        nxt = seq[-1] + diffs[-1] + d2[0]
        sols.append(Solution("sequence quadratic", str(nxt),
                             f"beda kedua tetap {d2[0]}", 9, False,
                             "beda kedua konstan"))
    if all(seq[i] == seq[i - 1] + seq[i - 2] for i in range(2, len(seq))):
        nxt = seq[-1] + seq[-2]
        sols.append(Solution("sequence fibonacci-like", str(nxt),
                             "suku = jumlah dua suku sebelumnya", 9, False,
                             "cocok untuk semua suku"))

    # Prima: suku adalah bilangan prima berurutan (offset bebas).
    primes = _primes_upto(max(max(seq) * 3 + 100, 10000)) if all(
        isinstance(x, int) and x > 0 for x in seq) else []
    if primes and all(x in primes for x in seq):
        idx = [primes.index(x) for x in seq]
        if idx == list(range(idx[0], idx[0] + len(seq))):
            sols.append(Solution(
                "sequence primes", str(primes[idx[0] + len(seq)]),
                "bilangan prima berurutan", 10, False,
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
                    f"selisih prima mulai dari {primes[start]}", 8, False,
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
                f"beda hingga ke-{degree} konstan {row[0]}", 8, False,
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
                8, False, "kedua subderet aritmetika"))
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
                    f"a(n) = {p}*a(n-1) + {q}*a(n-2)", 8, False,
                    "rekurensi cocok untuk semua suku"))
    # Tribonacci: suku = jumlah tiga sebelumnya.
    if len(seq) >= 5 and all(
            seq[i] == seq[i-1] + seq[i-2] + seq[i-3]
            for i in range(3, len(seq))):
        sols.append(Solution(
            "sequence tribonacci", str(seq[-1] + seq[-2] + seq[-3]),
            "suku = jumlah tiga suku sebelumnya", 9, False,
            "cocok untuk semua suku"))
    # Faktorial (dengan offset tetap opsional): a(n) = (offset+n)! + c.
    if len(seq) >= 4 and all(isinstance(x, int) for x in seq):
        for offset in range(0, 8):
            base = [math.factorial(offset + i + 1)
                    for i in range(len(seq))]
            diffs_f = [s - b for s, b in zip(seq, base)]
            if len(set(diffs_f)) == 1:
                nxt = math.factorial(offset + len(seq) + 1) + diffs_f[0]
                sols.append(Solution(
                    "sequence factorial", str(nxt),
                    f"faktorial offset {offset} + {diffs_f[0]}", 9,
                    False, "cocok untuk semua suku"))
                break
    # Alternating geometri: subderet genap/ganjil geometri.
    if len(seq) >= 5 and all(a != 0 for a in seq):
        def _geom(part):
            r = [Fraction(b, a) for a, b in zip(part, part[1:])]
            return r[0] if r and len(set(r)) == 1 else None
        even, odd = seq[0::2], seq[1::2]
        r_even, r_odd = _geom(even), _geom(odd)
        if r_even is not None and r_odd is not None \
                and len(set(diffs)) > 1:
            nxt = (even[-1] * r_even) if len(seq) % 2 == 0 \
                else (odd[-1] * r_odd)
            nxt = int(nxt) if nxt.denominator == 1 else float(nxt)
            sols.append(Solution(
                "sequence alternating geometric", str(nxt),
                f"subderet genap rasio {r_even}, ganjil {r_odd}", 8,
                False, "kedua subderet geometri"))
    # Kombinasi: a(n) = n-th prime + arithmetic, prime gaps offset
    # sudah ditangani di atas dengan awal bebas.
    if primes and len(seq) >= 4:
        for start in range(0, min(len(primes) - len(seq), 200)):
            rest = [s - primes[start + i] for i, s in enumerate(seq)]
            d = [b - a for a, b in zip(rest, rest[1:])]
            if d and len(set(d)) == 1 and d[0] != 0:
                nxt = primes[start + len(seq)] + rest[-1] + d[0]
                sols.append(Solution(
                    "sequence prime+arithmetic", str(nxt),
                    f"prima mulai {primes[start]} + aritmetika beda {d[0]}",
                    7, False, "cocok untuk semua suku"))
                break
    # Pangkat + offset: a(n) = (offset+n)^p + c, p=2,3.
    if len(seq) >= 4 and all(isinstance(x, int) for x in seq):
        for power in (2, 3):
            done = False
            for offset in range(0, 10):
                base = [(offset + i + 1) ** power
                        for i in range(len(seq))]
                diffs_p = [s - b for s, b in zip(seq, base)]
                if len(set(diffs_p)) == 1:
                    nxt = (offset + len(seq) + 1) ** power + diffs_p[0]
                    sols.append(Solution(
                        f"sequence power {power}",
                        str(nxt),
                        f"(n+{offset + 1})^{power} + {diffs_p[0]}",
                        8, False, "cocok untuk semua suku"))
                    done = True
                    break
            if done:
                continue
    # Eksponensial + linear: a(n) = r^(n+offset) + c*n + d (campuran).
    if len(seq) >= 5 and all(isinstance(x, int) for x in seq):
        for r in (2, 3, 4, 5, 10):
          for coeff in (1, 2, 3, 4, 5):
            for offset in range(0, 4):
                rest = [s - coeff * r ** (offset + i)
                        for i, s in enumerate(seq)]
                d = [b - a for a, b in zip(rest, rest[1:])]
                if d and len(set(d)) == 1:
                    nxt = coeff * r ** (offset + len(seq)) + rest[-1] + d[0]
                    sols.append(Solution(
                        "sequence exponential+linear", str(nxt),
                        f"{coeff}*{r}^(n+{offset}) + aritmetika beda {d[0]}",
                        7, False, "cocok untuk semua suku"))
                    break
            else:
                continue
            break
    # Rekurensi linear orde-3 umum: a(n)=p*a(n-1)+q*a(n-2)+r*a(n-3),
    # koefisien rasional kecil, validasi semua suku (bukan Tribonacci
    # saja). Selesaikan dari 3 persamaan pertama via eliminasi Fraction.
    if len(seq) >= 7 and all(isinstance(x, int) for x in seq):
        rows = [[Fraction(seq[i - 1]), Fraction(seq[i - 2]),
                 Fraction(seq[i - 3]), Fraction(seq[i])]
                for i in (3, 4, 5)]
        ok = True
        for col in range(3):
            pivot = next((r for r in range(col, 3)
                          if rows[r][col] != 0), None)
            if pivot is None:
                ok = False
                break
            rows[col], rows[pivot] = rows[pivot], rows[col]
            div = rows[col][col]
            rows[col] = [v / div for v in rows[col]]
            for r in range(3):
                if r != col and rows[r][col] != 0:
                    factor = rows[r][col]
                    rows[r] = [a - factor * b
                               for a, b in zip(rows[r], rows[col])]
        if ok:
            p, q, r3 = rows[0][3], rows[1][3], rows[2][3]
            if all(seq[i] == p * seq[i - 1] + q * seq[i - 2]
                   + r3 * seq[i - 3] for i in range(3, len(seq))) \
                    and not (p == 1 and q == 1 and r3 == 1):
                nxt = p * seq[-1] + q * seq[-2] + r3 * seq[-3]
                nxt = int(nxt) if nxt.denominator == 1 else float(nxt)
                sols.append(Solution(
                    "sequence linear recurrence order 3", str(nxt),
                    f"a(n) = {p}*a(n-1) + {q}*a(n-2) + {r3}*a(n-3)",
                    7, False, "rekurensi orde-3 cocok untuk semua suku"))
    # Kandidat berperingkat; pola sederhana didahulukan, ambiguitas
    # dinyatakan: lebih dari satu pola cocok bukan jawaban pasti tunggal.
    sols.sort(key=lambda s: s.score, reverse=True)
    answers = {s.answer for s in sols}
    if len(sols) > 1:
        note = (f" ({len(sols)} pola cocok"
                + (f", {len(answers)} jawaban berbeda: AMBIGU, "
                   "bukan pola unik" if len(answers) > 1 else
                   ", jawaban sama") + "; peringkat skor)")
        for s in sols:
            s.explanation += note
            s.status = "solved-unverified"
    elif sols:
        sols[0].status = "solved-unverified"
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
                             "check() lolos", proof="assert-rerun")]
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
        proof="assert-rerun" if ok else "",
    )
