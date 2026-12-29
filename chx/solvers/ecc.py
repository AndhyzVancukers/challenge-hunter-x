"""Aritmetika kurva eliptik murni Python: y^2 = x^3 + a*x + b (mod p).

Point add/double/scalar-mul, ECDLP baby-step giant-step untuk orde
kecil (orde sampai ~10^10 masih masuk akal; di atas itu BSGS butuh
memori/waktu sqrt(orde)), deteksi kurva singular dan anomali sederhana.
"""
import math

from ..models import Solution

INF = None  # titik di tak hingga


class Curve:
    def __init__(self, a, b, p):
        self.a, self.b, self.p = a % p, b % p, p

    def is_singular(self):
        return (4 * self.a**3 + 27 * self.b**2) % self.p == 0

    def on_curve(self, point):
        if point is INF:
            return True
        x, y = point
        return (y * y - (x**3 + self.a * x + self.b)) % self.p == 0

    def neg(self, point):
        if point is INF:
            return INF
        x, y = point
        return (x, (-y) % self.p)

    def add(self, P, Q):
        if P is INF:
            return Q
        if Q is INF:
            return P
        x1, y1 = P
        x2, y2 = Q
        if x1 == x2 and (y1 + y2) % self.p == 0:
            return INF
        if P == Q:
            if y1 == 0:
                return INF
            lam = (3 * x1 * x1 + self.a) * pow(2 * y1, -1, self.p) % self.p
        else:
            lam = (y2 - y1) * pow((x2 - x1) % self.p, -1, self.p) % self.p
        x3 = (lam * lam - x1 - x2) % self.p
        y3 = (lam * (x1 - x3) - y1) % self.p
        return (x3, y3)

    def mul(self, k, P):
        if k < 0:
            return self.mul(-k, self.neg(P))
        result, addend = INF, P
        while k:
            if k & 1:
                result = self.add(result, addend)
            addend = self.add(addend, addend)
            k >>= 1
        return result

    def order_of(self, P, limit=1_000_000):
        """Orde titik dengan jalan naif, dibatasi limit langkah."""
        cur = P
        for i in range(1, limit + 1):
            if cur is INF:
                return i
            cur = self.add(cur, P)
        return None

    def count_points_bruteforce(self, limit_p=100_000):
        """#E(Fp) untuk p kecil; None bila p terlalu besar."""
        if self.p > limit_p:
            return None
        count = 1  # titik di tak hingga
        squares = {}
        for y in range(self.p):
            squares.setdefault(y * y % self.p, 0)
            squares[y * y % self.p] += 1
        for x in range(self.p):
            rhs = (x**3 + self.a * x + self.b) % self.p
            count += squares.get(rhs, 0)
        return count

    def is_anomalous(self):
        """Kurva anomali: #E(Fp) == p (rentan serangan Smart). p kecil saja."""
        n = self.count_points_bruteforce()
        return None if n is None else n == self.p


def ecdlp_bsgs(curve, G, Q, order_bound):
    """Cari k dengan k*G = Q, k < order_bound. BSGS O(sqrt(bound))."""
    m = math.isqrt(order_bound) + 1
    table = {}
    cur = INF
    for j in range(m):
        if cur not in table:
            table[cur] = j
        cur = curve.add(cur, G)
    factor = curve.mul(m, G)
    neg_factor = curve.neg(factor)
    cur = Q
    for i in range(m + 1):
        if cur in table:
            k = i * m + table[cur]
            if curve.mul(k, G) == Q:
                return k
        cur = curve.add(cur, neg_factor)
    return None


def solve_ecdlp(a, b, p, G, Q, order_bound=10**10):
    curve = Curve(a, b, p)
    if curve.is_singular():
        return [Solution("ecc singular", "kurva singular",
                         "4a^3+27b^2 = 0 mod p; ECDLP merosot ke grup aditif",
                         5, True, "diskriminan 0", proof="discriminant-check")]
    if not (curve.on_curve(G) and curve.on_curve(Q)):
        return [Solution("ecc", "titik tidak di kurva",
                         "G atau Q tidak memenuhi persamaan kurva", 0)]
    k = ecdlp_bsgs(curve, G, Q, order_bound)
    if k is None:
        return [Solution("ecc bsgs", "tidak ditemukan",
                         f"k di luar batas {order_bound} atau tidak ada", 0)]
    return [Solution("ecc bsgs", str(k), "baby-step giant-step ECDLP",
                     10, curve.mul(k, G) == Q, "k*G == Q",
                     proof="ecc-point-check")]
