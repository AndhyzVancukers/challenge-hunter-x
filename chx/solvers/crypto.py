import math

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


def solve_rsa(n, e, c):
    sols = []
    # Small exponent: c may be m**e without modular wrap.
    if e <= 5:
        root = round(c ** (1.0 / e)) if c < 10**300 else None
        if root and root**e == c:
            sols.append(Solution("rsa small exponent", _int_to_text(root),
                                 "c = m^e tanpa wrap modulo", 10, True,
                                 "root**e == c"))
    fac = factor_small(n)
    if fac:
        p, q = fac
        phi = (p - 1) * (q - 1)
        try:
            d = pow(e, -1, phi)
            m = pow(c, d, n)
            sols.append(Solution("rsa factor small n", _int_to_text(m),
                                 f"n terfaktor p={p}, q={q}; d dari phi",
                                 10, pow(m, e, n) == c, "pow(m,e,n)==c"))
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
                     10, pow(m, e1, n) == c1, "pow(m,e1,n)==c1")]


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


# --- RSA lanjutan: semua serangan dibatasi iterasi agar tidak menggantung ---

def fermat_factor(n, max_iter=1_000_000):
    """Faktor n bila p dan q berdekatan. None bila lewat batas iterasi."""
    a = math.isqrt(n)
    if a * a == n:
        return a, a
    a += 1
    for _ in range(max_iter):
        b2 = a * a - n
        b = math.isqrt(b2)
        if b * b == b2:
            return a - b, a + b
        a += 1
    return None


def pollard_rho(n, max_iter=2_000_000):
    """Pollard rho (Floyd) dengan batas iterasi. Faktor nontrivial/None."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    for c in (1, 2, 3, 5, 7):
        x = y = 2
        d = 1
        steps = 0
        while d == 1 and steps < max_iter:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
            steps += 1
        if 1 < d < n:
            return d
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


def wiener_attack(n, e):
    """d kecil: konvergen pecahan berlanjut e/n. Mengembalikan d/None."""
    for k, d in _convergents(e, n):
        if k == 0 or d == 0:
            continue
        if (e * d - 1) % k:
            continue
        phi = (e * d - 1) // k
        # p+q = n - phi + 1; diskriminan harus kuadrat sempurna.
        s = n - phi + 1
        disc = s * s - 4 * n
        if disc < 0:
            continue
        root = math.isqrt(disc)
        if root * root == disc and (s + root) % 2 == 0:
            return d
    return None


def _crt(remainders, moduli):
    x, M = 0, 1
    for r, m in zip(remainders, moduli):
        inv = pow(M, -1, m)
        x = x + M * ((r - x) * inv % m)
        M *= m
        x %= M
    return x, M


def _int_nth_root(x, n):
    if x < 0:
        return None
    root = round(x ** (1.0 / n)) if x < 10**300 else None
    if root is None:
        lo, hi = 0, 1 << (x.bit_length() // n + 2)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if mid**n <= x:
                lo = mid
            else:
                hi = mid - 1
        root = lo
    for cand in (root - 2, root - 1, root, root + 1, root + 2):
        if cand >= 0 and cand**n == x:
            return cand
    return None


def hastad_broadcast(pairs, e):
    """e sama, pesan sama, banyak modulus: CRT lalu akar ke-e."""
    if len(pairs) < e:
        return []
    c, _ = _crt([c for _, c in pairs], [n for n, _ in pairs])
    m = _int_nth_root(c, e)
    if m is None:
        return []
    ok = all(pow(m, e, n) == ci for n, ci in pairs)
    return [Solution("rsa hastad broadcast", _int_to_text(m),
                     f"CRT {len(pairs)} modulus, akar ke-{e}", 10, ok,
                     "pow(m,e,ni)==ci semua")]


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
                     pow(m, e, n) == c, "pow(m,e,n)==c")]


def solve_rsa_advanced(n, e, c):
    """Coba serangan RSA lanjutan berurutan, semua terbatas iterasi."""
    sols = solve_rsa(n, e, c)
    if any(s.verified for s in sols):
        return sols
    fac = fermat_factor(n, max_iter=200_000)
    if fac and fac[0] > 1:
        sols += _decrypt_with_factors(n, e, c, fac[0], fac[1],
                                      "rsa fermat factorization")
        if any(s.verified for s in sols):
            return sols
    d = wiener_attack(n, e)
    if d:
        m = pow(c, d, n)
        sols.append(Solution("rsa wiener", _int_to_text(m),
                             "d kecil via pecahan berlanjut e/n", 10,
                             pow(m, e, n) == c, "pow(m,e,n)==c"))
        if sols[-1].verified:
            return sols
    p = pollard_rho(n, max_iter=500_000)
    if p and n % p == 0:
        sols += _decrypt_with_factors(n, e, c, p, n // p, "rsa pollard rho")
    return sols
