import math
import time

from ..models import Solution


def _int_to_text(n):
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return raw.decode("utf-8", errors="replace")


def factor_small(n, limit=1_000_000):
    """Trial division up to limit; returns (p, q) or None."""
    if n % 2 == 0:
        return 2, n // 2
    i = 3
    while i <= limit and i * i <= n:
        if n % i == 0:
            return i, n // i
        i += 2
    return None


def integer_nth_root(x, n):
    """Akar ke-n integer eksak (floor) via Newton, tanpa float.

    Mengembalikan r dengan r**n <= x < (r+1)**n, atau None untuk input
    tidak valid. Tidak ada kehilangan presisi pada bilangan berapa pun
    besarnya."""
    if n <= 0 or x < 0:
        return None
    if x in (0, 1) or n == 1:
        return x
    # Tebakan awal dari panjang bit: 2**ceil(bits/n) >= akar sebenarnya.
    r = 1 << ((x.bit_length() + n - 1) // n)
    while True:
        nxt = ((n - 1) * r + x // r ** (n - 1)) // n
        if nxt >= r:
            break
        r = nxt
    while r ** n > x:
        r -= 1
    while (r + 1) ** n <= x:
        r += 1
    return r


def solve_rsa(n, e, c):
    sols = []
    # Small exponent: c may be m**e without modular wrap.
    if e <= 5:
        root = integer_nth_root(c, e)
        if root and root**e == c:
            sols.append(Solution("rsa small exponent", _int_to_text(root),
                                 "c = m^e tanpa wrap modulo", 10, True,
                                 "root**e == c", proof="rsa-pow-check"))
    fac = factor_small(n)
    if fac:
        p, q = fac
        phi = (p - 1) * (q - 1)
        try:
            d = pow(e, -1, phi)
            m = pow(c, d, n)
            sols.append(Solution("rsa factor small n", _int_to_text(m),
                                 f"n terfaktor p={p}, q={q}; d dari phi",
                                 10, pow(m, e, n) == c, "pow(m,e,n)==c",
                                 proof="rsa-pow-check"))
        except ValueError:
            pass
    return sols


def solve_rsa_common_modulus(n, e1, c1, e2, c2):
    g, s, t = _egcd(e1, e2)
    if g != 1:
        return []
    m = (pow(c1, s, n) * pow(c2, t, n)) % n
    return [Solution("rsa common modulus", _int_to_text(m),
                     "Bezout dari dua eksponen pada modulus sama",
                     10, pow(m, e1, n) == c1, "pow(m,e1,n)==c1",
                     proof="rsa-pow-check")]


def _egcd(a, b):
    if b == 0:
        return a, 1, 0
    g, s, t = _egcd(b, a % b)
    return g, t, s - (a // b) * t


def aes_available():
    try:
        import Crypto  # noqa: F401
        return True
    except ImportError:
        return False


# --- RSA lanjutan: serangan dibatasi iterasi DAN deadline waktu dinding ---

def _expired(deadline):
    return deadline is not None and time.monotonic() >= deadline


def fermat_factor(n, max_iter=1_000_000, deadline=None):
    """Faktor n bila p dan q berdekatan. None bila lewat batas/deadline."""
    a = math.isqrt(n)
    if a * a == n:
        return a, a
    a += 1
    for i in range(max_iter):
        if i % 4096 == 0 and _expired(deadline):
            return None
        b2 = a * a - n
        b = math.isqrt(b2)
        if b * b == b2:
            return a - b, a + b
        a += 1
    return None


def pollard_rho(n, max_iter=2_000_000, deadline=None):
    """Pollard rho batched-gcd dengan batas iterasi dan deadline.

    Faktor nontrivial/None. Pemeriksaan deadline berkala memastikan
    n besar yang kuat berhenti pada batas waktu, bukan batas iterasi."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    for c in (1, 2, 3, 5, 7):
        x = y = 2
        steps = 0
        while steps < max_iter:
            if _expired(deadline):
                return None
            # Satu batch: kumpulkan produk selisih, satu gcd per batch.
            prod = 1
            x0 = x
            batch = min(128, max_iter - steps)
            for _ in range(batch):
                x = (x * x + c) % n
                y = (y * y + c) % n
                y = (y * y + c) % n
                prod = prod * abs(x - y) % n
            steps += batch
            d = math.gcd(prod, n)
            if d == n:
                # Batch menelan faktor; ulangi langkah demi langkah.
                x, d = x0, 1
                while d == 1:
                    x = (x * x + c) % n
                    y = (y * y + c) % n
                    y = (y * y + c) % n
                    d = math.gcd(abs(x - y), n)
            if 1 < d < n:
                return d
            if d == n:
                break
    return None


def _continued_fraction(num, den):
    while den:
        q = num // den
        yield q
        num, den = den, num - q * den


def _convergents(num, den):
    n0, n1, d0, d1 = 0, 1, 1, 0
    for q in _continued_fraction(num, den):
        n0, n1 = n1, q * n1 + n0
        d0, d1 = d1, q * d1 + d0
        yield n1, d1


def wiener_attack(n, e, deadline=None):
    """d kecil: konvergen pecahan berlanjut e/n. Mengembalikan d/None."""
    for k, d in _convergents(e, n):
        if _expired(deadline):
            return None
        if k == 0 or d == 0:
            continue
        if (e * d - 1) % k:
            continue
        phi = (e * d - 1) // k
        s = n - phi + 1
        disc = s * s - 4 * n
        if disc < 0:
            continue
        root = math.isqrt(disc)
        if root * root == disc and (s + root) % 2 == 0:
            return d
    return None


def _crt(remainders, moduli):
    """CRT untuk modulus pairwise coprime. ValueError bila tidak coprime."""
    x, M = 0, 1
    for r, m in zip(remainders, moduli):
        if math.gcd(M, m) != 1:
            raise ValueError("modulus tidak pairwise coprime")
        inv = pow(M, -1, m)
        x = x + M * ((r - x) * inv % m)
        M *= m
        x %= M
    return x, M


def _int_nth_root(x, n):
    """Akar ke-n eksak hanya bila x pangkat n sempurna, else None."""
    root = integer_nth_root(x, n)
    if root is not None and root ** n == x:
        return root
    return None


def hastad_broadcast(pairs, e):
    """e sama, pesan sama, banyak modulus: CRT lalu akar ke-e eksak.

    Gagal jujur (Solution unverified) bila modulus tidak pairwise
    coprime atau hasil CRT bukan pangkat e sempurna."""
    if len(pairs) < e:
        return [Solution("rsa hastad broadcast", "gagal: pasangan kurang",
                         f"butuh >= {e} pasangan, ada {len(pairs)}",
                         0, False, "")]
    moduli = [n for n, _ in pairs]
    for i in range(len(moduli)):
        for j in range(i + 1, len(moduli)):
            g = math.gcd(moduli[i], moduli[j])
            if g != 1:
                return [Solution(
                    "rsa hastad broadcast", "gagal: modulus tidak coprime",
                    f"gcd(n{i}, n{j}) = {g} != 1; asumsi CRT Hastad "
                    "tidak berlaku (coba common factor antar modulus)",
                    0, False, "")]
    c, _ = _crt([c for _, c in pairs], moduli)
    m = _int_nth_root(c, e)
    if m is None:
        return [Solution("rsa hastad broadcast",
                         "gagal: CRT bukan pangkat sempurna",
                         "pesan mungkin tidak sama / ter-padding, atau "
                         "pasangan kurang", 0, False, "")]
    ok = all(pow(m, e, n) == ci for n, ci in pairs)
    return [Solution("rsa hastad broadcast", _int_to_text(m),
                     f"CRT {len(pairs)} modulus coprime, akar ke-{e} eksak",
                     10, ok, "m**e == CRT dan pow(m,e,ni)==ci semua",
                     proof="rsa-pow-check")]


def common_factor(moduli):
    """Pasangan modulus yang berbagi faktor prima. [(i, j, p), ...]"""
    out = []
    for i in range(len(moduli)):
        for j in range(i + 1, len(moduli)):
            g = math.gcd(moduli[i], moduli[j])
            if 1 < g < min(moduli[i], moduli[j]):
                out.append((i, j, g))
    return out


def crt_decrypt(c, p, q, d):
    """Dekripsi RSA via CRT (Garner), lebih cepat untuk n besar."""
    dp, dq = d % (p - 1), d % (q - 1)
    m1, m2 = pow(c, dp, p), pow(c, dq, q)
    h = (pow(q, -1, p) * (m1 - m2)) % p
    return m2 + h * q


def _decrypt_with_factors(n, e, c, p, q, method):
    phi = (p - 1) * (q - 1)
    try:
        d = pow(e, -1, phi)
    except ValueError:
        return []
    m = crt_decrypt(c, p, q, d)
    return [Solution(method, _int_to_text(m),
                     f"n terfaktor, dekripsi CRT", 10,
                     pow(m, e, n) == c, "pow(m,e,n)==c",
                     proof="rsa-pow-check")]


def classify_rsa_attack(n, e):
    """Klasifikasi serangan yang masuk akal untuk (n, e).

    Mengembalikan daftar (metode, alasan, layak). Klasifikasi jujur:
    RSA besar dengan e standar tidak diklaim bisa dipecahkan umum;
    hanya serangan parameter-lemah yang dicoba dalam anggaran waktu."""
    bits = n.bit_length()
    plan = [
        ("small exponent / small factor", e <= 5 or bits <= 512, True),
        ("fermat", "p,q mungkin berdekatan; uji cepat selalu", True),
        ("wiener", "hanya berhasil bila d < n^0.25", e > 1000),
        ("pollard rho", "hanya faktor relatif kecil",
         bits <= 512),
    ]
    return [(name, str(reason), bool(ok)) for name, reason, ok in plan]


def solve_rsa_advanced(n, e, c, timeout=5.0):
    """Serangan RSA parameter-lemah dengan anggaran waktu dinding.

    timeout: total detik untuk semua metode (default 5). Setiap metode
    menerima deadline dan berhenti tepat waktu (early stopping).
    Kegagalan dilaporkan jujur sebagai Solution unverified yang
    menyebut metode dicoba/dilewati; RSA kuat tidak diklaim pecah."""
    deadline = time.monotonic() + timeout
    tried, skipped = [], []
    sols = solve_rsa(n, e, c)
    tried.append("small exponent/factor")
    if any(s.verified for s in sols):
        return sols
    plan = {name: ok for name, _, ok in classify_rsa_attack(n, e)}

    if not _expired(deadline):
        tried.append("fermat")
        fac = fermat_factor(n, max_iter=200_000,
                            deadline=min(deadline,
                                         time.monotonic() + timeout * 0.4))
        if fac and fac[0] > 1:
            sols += _decrypt_with_factors(n, e, c, fac[0], fac[1],
                                          "rsa fermat factorization")
            if any(s.verified for s in sols):
                return sols
    if plan.get("wiener") and not _expired(deadline):
        tried.append("wiener")
        d = wiener_attack(n, e, deadline=deadline)
        if d:
            m = pow(c, d, n)
            sols.append(Solution("rsa wiener", _int_to_text(m),
                                 "d kecil via pecahan berlanjut e/n", 10,
                                 pow(m, e, n) == c, "pow(m,e,n)==c",
                                 proof="rsa-pow-check"))
            if sols[-1].verified:
                return sols
    elif not plan.get("wiener"):
        skipped.append("wiener (e kecil, d tidak mungkin cukup kecil)")
    if plan.get("pollard rho") and not _expired(deadline):
        tried.append("pollard rho")
        p = pollard_rho(n, max_iter=500_000, deadline=deadline)
        if p and n % p == 0:
            sols += _decrypt_with_factors(n, e, c, p, n // p,
                                          "rsa pollard rho")
            if any(s.verified for s in sols):
                return sols
    elif not plan.get("pollard rho"):
        skipped.append(f"pollard rho (n {n.bit_length()}-bit terlalu "
                       "besar untuk faktor seimbang)")
    sols.append(Solution(
        "rsa attacks exhausted",
        "gagal: tidak ada serangan parameter-lemah yang berhasil",
        f"dicoba: {', '.join(tried)}; dilewati: "
        f"{'; '.join(skipped) or '-'}; anggaran {timeout}s. "
        "RSA dengan parameter benar tidak dapat dipecahkan solver ini.",
        0, False, ""))
    return sols
