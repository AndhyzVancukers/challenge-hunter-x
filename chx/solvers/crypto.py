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
