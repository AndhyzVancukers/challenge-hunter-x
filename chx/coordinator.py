import re

from .classifier import classify
from .models import Challenge, Result
from .solvers import cipher, crypto, math_solver


def _parse_rsa(text):
    nums = {k: int(v) for k, v in re.findall(r"([nec])\s*=\s*(\d+)", text)}
    if {"n", "e", "c"} <= nums.keys():
        return crypto.solve_rsa_advanced(nums["n"], nums["e"], nums["c"])
    return []


def solve(text, store=None):
    challenge = Challenge(text=text, category=classify(text))
    sols = []
    cat = challenge.category
    if cat == "morse":
        sols += cipher.solve_morse(text)
    elif cat == "rsa":
        sols += _parse_rsa(text)
    elif cat == "hex":
        sols += cipher.solve_xor_single(text)
        sols += cipher.solve_base(text)
    elif cat == "base":
        sols += cipher.solve_base(text)
        sols += cipher.solve_caesar(text)
    elif cat == "quadratic":
        m = re.search(r"([-\d.]+)x\^2\s*([+-][\d.]+)x\s*([+-][\d.]+)", text)
        if m:
            sols += math_solver.solve_quadratic(*[float(g) for g in m.groups()])
    elif cat == "linear":
        m = re.search(r"([-\d.]+)x\s*([+-][\d.]+)", text)
        if m:
            sols += math_solver.solve_linear(float(m.group(1)), float(m.group(2)))
    else:
        sols += cipher.solve_caesar(text)
        sols += cipher.solve_base(text)
        sols += cipher.solve_substitution_hint(text)

    # Verification: flag pattern or solver-side proof marks verified.
    for s in sols:
        if re.search(r"[A-Za-z0-9_]+\{[^}]+\}", s.answer):
            s.verified = True
            s.evidence = s.evidence or "flag pattern"

    result = Result(challenge, sorted(sols, key=lambda s: s.score, reverse=True))
    if store and result.best:
        store.save(challenge, result.best)
    return result
