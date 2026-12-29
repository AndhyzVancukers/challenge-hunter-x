import base64
import binascii
import re
from collections import Counter

from ..models import Solution

# Rough English letter frequencies for scoring candidate plaintexts.
_FREQ = {
    "e": 12.7, "t": 9.1, "a": 8.2, "o": 7.5, "i": 7.0, "n": 6.7, "s": 6.3,
    "h": 6.1, "r": 6.0, "d": 4.3, "l": 4.0, "c": 2.8, "u": 2.8, "m": 2.4,
    "w": 2.4, "f": 2.2, "g": 2.0, "y": 2.0, "p": 1.9, "b": 1.5, "v": 1.0,
    "k": 0.8, "j": 0.15, "x": 0.15, "q": 0.1, "z": 0.07, " ": 13.0,
}
_COMMON = [" the ", " and ", "flag", "ctf", "hello", "selamat", "yang", "dan"]


def score_text(text):
    if not text:
        return -100.0
    printable = sum(c.isprintable() for c in text) / len(text)
    if printable < 0.95:
        return -50.0 + printable
    score = sum(_FREQ.get(c.lower(), -2.0) for c in text) / len(text)
    low = text.lower()
    score += 3.0 * sum(w in low for w in _COMMON)
    if re.search(r"[A-Za-z0-9_]+\{[^}]+\}", text):
        score += 20.0
    return score


def _caesar(text, shift):
    out = []
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base - shift) % 26 + base))
        else:
            out.append(c)
    return "".join(out)


def solve_caesar(text):
    sols = []
    for shift in range(26):
        plain = _caesar(text, shift)
        sols.append(Solution(f"caesar shift {shift}", plain,
                             f"Geser balik {shift} huruf", score_text(plain)))
    return sorted(sols, key=lambda s: s.score, reverse=True)[:3]


def solve_base(text):
    sols = []
    token = re.sub(r"\s+", "", text.strip())
    for name, fn in [("base64", base64.b64decode), ("base32", base64.b32decode),
                     ("base16", base64.b16decode)]:
        try:
            padded = token + "=" * (-len(token) % 8)
            raw = fn(padded)
            plain = raw.decode("utf-8")
            sols.append(Solution(name, plain, f"Dekode {name}", score_text(plain) + 5))
        except (binascii.Error, ValueError, UnicodeDecodeError):
            continue
    return sols


_MORSE = {
    ".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E", "..-.": "F",
    "--.": "G", "....": "H", "..": "I", ".---": "J", "-.-": "K", ".-..": "L",
    "--": "M", "-.": "N", "---": "O", ".--.": "P", "--.-": "Q", ".-.": "R",
    "...": "S", "-": "T", "..-": "U", "...-": "V", ".--": "W", "-..-": "X",
    "-.--": "Y", "--..": "Z", "-----": "0", ".----": "1", "..---": "2",
    "...--": "3", "....-": "4", ".....": "5", "-....": "6", "--...": "7",
    "---..": "8", "----.": "9",
}


def solve_morse(text):
    if not re.fullmatch(r"[.\-/ ]+", text.strip()):
        return []
    words = text.strip().split("/")
    decoded = []
    for word in words:
        letters = [_MORSE.get(code, "?") for code in word.split()]
        decoded.append("".join(letters))
    plain = " ".join(decoded)
    if "?" in plain:
        return []
    return [Solution("morse", plain, "Dekode Morse", score_text(plain) + 5)]


def solve_xor_single(data):
    if isinstance(data, str):
        try:
            data = bytes.fromhex(re.sub(r"\s+", "", data))
        except ValueError:
            return []
    sols = []
    for key in range(256):
        plain = bytes(b ^ key for b in data)
        try:
            text = plain.decode("utf-8")
        except UnicodeDecodeError:
            continue
        sols.append(Solution(f"xor single-byte key {key:#04x}", text,
                             "XOR satu byte, semua kunci dicoba", score_text(text)))
    return sorted(sols, key=lambda s: s.score, reverse=True)[:3]


def solve_vigenere(text, key):
    out, ki = [], 0
    key = [ord(c.lower()) - 97 for c in key if c.isalpha()]
    if not key:
        return []
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base - key[ki % len(key)]) % 26 + base))
            ki += 1
        else:
            out.append(c)
    plain = "".join(out)
    return [Solution("vigenere", plain, "Vigenère dengan kunci yang diberikan",
                     score_text(plain))]


def solve_substitution_hint(text):
    letters = [c.lower() for c in text if c.isalpha()]
    if len(letters) < 40:
        return []
    common = Counter(letters).most_common(5)
    hint = ", ".join(f"{c}={n}" for c, n in common)
    return [Solution("substitution frequency hint", hint,
                     "Huruf tersering; petakan ke e/t/a/o/i lalu uji", 0.0)]
