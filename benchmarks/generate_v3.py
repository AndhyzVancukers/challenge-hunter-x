"""Generator benchmark V3 — seed BARU, soal baru, independen.

Tidak memakai ulang soal/paragraf V1/V2. Solver hanya menerima field
``input``; ``expected`` hanya dipakai verifikasi independen runner.
"""
import base64
import random
import urllib.parse

SEED_V3 = 20270115

_EN = ("A small workshop near the harbour repairs wooden boats for "
       "fishermen who leave before sunrise and return with baskets "
       "of silver fish while gulls circle above the quiet water and "
       "the lighthouse keeper records every vessel in a leather book "
       "that smells of salt tar and old paper from distant ports")
_ID = ("Pagi ini pasar di tepi sungai sudah ramai sejak matahari "
       "terbit para pedagang menata sayur dan buah di atas tikar "
       "sementara anak anak berlari membawa keranjang rotan dan "
       "suara lonceng sepeda terdengar dari jalan kecil menuju "
       "jembatan kayu yang menghubungkan dua kampung di seberang")


def _prime(rng, bits):
    while True:
        n = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if all(pow(a, n - 1, n) == 1 for a in (2, 3, 5, 7, 11, 13)):
            return n


def _shift(text, k):
    out = []
    for c in text:
        if c.isalpha():
            b = 65 if c.isupper() else 97
            out.append(chr((ord(c) - b + k) % 26 + b))
        else:
            out.append(c)
    return "".join(out)


def _atbash(text):
    return "".join(chr((155 if c.isupper() else 219) - ord(c))
                   if c.isalpha() else c for c in text)


def _vig(text, key):
    out, i = [], 0
    for c in text:
        if c.isalpha():
            b = 65 if c.isupper() else 97
            out.append(chr((ord(c) - b + ord(key[i % len(key)].lower())
                            - 97) % 26 + b))
            i += 1
        else:
            out.append(c)
    return "".join(out)


def _xor(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def build_cases_v3():
    rng = random.Random(SEED_V3)
    cases = []

    def add(cid, cat, kind, inp, expected, check="contains", note=""):
        cases.append({"id": cid, "category": cat, "kind": kind,
                      "input": inp, "expected": expected,
                      "check": check, "note": note})

    # ---- RSA variasi (6): lemah berbagai ukuran + kuat harus gagal
    def rsa_case(cid, p, q, e, flag, note):
        n = p * q
        m = int.from_bytes(flag.encode(), "big")
        add(cid, "rsa-v3", "text", f"n={n} e={e} c={pow(m, e, n)}",
            flag, note=note)
    rsa_case("v3-rsa-close-512", _prime(rng, 256),
             _prime(rng, 256) , 65537, "flag{v3_rsa_random_primes}",
             "prima acak 256-bit (mungkin tidak dekat)")
    p = _prime(rng, 384)
    q = p + 2000
    while not all(pow(a, q - 1, q) == 1 for a in (2, 3, 5, 7, 11, 13)):
        q += 2
    rsa_case("v3-rsa-fermat-768", p, q, 65537,
             "flag{v3_fermat_wider_gap}", "Fermat celah lebih lebar")
    # Wiener: d kecil
    while True:
        p, q = _prime(rng, 320), _prime(rng, 320)
        n, phi = p * q, (p - 1) * (q - 1)
        d = rng.getrandbits(80) | 1
        try:
            e = pow(d, -1, phi)
            break
        except ValueError:
            continue
    m = int.from_bytes(b"flag{v3_wiener_640}", "big")
    add("v3-rsa-wiener-640", "rsa-v3", "text",
        f"n={n} e={e} c={pow(m, e, n)}", "flag{v3_wiener_640}",
        note="Wiener d 80-bit, modulus 640-bit")
    # Hastad e=3 modulus 384-bit, flag panjang
    flag = "flag{v3_hastad_longer_message_than_v2_cases_0123456789}"
    m = int.from_bytes(flag.encode(), "big")
    pairs = []
    for _ in range(3):
        n = _prime(rng, 384) * _prime(rng, 384)
        pairs.append([n, pow(m, 3, n)])
    add("v3-hastad-long", "rsa-v3", "hastad", {"pairs": pairs, "e": 3},
        flag, note="Hastad pesan panjang")
    # common modulus lewat teks? solver teks hanya n/e/c: catat apa adanya
    rsa_case("v3-rsa-smallfactor", 1000003, _prime(rng, 512), 65537,
             "flag{v3_tiny_factor}", "satu faktor ~20-bit")
    rsa_case("v3-rsa-strong-2048", _prime(rng, 1024),
             _prime(rng, 1024), 65537, "flag{v3_never}",
             "RSA kuat 2048-bit: harus gagal jujur")

    # ---- Cipher berlapis urutan acak (6)
    transforms = {
        "b64": lambda s: base64.b64encode(s.encode()).decode(),
        "hex": lambda s: s.encode().hex(),
        "caesar5": lambda s: _shift(s, 5),
        "rot13": lambda s: _shift(s, 13),
        "atbash": _atbash,
        "url": lambda s: urllib.parse.quote(s, safe=""),
        "binary": lambda s: " ".join(format(b, "08b")
                                      for b in s.encode()),
        "b32": lambda s: base64.b32encode(s.encode()).decode(),
    }
    orders = [["caesar5", "b64", "hex"], ["atbash", "hex", "b64"],
              ["b64", "rot13", "url"], ["hex", "caesar5", "b32"],
              ["binary", "b64"], ["rot13", "atbash", "b64", "hex"]]
    for i, order in enumerate(orders):
        flag = f"flag{{v3_layered_{i + 1}}}"
        text = flag
        for name in order:
            text = transforms[name](text)
        add(f"v3-layered-{i + 1}", "layered-v3", "text", text, flag,
            note="->".join(order))

    # ---- Vigenere (6): pendek/panjang/ID/kunci panjang
    vig_specs = [
        ("v3-vig-short-en", _EN[:140], "boat"),
        ("v3-vig-long-en", _EN + " " + _EN, "harbour"),
        ("v3-vig-id", _ID + " flag{v3_vigenere_indonesia}", "pasar"),
        ("v3-vig-id-long", _ID + " " + _ID, "sungai"),
        ("v3-vig-longkey", _EN + " flag{v3_vig_long_key}",
         "lighthousekeeper"),  # 16
        ("v3-vig-verylongkey", _EN + " " + _EN,
         "woodenboatworkshop"),  # 18 > batas solver 16
    ]
    for cid, plain, key in vig_specs:
        expected = plain if "flag{" in plain else plain[:60]
        add(cid, "vigenere-v3", "text", _vig(plain, key), expected,
            note=f"kunci {len(key)}, teks {len(plain)} char")

    # ---- Repeating XOR (6): teks, biner, kunci panjang
    xor_specs = [
        ("v3-xor-en", (_EN + " flag{v3_xor_en}").encode(), b"dock"),
        ("v3-xor-id", (_ID + " flag{v3_xor_id}").encode(), b"pasar"),
        ("v3-xor-binary", bytes(range(256)) * 3, b"bin"),
        ("v3-xor-short", b"meet at the old pier at nine tonight ok",
         b"key"),
        ("v3-xor-longkey", (_EN + " flag{v3_xor_long}").encode(),
         b"seventeenbytekey!"),  # 17 > batas 16
        ("v3-xor-flagonly", b"flag{v3_xor_tiny_plaintext}", b"zz"),
    ]
    for cid, plain, key in xor_specs:
        expected = (plain.decode("utf-8", "ignore")
                    if b"flag{" in plain else plain[:40].decode(
                        "utf-8", "ignore"))
        if cid == "v3-xor-binary":
            expected = "binary-0-255"
        add(cid, "xor-v3", "text", _xor(plain, key).hex(), expected,
            note=f"kunci {len(key)} byte, plain {len(plain)} byte")

    # ---- Deret + algoritma (6)
    add("v3-seq-squares-offset", "sequence-v3", "sequence",
        [9, 16, 25, 36, 49, 64], "81", note="kuadrat offset")
    add("v3-seq-prime-gaps-big", "sequence-v3", "sequence",
        [6, 4, 2, 4, 6, 2], "4", note="prime gaps mulai 31")
    add("v3-seq-alt-geom", "sequence-v3", "sequence",
        [2, 100, 4, 100, 8, 100, 16, 100], "32",
        note="alternating geometri/konstan")
    add("v3-seq-recurrence3", "sequence-v3", "sequence",
        [1, 2, 3, 6, 11, 20, 37], "68", note="tribonacci")
    add("v3-seq-factorial-ish", "sequence-v3", "sequence",
        [1, 2, 6, 24, 120, 720], "5040", note="faktorial")
    add("v3-seq-ambiguous", "sequence-v3", "sequence",
        [1, 2, 4, 8, 16], "32", note="geometri vs polinomial ambigu")

    # ---- Gabungan (6)
    flag = "flag{v3_combo_vig_b64}"
    add("v3-combo-1", "combo-v3", "text",
        base64.b64encode(_vig(_EN + " " + flag, "boat").encode()
                         ).decode(), flag, note="b64(vigenere)")
    flag = "flag{v3_combo_xor_hex_caesar}"
    add("v3-combo-2", "combo-v3", "text",
        _shift(_xor((_EN + " " + flag).encode(), b"pier").hex(), 3),
        flag, note="caesar(hex(xor))")
    add("v3-combo-3", "combo-v3", "text",
        "3x^2 -12x +9 = 0", [1.0, 3.0], check="roots",
        note="kuadrat koefisien baru")
    add("v3-combo-4", "combo-v3", "debug",
        "total = 0\nfor i in range(5):\n    total += i\n"
        "print(totla)\n", "10", check="debug_fix",
        note="typo nama variabel")
    add("v3-combo-5", "combo-v3", "text",
        _shift("flag{v3_combo_caesar_only}", 19),
        "flag{v3_combo_caesar_only}", note="caesar shift 19")
    add("v3-combo-6", "combo-v3", "sequence",
        [3, 5, 9, 17, 33, 65], "129", note="rekurensi 2a-1")

    assert len(cases) == 36, len(cases)
    return cases


if __name__ == "__main__":
    for c in build_cases_v3():
        print(c["id"], c["category"], c["kind"], c["note"])
