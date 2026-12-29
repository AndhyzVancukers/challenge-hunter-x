import re

from .classifier import classify
from .models import Challenge, Result
from .solvers import cipher, crypto, math_solver
from .verification import audit_result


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
        sols += cipher.solve_recursive(text)
    elif cat == "rsa":
        sols += _parse_rsa(text)
    elif cat == "hex":
        sols += cipher.solve_recursive(text)
        sols += cipher.solve_xor_repeating(text)
        sols += cipher.solve_xor_single(text)
    elif cat == "base":
        sols += cipher.solve_recursive(text)
        for sol in list(sols[:2]):
            if sum(c.isalpha() for c in sol.answer) >= 100:
                sols += cipher.solve_vigenere_crack(sol.answer)
    elif cat == "quadratic":
        m = re.search(r"([-\d.]*\d)?x\^2\s*([+-][\d.]+)x\s*([+-][\d.]+)", text)
        if m:
            a = float(m.group(1)) if m.group(1) not in (None, "", "-") else (
                -1.0 if m.group(1) == "-" else 1.0)
            sols += math_solver.solve_quadratic(
                a, float(m.group(2)), float(m.group(3)))
    elif cat == "linear":
        m = re.search(r"([-\d.]+)x\s*([+-][\d.]+)", text)
        if m:
            sols += math_solver.solve_linear(float(m.group(1)),
                                             float(m.group(2)))
    else:
        sols += cipher.solve_recursive(text)
        if sum(c.isalpha() for c in text) >= 30:
            sols += cipher.solve_vigenere_crack(text)
        sols += cipher.solve_substitution_hint(text)

    # Verification Engine V4: pola flag BUKAN bukti. Verified hanya
    # ditopang proof independen; klaim tanpa proof diturunkan.
    result = audit_result(Result(challenge, sols))
    if store and result.best:
        store.save(challenge, result.best)
    return result
