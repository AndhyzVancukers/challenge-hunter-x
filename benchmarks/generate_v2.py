"""Generator benchmark V2 — 25 soal baru, independen dari solver.

Seed tetap berbeda dari V1. Soal dibuat dengan implementasi generator
sendiri (cipher, prima Miller-Rabin dari generate.py); solver hanya
menerima field ``input``. Kategori baru: 5 Hastad angka besar, 5 cipher
berlapis, 5 Vigenere, 5 repeating XOR, 5 deret.
"""
import base64
import os
import random
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
from generate import _caesar, _morse_encode, _rand_prime, _vigenere  # noqa

SEED_V2 = 20261230

_PARA = (
    "the hunter walks along the river before dawn and watches the water "
    "for a secret signal while the town still sleeps under a cold sky "
    "and every stone on the bridge seems to hold a hidden message "
    "for those who know how to read the signs left by the old keeper "
    "of the gate who guarded the road through many long winters"
)


def build_cases_v2():
    rng = random.Random(SEED_V2)
    cases = []

    def add(cid, category, kind, inp, expected, check="answer_equals",
            note=""):
        cases.append({"id": cid, "category": category, "kind": kind,
                      "input": inp, "expected": expected, "check": check,
                      "note": note})

    # ------------------------------------------------- 5 Hastad besar
    for i, (e, bits, flag) in enumerate([
            (3, 512, "flag{hastad_v2_big_one_0123456789}"),
            (3, 768, "flag{hastad_v2_bigger_moduli_abcdef}"),
            (5, 512, "flag{hastad_v2_e_five_broadcast}"),
            (3, 1024, "flag{hastad_v2_thousand_bit_moduli}"),
            (7, 384, "flag{hastad_v2_e_seven}"),
    ]):
        m = int.from_bytes(flag.encode(), "big")
        pairs = []
        for _ in range(e):
            n = _rand_prime(rng, bits) * _rand_prime(rng, bits)
            assert m < n
            pairs.append([n, pow(m, e, n)])
        add(f"v2-hastad-{i + 1}", "hastad-v2", "hastad",
            {"pairs": pairs, "e": e}, flag,
            note=f"e={e}, modulus ~{2 * bits}-bit, m^e "
                 f"{len(str(m ** e))} digit")

    # ---------------------------------------------- 5 cipher berlapis
    flag = "flag{v2_b64_caesar}"
    add("v2-layered-1", "layered-v2", "text",
        base64.b64encode(_caesar(flag, 9).encode()).decode(), flag,
        note="base64(caesar)")
    flag = "flag{v2_hex_b64}"
    add("v2-layered-2", "layered-v2", "text",
        base64.b64encode(flag.encode()).hex(), flag,
        note="hex(base64)")
    flag = "flag{v2_url_b64_rot13}"
    add("v2-layered-3", "layered-v2", "text",
        urllib.parse.quote(
            base64.b64encode(_caesar(flag, 13).encode()).decode(),
            safe=""), flag, note="url(base64(rot13))")
    flag = "flag{v2_binary_caesar}"
    add("v2-layered-4", "layered-v2", "text",
        " ".join(format(b, "08b") for b in _caesar(flag, 4).encode()),
        flag, note="binary(caesar)")
    flag = "flag{v2_b64_b64_atbash}"
    atbash = "".join(chr(219 - ord(c)) if c.islower() else c for c in flag)
    add("v2-layered-5", "layered-v2", "text",
        base64.b64encode(base64.b64encode(atbash.encode())).decode(),
        flag, note="base64(base64(atbash))")

    # ---------------------------------------------------- 5 Vigenere
    for i, key in enumerate(["key", "lemon", "orange", "secret", "hunterx"]):
        plain = _PARA + f" flag{{v2_vigenere_{i + 1}}}"
        add(f"v2-vigenere-{i + 1}", "vigenere-v2", "text",
            _vigenere(plain, key), plain,
            note=f"kunci panjang {len(key)}, tanpa kunci diberikan")

    # ----------------------------------------------- 5 repeating XOR
    for i, key in enumerate([b"KEY", b"xor!", b"s3cret", b"hunter7",
                             b"longkey!"]):
        plain = (_PARA + f" flag{{v2_xor_{i + 1}}}").encode()
        rep = bytes(b ^ key[j % len(key)] for j, b in enumerate(plain))
        add(f"v2-xor-{i + 1}", "xor-v2", "text", rep.hex(),
            plain.decode(), note=f"kunci {len(key)} byte, hex")

    # -------------------------------------------------------- 5 deret
    add("v2-sequence-1", "sequence-v2", "sequence",
        [17, 19, 23, 29, 31, 37], "41", note="prima berurutan offset")
    add("v2-sequence-2", "sequence-v2", "sequence",
        [2, 2, 4, 2, 4, 2, 4], "6", note="prime gaps")
    add("v2-sequence-3", "sequence-v2", "sequence",
        [1, 8, 27, 64, 125, 216], "343", note="kubik / polinomial derajat 3")
    add("v2-sequence-4", "sequence-v2", "sequence",
        [3, 100, 6, 90, 9, 80, 12, 70], "15", note="alternating arithmetic")
    add("v2-sequence-5", "sequence-v2", "sequence",
        [1, 3, 7, 17, 41, 99], "239",
        note="rekurensi a(n)=2a(n-1)+a(n-2)")

    assert len(cases) == 25, len(cases)
    return cases


if __name__ == "__main__":
    for case in build_cases_v2():
        print(case["id"], case["category"], case["kind"])
