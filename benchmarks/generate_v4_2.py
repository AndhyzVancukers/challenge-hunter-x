"""Generator benchmark V4.2: seed independen, soal baru.

Development dataset seed 42042; hidden dataset seed 987654 (hanya
dijalankan sekali di akhir, tidak dipakai tuning). Solver hanya
menerima input; expected hanya untuk verifikasi independen runner.
"""
import base64
import io
import json
import math
import random
import struct
import zipfile
import zlib

EN = ("Harbor lights blink across the water while fishing boats return "
      "with crates of silver fish. Workers unload the catch and sort "
      "it by size before the market opens. A baker near the pier sells "
      "warm bread to sailors who have been at sea for many days. "
      "Children chase gulls along the stone wall and laugh when waves "
      "splash their shoes. The lighthouse keeper climbs the narrow "
      "stairs each evening to check the lamp and record the weather "
      "in a leather notebook. Storms sometimes roll in from the "
      "horizon, but the town has learned to read the clouds and "
      "prepare early. When the sky clears, everyone gathers on the "
      "dock to mend nets, share stories, and plan the next voyage. ")
ID = ("Di kaki gunung terdapat desa kecil yang dikelilingi kebun kopi "
      "dan ladang jagung. Setiap pagi petani berjalan menyusuri jalan "
      "tanah sambil membawa cangkul dan bekal nasi. Suara sungai "
      "terdengar dari kejauhan bercampur kicau burung di pepohonan. "
      "Anak anak bermain layang layang di lapangan dekat balai desa "
      "setelah pulang sekolah. Ibu ibu berkumpul membuat kerajinan "
      "anyaman yang dijual ke kota pada akhir pekan. Ketika musim "
      "panen tiba, seluruh warga bekerja sama memetik hasil kebun "
      "dan merayakannya dengan makan bersama. Kehidupan desa berjalan "
      "tenang, penuh gotong royong dan rasa syukur atas alam. ")


def _xor(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def _png(rng):
    def chunk(ctype, body):
        return (struct.pack(">I", len(body)) + ctype + body
                + struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", rng.randint(1, 9), rng.randint(1, 9),
                       8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes(rng.randrange(256) for _ in range(12))
                   for _ in range(4))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _zip(flag):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("data.txt", "isi arsip " + flag)
    return buf.getvalue()


def _vigenere(text, key):
    out, ki = [], 0
    for c in text:
        if c.isalpha():
            base = 65 if c.isupper() else 97
            out.append(chr((ord(c) - base + ord(key[ki % len(key)]) - 97)
                           % 26 + base))
            ki += 1
        else:
            out.append(c)
    return "".join(out)


def _prime(rng, bits):
    while True:
        n = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if all(n % p for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31)):
            d, r = n - 1, 0
            while d % 2 == 0:
                d //= 2
                r += 1
            ok = True
            for a in (2, 3, 5, 7, 11):
                x = pow(a, d, n)
                if x in (1, n - 1):
                    continue
                for _ in range(r - 1):
                    x = x * x % n
                    if x == n - 1:
                        break
                else:
                    ok = False
                    break
            if ok:
                return n


def generate(seed=42042, hidden=False):
    rng = random.Random(seed)
    probs = []
    tag = "hidden" if hidden else "dev"
    n_layer = 3 if hidden else 6
    for i in range(n_layer):
        flag = f"flag{{v42_{tag}_layer_{i}_{rng.randrange(10**6)}}}"
        data = flag
        steps = rng.sample(["b64", "hex", "rot13", "reverse_b64"],
                           rng.randint(2, 3))
        for step in steps:
            if step == "b64":
                data = base64.b64encode(data.encode()).decode()
            elif step == "hex":
                data = data.encode().hex()
            elif step == "rot13":
                import codecs
                data = codecs.encode(data, "rot13")
            else:
                data = base64.b64encode(data[::-1].encode()).decode()
        probs.append({"id": f"{tag}-layer-{i}", "kind": "solve",
                      "input": data, "expected": flag})
    for i, klen in enumerate([8, 12, 16, 20] if not hidden else [14, 18]):
        flag = f"flag{{v42_{tag}_vig_{i}}}"
        plain = (EN if i % 2 == 0 else ID) * 2 + " The code is " + flag
        key = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz")
                      for _ in range(klen))
        probs.append({"id": f"{tag}-vig-{i}", "kind": "solve",
                      "input": _vigenere(plain, key), "expected": flag})
    for i in range(2 if hidden else 4):
        flag = f"flag{{v42_{tag}_xortext_{i}}}"
        plain = (f"secret message number {i} for the hunter team, "
                 f"the code is {flag} and nobody else should read it")
        key = bytes(rng.randrange(1, 256)
                    for _ in range(rng.choice([5, 9, 13, 17])))
        probs.append({"id": f"{tag}-xortext-{i}", "kind": "solve",
                      "input": _xor(plain.encode(), key).hex(),
                      "expected": flag})
    for i in range(2 if hidden else 3):
        key = bytes(rng.choice(b"abcdefghjkmnpqrstuvwxyz23456789")
                    for _ in range(rng.choice([6, 10, 14])))
        probs.append({"id": f"{tag}-xorpng-{i}", "kind": "solve",
                      "input": _xor(_png(rng), key).hex(),
                      "expected": repr(key)})
    for i in range(2 if hidden else 3):
        key = bytes(rng.choice(b"abcdefghjkmnpqrstuvwxyz23456789")
                    for _ in range(rng.choice([7, 11])))
        probs.append({"id": f"{tag}-xorzip-{i}", "kind": "solve",
                      "input": _xor(_zip(f"flag{{v42_{tag}_zip_{i}}}"),
                                    key).hex(),
                      "expected": repr(key)})
    for i in range(1 if hidden else 2):
        flag = f"flag{{v42_{tag}_json_{i}}}"
        plain = json.dumps({
            "user": "hunter", "flag": flag, "score": rng.randrange(10000),
            "challenge": "structured xor data with enough content here",
            "items": ["one", "two", "three", "four", "five"],
            "active": True}).encode()
        key = bytes(rng.choice(b"abcdefghjkmnpqrstuvwxyz")
                    for _ in range(8))
        probs.append({"id": f"{tag}-xorjson-{i}", "kind": "solve",
                      "input": _xor(plain, key).hex(), "expected": flag})
    seqs = []
    a, d = rng.randint(2, 9), rng.randint(3, 11)
    seqs.append(([a + d * i for i in range(6)], a + d * 6))
    seqs.append(([3 * 2 ** i + i for i in range(6)], 3 * 64 + 6))
    seqs.append(([(i + 2) ** 3 + 5 for i in range(6)], 8 ** 3 + 5))
    fib = [rng.randint(1, 5), rng.randint(1, 5)]
    for _ in range(6):
        fib.append(fib[-1] + fib[-2])
    seqs.append((fib, fib[-1] + fib[-2]))
    seqs.append(([math.factorial(i + 1) + 2 for i in range(6)],
                 math.factorial(7) + 2))
    trib = [1, 1, 2]
    for _ in range(5):
        trib.append(trib[-1] + trib[-2] + trib[-3])
    seqs.append((trib, trib[-1] + trib[-2] + trib[-3]))
    for i, (seq, nxt) in enumerate(seqs[:3] if hidden else seqs):
        probs.append({"id": f"{tag}-seq-{i}", "kind": "sequence",
                      "input": seq, "expected": str(nxt)})
    for i in range(1 if hidden else 3):
        p = _prime(rng, 256)
        q = p + rng.randrange(2, 2000) | 1
        while True:
            # q prima dekat p untuk Fermat
            cand = q
            q = _prime(rng, 256)
            if abs(q - p) < 10 ** 6:
                break
            q = cand + 2
            # cek primalitas sederhana via pow Fermat kecil
            if pow(2, q - 1, q) == 1 and pow(3, q - 1, q) == 1:
                break
        n, e = p * q, 65537
        m = int.from_bytes(f"flag{{v42_{tag}_rsa_{i}}}".encode(), "big")
        probs.append({"id": f"{tag}-rsa-{i}", "kind": "solve",
                      "input": f"n={n} e={e} c={pow(m, e, n)}",
                      "expected": f"flag{{v42_{tag}_rsa_{i}}}"})
    for i in range(1 if hidden else 2):
        r1, r2 = rng.randint(2, 12), rng.randint(13, 20)
        b, c = -(r1 + r2), r1 * r2
        probs.append({"id": f"{tag}-math-{i}", "kind": "solve",
                      "input": f"x^2{b:+d}x{c:+d}=0",
                      "expected": str(float(r1))})
    # RSA kuat harus gagal jujur
    p, q = _prime(rng, 512), _prime(rng, 512)
    n = p * q
    m = int.from_bytes(b"flag{strong}", "big")
    probs.append({"id": f"{tag}-rsa-strong", "kind": "solve",
                  "input": f"n={n} e=65537 c={pow(m, 65537, n)}",
                  "expected": "flag{strong}"})
    return probs
