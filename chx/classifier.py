import re


def classify(text):
    t = text.strip()
    if re.fullmatch(r"[.\-/ ]+", t) and ("." in t or "-" in t):
        return "morse"
    if re.search(r"\bRSA\b|\bn\s*=.*\be\s*=.*\bc\s*=", t, re.I | re.S):
        return "rsa"
    if re.fullmatch(r"[0-9a-fA-F\s]+", t) and len(re.sub(r"\s", "", t)) % 2 == 0 \
            and len(t) >= 8:
        return "hex"
    if re.fullmatch(r"[A-Za-z0-9+/=]+", t) and len(t) >= 8 and len(t) % 4 == 0:
        return "base"
    if re.search(r"x\^2|x²", t):
        return "quadratic"
    if re.search(r"\d\s*x\s*[+-]", t):
        return "linear"
    return "cipher"
