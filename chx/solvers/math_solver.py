import math

from ..models import Solution


def solve_linear(a, b):
    """a*x + b = 0"""
    if a == 0:
        return []
    x = -b / a
    return [Solution("linear equation", str(x), f"x = {-b}/{a}",
                     10, abs(a * x + b) < 1e-9, "substitusi balik",
                     proof="math-substitution")]


def solve_quadratic(a, b, c):
    disc = b * b - 4 * a * c
    if disc < 0:
        return [Solution("quadratic", "tidak ada akar real",
                         f"diskriminan {disc} < 0", 5, True, "disc<0", proof="discriminant-check")]
    roots = [(-b + math.sqrt(disc)) / (2 * a), (-b - math.sqrt(disc)) / (2 * a)]
    ok = all(abs(a * r * r + b * r + c) < 1e-6 for r in roots)
    return [Solution("quadratic", ", ".join(str(r) for r in roots),
                     "rumus kuadrat", 10, ok, "substitusi balik",
                     proof="math-substitution")]


def optional_backends():
    status = {}
    for name in ("sympy", "z3"):
        try:
            __import__(name)
            status[name] = True
        except ImportError:
            status[name] = False
    return status
