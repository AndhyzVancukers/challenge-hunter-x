"""Generator benchmark CHALLENGE HUNTER X — independen dari solver.

Soal dibuat dari seed tetap dengan implementasi sendiri (cipher, prima
Miller-Rabin, aritmetika EC, builder ELF) dan openssl untuk AES, supaya
jawaban diketahui generator tanpa memakai kode solver. Runner hanya
memberikan field ``input`` ke solver; ``expected`` dipakai untuk skor
setelah solver selesai.
"""
import base64
import math
import os
import random
import struct
import subprocess

SEED = 20261229
GEN_DIR = os.path.join(os.path.dirname(__file__), "generated")


# ------------------------------------------------------------------ prima
_SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]


def _is_prime(n):
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in _SMALL_PRIMES:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _next_prime(n):
    n |= 1
    while not _is_prime(n):
        n += 2
    return n


def _rand_prime(rng, bits):
    while True:
        cand = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if _is_prime(cand):
            return cand


# ----------------------------------------------------------------- cipher
def _caesar(text, shift):
    out = []
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base + shift) % 26 + base))
        else:
            out.append(c)
    return "".join(out)


def _vigenere(text, key):
    out, ki = [], 0
    shifts = [ord(c) - 97 for c in key]
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base + shifts[ki % len(shifts)]) % 26 + base))
            ki += 1
        else:
            out.append(c)
    return "".join(out)


_MORSE = {v: k for k, v in {
    ".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E", "..-.": "F",
    "--.": "G", "....": "H", "..": "I", ".---": "J", "-.-": "K", ".-..": "L",
    "--": "M", "-.": "N", "---": "O", ".--.": "P", "--.-": "Q", ".-.": "R",
    "...": "S", "-": "T", "..-": "U", "...-": "V", ".--": "W", "-..-": "X",
    "-.--": "Y", "--..": "Z",
}.items()}


def _morse_encode(text):
    return " / ".join(" ".join(_MORSE[c] for c in word)
                       for word in text.upper().split())


# --------------------------------------------------------------------- EC
def _ec_add(P, Q, a, p):
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if P == Q:
        lam = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (lam * lam - x1 - x2) % p
    return x3, (lam * (x1 - x3) - y1) % p


def ec_mul(k, P, a, p):
    result = None
    while k:
        if k & 1:
            result = _ec_add(result, P, a, p)
        P = _ec_add(P, P, a, p)
        k >>= 1
    return result


# -------------------------------------------------------------------- ELF
def _make_elf(path, flag):
    ehdr = bytearray(64)
    ehdr[0:4] = b"\x7fELF"
    ehdr[4] = 2          # ELF64
    ehdr[5] = 1          # little endian
    ehdr[6] = 1          # version
    # e_type=EXEC(2), machine=x86-64(62), version, entry, phoff, shoff,
    # flags, ehsize, phentsize, phnum, shentsize, shnum, shstrndx
    struct.pack_into("<HHIQQQIHHHHHH", ehdr, 16,
                     2, 62, 1, 0x401000, 64, 0, 0, 64, 56, 1, 64, 0, 0)
    # PT_GNU_STACK, flags RW (6) -> NX aktif
    phdr = struct.pack("<IIQQQQQQ", 0x6474E551, 6, 0, 0, 0, 0, 0, 0x10)
    body = b"\x90" * 32 + b"password check failed\x00" + flag.encode() + b"\x00"
    with open(path, "wb") as fh:
        fh.write(bytes(ehdr) + phdr + body)


def _make_screenshot(path, flag):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (1500, 300), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
    draw.text((40, 100), flag, fill="black", font=font)
    img.save(path)


def _aes_ecb_encrypt_openssl(key, plain):
    proc = subprocess.run(
        ["openssl", "enc", "-aes-128-ecb", "-K", key.hex()],
        input=plain, capture_output=True, check=True)
    return proc.stdout


def build_cases(gen_dir=GEN_DIR):
    rng = random.Random(SEED)
    os.makedirs(gen_dir, exist_ok=True)
    cases = []

    def add(cid, category, kind, inp, expected, check="answer_equals", note=""):
        cases.append({"id": cid, "category": category, "kind": kind,
                      "input": inp, "expected": expected, "check": check,
                      "note": note})

    # ------------------------------------------------------------ cipher
    flag = "flag{caesar_benchmark_ok}"
    add("cipher-caesar", "cipher", "text", _caesar(flag, 7), flag)

    flag = "flag{layered_base64_caesar}"
    layered = base64.b64encode(_caesar(flag, 5).encode()).decode()
    add("cipher-layered-b64-caesar", "cipher", "text", layered, flag,
        note="dua lapis: base64 di luar, caesar di dalam")

    flag = "flag{hex_xor_single}"
    xored = bytes(b ^ 0x5A for b in flag.encode()).hex()
    add("cipher-hex-xor", "cipher", "text", xored, flag)

    add("cipher-morse", "cipher", "text",
        _morse_encode("FLAG MORSE BENCHMARK OK"), "FLAG MORSE BENCHMARK OK")

    plain = ("the quick brown fox jumps over the lazy dog while the "
             "hunter watches the river and waits for the secret signal "
             "to appear at dawn near the old stone bridge")
    add("cipher-vigenere-nokey", "cipher", "text",
        _vigenere(plain, "orange"), plain,
        note="vigenere tanpa kunci diberikan")

    flag = "flag{repeating_xor_key}"
    key = b"KEY"
    rep = bytes(b ^ key[i % len(key)] for i, b in enumerate(flag.encode()))
    add("cipher-xor-repeating", "cipher", "text", rep.hex(), flag,
        note="xor kunci berulang 3 byte")

    # --------------------------------------------------------------- RSA
    def rsa_case(cid, p, q, e, flag, note=""):
        n = p * q
        m = int.from_bytes(flag.encode(), "big")
        assert m < n
        add(cid, "rsa", "text", f"n={n} e={e} c={pow(m, e, n)}", flag,
            note=note)

    rsa_case("rsa-small-factor", 50021, _rand_prime(rng, 256), 65537,
             "flag{rsa_small_factor}", "satu faktor < 1e6")
    p = _rand_prime(rng, 256)
    q = _next_prime(p + (1 << 130))
    rsa_case("rsa-fermat", p, q, 65537, "flag{rsa_fermat_close}",
             "p dan q berdekatan")
    p, q = _rand_prime(rng, 512), _rand_prime(rng, 512)
    phi = (p - 1) * (q - 1)
    d = rng.getrandbits(100) | 1
    while math.gcd(d, phi) != 1:
        d += 2
    rsa_case("rsa-wiener", p, q, pow(d, -1, phi), "flag{rsa_wiener_small_d}",
             "d 100-bit pada n 1024-bit")
    flag = "flag{rsa_hastad_broadcast}"
    m = int.from_bytes(flag.encode(), "big")
    pairs = []
    for _ in range(3):
        n = _rand_prime(rng, 256) * _rand_prime(rng, 256)
        pairs.append([n, pow(m, 3, n)])
    add("rsa-hastad", "rsa", "hastad", {"pairs": pairs, "e": 3}, flag,
        note="e=3, pesan sama, 3 modulus")
    rsa_case("rsa-strong-1024", _rand_prime(rng, 512),
             _rand_prime(rng, 512), 65537, "flag{rsa_strong_must_fail}",
             "RSA 1024-bit benar; solver harus gagal jujur")

    # ----------------------------------------------------------- AES/ECC
    flag = "flag{aes_ecb_benchmark}"
    key = bytes(rng.getrandbits(8) for _ in range(16))
    ct = _aes_ecb_encrypt_openssl(key, flag.encode())
    add("aes-ecb-key-given", "aes-ecc", "aes_ecb",
        {"key_hex": key.hex(), "ct_hex": ct.hex()}, flag,
        note="enkripsi dibuat openssl, bukan solver")

    a, b, p = 2, 3, 10000019
    G = None
    for x in range(1000):
        rhs = (x ** 3 + a * x + b) % p
        y = pow(rhs, (p + 1) // 4, p)  # p % 4 == 3
        if y * y % p == rhs:
            G = (x, y)
            break
    secret = 987654
    Q = ec_mul(secret, G, a, p)
    add("ecc-ecdlp-small", "aes-ecc", "ecc",
        {"a": a, "b": b, "p": p, "G": list(G), "Q": list(Q)}, secret,
        check="ecc_k", note="kurva p~1e7, k di bawah orde")

    # ---------------------------------------------------- math/programming
    add("sequence-primes", "math", "sequence", [2, 3, 5, 7, 11, 13], "17",
        note="deret bilangan prima")
    add("quadratic-equation", "math", "text", "2x^2 -8x +6 = 0", [1.0, 3.0],
        check="roots")

    # ------------------------------------------- forensics/screenshot/rev
    flag = "flag{forensics_appended}"
    fpath = os.path.join(gen_dir, "forensics.bin")
    with open(fpath, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + bytes(rng.getrandbits(8)
                                              for _ in range(200)))
        fh.write(b"\x00" + flag.encode() + b"\x00")
        fh.write(b"PK\x03\x04" + bytes(50))
    add("forensics-appended-flag", "forensics", "forensics_file", fpath, flag,
        check="answer_contains")

    flag = "flag{screenshot_benchmark}"
    spath = os.path.join(gen_dir, "screenshot.png")
    try:
        _make_screenshot(spath, flag)
    except Exception:
        spath = None
    add("screenshot-flag", "screenshot", "screenshot_file", spath, flag,
        check="answer_contains")

    flag = "flag{reverse_elf_static}"
    epath = os.path.join(gen_dir, "challenge.elf")
    _make_elf(epath, flag)
    add("reverse-elf", "reverse", "reverse_file", epath, flag,
        check="reverse_flag_nx", note="ELF64 sintetis, NX aktif")

    # ---------------------------------------------------------- debugging
    add("debug-fixable", "debugging", "debug",
        "ready = true\nprint(ready)", "True", check="debug_fix",
        note="true huruf kecil, perbaikan sederhana")
    add("debug-index-error", "debugging", "debug",
        "items = [1, 2, 3]\nprint(items[5])", "IndexError",
        check="debug_diagnosis", note="diagnosis saja, tanpa auto-fix")

    assert len(cases) == 20, len(cases)
    return cases


if __name__ == "__main__":
    for case in build_cases():
        print(case["id"], case["category"], case["kind"])
