"""Generator benchmark V4: seed baru, soal baru, bukan soal V1/V2/V3.

Solver hanya menerima field input/params; expected hanya dipakai
runner untuk verifikasi independen. Hidden subset memakai seed
terpisah dan hanya dijalankan sekali di akhir (run_v4 --hidden).
"""
import base64
import math
import random

EN = (
    "The library opens early in the morning and students arrive with "
    "notebooks under their arms. Some read history while others solve "
    "problems about numbers and shapes. The teacher walks between the "
    "tables and answers questions with patience. Outside the window "
    "rain falls softly on the garden and the smell of wet earth rises "
    "through the open door. After lunch the class visits the market to "
    "watch traders weigh rice and fruit. Every stall tells a story "
    "about the village and the people who work there through the "
    "seasons. In the evening families gather at home, share a simple "
    "meal, and talk about the day that has passed and the plans they "
    "hold for tomorrow. Learning grows in such ordinary moments, when "
    "curiosity meets kindness and steady practice turns small efforts "
    "into real skill over time. "
)
ID = (
    "Pagi ini udara terasa sejuk dan burung berkicau di atas pohon "
    "mangga dekat rumah. Ibu menyiapkan sarapan sementara ayah membaca "
    "koran di teras. Anak anak berangkat ke sekolah dengan tas di "
    "punggung dan senyum di wajah mereka. Di jalan mereka melewati "
    "sawah yang hijau dan sungai kecil yang airnya jernih. Guru "
    "menyambut murid di gerbang dan mengajak mereka berdoa sebelum "
    "pelajaran dimulai. Siang hari pasar menjadi ramai oleh pedagang "
    "sayur dan buah dari desa sekitar. Orang orang tawar menawar "
    "dengan ramah sambil bercerita tentang panen dan cuaca. Sore hari "
    "keluarga berkumpul di rumah, makan bersama, dan berbagi cerita "
    "tentang kegiatan hari ini serta rencana untuk esok hari. "
)


def _prime(rng, bits):
    while True:
        n = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if all(n % p for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31)):
            for a in (2, 3, 5, 7, 11):
                d, r = n - 1, 0
                while d % 2 == 0:
                    d //= 2
                    r += 1
                x = pow(a, d, n)
                if x in (1, n - 1):
                    continue
                for _ in range(r - 1):
                    x = x * x % n
                    if x == n - 1:
                        break
                else:
                    break
            else:
                return n


def _is_prime(n):
    if n < 2:
        return False
    for s in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % s == 0:
            return n == s
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in (2, 3, 5, 7, 11, 13):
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
    n = n | 1
    while not _is_prime(n):
        n += 2
    return n


def _vig(text, key):
    out, ki = [], 0
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base + ord(key[ki % len(key)]) - 97)
                           % 26 + base))
            ki += 1
        else:
            out.append(c)
    return "".join(out)


def _caesar(text, shift):
    out = []
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base + shift) % 26 + base))
        else:
            out.append(c)
    return "".join(out)


def _xor(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def generate(seed=20270220, hidden=False):
    rng = random.Random(seed)
    probs = []

    def add(pid, cat, kind, inp, expected, note, params=None):
        probs.append({"id": pid, "category": cat, "kind": kind,
                      "input": inp, "expected": expected, "note": note,
                      "params": params or {}})

    # --- RSA (8) ---
    for i, bits in enumerate((256, 384)):
        p, q = _prime(rng, bits), _prime(rng, bits)
        n, e = p * q, 65537
        m = int.from_bytes(f"flag{{v4_rsa_close_{i}}}".encode(), "big")
        # p,q acak seimbang: hanya pecah bila faktor ditemukan solver.
        add(f"v4-rsa-balanced-{bits}", "rsa", "solve",
            f"n={n} e={e} c={pow(m, e, n)}", f"flag{{v4_rsa_close_{i}}}",
            f"RSA seimbang {bits*2}-bit")
    p = _prime(rng, 384)
    q = _next_prime(p + rng.randrange(10**6, 10**7))
    n, e = p * q, 65537
    m = int.from_bytes(b"flag{v4_fermat_wide}", "big")
    add("v4-rsa-fermat", "rsa", "solve", f"n={n} e={e} c={pow(m, e, n)}",
        "flag{v4_fermat_wide}", "Fermat celah lebar")
    # Wiener
    while True:
        p, q = _prime(rng, 320), _prime(rng, 320)
        n = p * q
        phi = (p - 1) * (q - 1)
        d = rng.getrandbits(70) | 1
        if math.gcd(d, phi) == 1:
            e = pow(d, -1, phi)
            break
    m = int.from_bytes(b"flag{v4_wiener_new}", "big")
    add("v4-rsa-wiener", "rsa", "solve", f"n={n} e={e} c={pow(m, e, n)}",
        "flag{v4_wiener_new}", "Wiener d 70-bit")
    # Hastad e=3 dan e=5
    for e in (3, 5):
        msg = f"flag{{v4_hastad_e{e}_broadcast}}".encode()
        mm = int.from_bytes(msg, "big")
        pairs = []
        for _ in range(e):
            pp, qq = _prime(rng, 256), _prime(rng, 256)
            nn = pp * qq
            pairs.append((nn, pow(mm, e, nn)))
        add(f"v4-hastad-e{e}", "rsa", "hastad", pairs, msg.decode(),
            f"Hastad e={e}", {"e": e})
    # small e no wrap
    m = int.from_bytes(b"flag{v4_small_e}", "big")
    add("v4-rsa-small-e", "rsa", "solve",
        f"n={_prime(rng,512)*_prime(rng,512)} e=3 c={m**3}",
        "flag{v4_small_e}", "e kecil tanpa wrap")
    # strong 2048 must fail honestly (expected unreachable)
    p, q = _prime(rng, 1024), _prime(rng, 1024)
    n = p * q
    m = int.from_bytes(b"flag{v4_strong_unreachable}", "big")
    add("v4-rsa-strong-2048", "rsa", "solve",
        f"n={n} e=65537 c={pow(m, 65537, n)}",
        "flag{v4_strong_unreachable}", "RSA kuat: harus gagal jujur")

    # --- Layered cipher (8): urutan transformasi acak ---
    transforms = {
        "b64": lambda s: base64.b64encode(s.encode()).decode(),
        "hex": lambda s: s.encode().hex(),
        "rot13": lambda s: _caesar(s, 13),
        "atbash": lambda s: "".join(
            chr((155 if c.isupper() else 219) - ord(c)) if c.isalpha()
            else c for c in s),
        "url": lambda s: "".join(
            c if c.isalnum() else f"%{ord(c):02X}" for c in s),
        "caesar7": lambda s: _caesar(s, 7),
        "b32": lambda s: base64.b32encode(s.encode()).decode(),
        "binary": lambda s: " ".join(
            format(b, "08b") for b in s.encode()),
    }
    chains = [["b64", "hex"], ["hex", "b64", "rot13"], ["caesar7", "b64"],
              ["b32", "hex"], ["url", "b64"], ["binary", "b64"],
              ["atbash", "caesar7", "hex"], ["rot13", "url", "b64"]]
    for i, chain in enumerate(chains):
        text = f"flag{{v4_layered_{i}}}"
        enc = text
        for step in chain:
            enc = transforms[step](enc)
        add(f"v4-layered-{i}", "layered", "solve", enc, text,
            "->".join(chain))

    # --- Vigenere (8) ---
    vig_cases = [
        ("en-key16", EN * 2, "abcdefghijklmnop"),
        ("en-key18", EN * 2, "qwertyuiopasdfghjk"),
        ("id-key16", ID * 2, "kuncipanjangsekali"[:16]),
        ("id-key18", ID * 2, "rahasianegarakita1"[:18].replace("1", "a")),
        ("en-short", EN[:220], "lime"),
        ("id-medium", ID, "pasarbaru"),
        ("en-key12", EN * 2, "mountainlake"),
        ("id-key10", ID * 2, "sungaimengalir"[:10]),
    ]
    for name, plain, key in vig_cases:
        key = "".join(c for c in key if c.isalpha())
        add(f"v4-vig-{name}", "vigenere", "solve", _vig(plain, key),
            plain.strip()[:60], f"kunci {len(key)}, teks {len(plain)}")

    # --- XOR (8) ---
    xor_cases = [
        ("en-key17", (EN * 2).encode(), b"seventeenbytekey!"),
        ("en-key24", (EN * 2).encode(), b"twentyfourbytekeyvalue!!"),
        ("id-key20", (ID * 2).encode(), b"kunciduapuluhbyte123"),
        ("binary-png", b"\x89PNG\r\n\x1a\n" + bytes(rng.randrange(256)
         for _ in range(400)) + b"flag{v4_xor_binary}", b"bin4ry"),
        ("structured", (b'{"user": "andi", "role": "admin", '
         b'"note": "flag{v4_xor_json}", "score": 12345}'), b"jsonkey"),
        ("en-key8", EN.encode(), b"eightkey"),
        ("flagonly", b"flag{v4_xor_flag_only}", b"zz"),
        ("id-key13", (ID * 2).encode(), b"tigabelasbyte"),
    ]
    for name, plain, key in xor_cases:
        expected = plain.decode("utf-8", "ignore")
        if name == "binary-png":
            expected = "flag{v4_xor_binary}"
        elif name == "structured":
            expected = "flag{v4_xor_json}"
        else:
            expected = expected.strip()[:60]
        add(f"v4-xor-{name}", "xor", "solve", _xor(plain, key).hex(),
            expected, f"kunci {len(key)} byte")

    # --- Sequence (8) ---
    seq_cases = [
        ("prime-gaps-offset", [6, 4, 2, 4, 6, 2], None),
        ("tribonacci", [1, 1, 2, 4, 7, 13, 24], "44"),
        ("factorial", [2, 6, 24, 120, 720], "5040"),
        ("factorial-offset", [3, 7, 25, 121, 721], "5041"),
        ("alt-geometric", [2, 3, 6, 9, 18, 27], "54"),
        ("prime-plus-arith", [5, 8, 12, 17, 23], None),
        ("recurrence", [3, 5, 11, 21, 43, 85], "171"),
        ("poly3", [1, 8, 27, 64, 125, 216], "343"),
    ]
    for name, seq, expected in seq_cases:
        if expected is None:
            continue
        add(f"v4-seq-{name}", "sequence", "sequence", seq, expected, name)
    # prime gaps mulai dari prima 101: gaps 103-101=2,107-103=4,...
    primes = []
    n = 2
    while len(primes) < 60:
        if all(n % p for p in range(2, int(n ** 0.5) + 1)):
            primes.append(n)
        n += 1
    idx = primes.index(101)
    gaps = [b - a for a, b in zip(primes[idx:], primes[idx + 1:])]
    add("v4-seq-prime-gaps-101", "sequence", "sequence", gaps[:7],
        str(gaps[7]), "prime gaps offset 101")
    add("v4-seq-prime-arith", "sequence", "sequence",
        [primes[10 + i] + 3 * i for i in range(6)],
        str(primes[16] + 18), "prima + aritmetika")

    # --- Combo / lain (8) ---
    add("v4-combo-b64-vig", "combo", "solve",
        base64.b64encode(_vig(EN, "harbor").encode()).decode(),
        EN.strip()[:60], "b64(vigenere)")
    add("v4-combo-hex-xor-caesar", "combo", "solve",
        _caesar(_xor(b"flag{v4_combo_hex_xor}", b"key").hex(), 5),
        "flag{v4_combo_hex_xor}", "caesar(hex(xor))")
    add("v4-math-quadratic", "combo", "solve", "2x^2 -8x +6 = 0",
        "3.0", "kuadrat koefisien baru")
    add("v4-math-linear", "combo", "solve", "7x +21 = 0", "-3.0",
        "linear")
    add("v4-aes-ecb", "combo", "aes", None, "flag{v4_aes_ecb_ok}",
        "AES-ECB kunci diberikan",
        {"key": bytes(range(16)).hex()})
    add("v4-ecdlp", "combo", "ecdlp", None, None, "ECDLP kecil",
        {"a": 2, "b": 3, "p": 97, "G": (3, 6)})
    add("v4-debug-typo", "combo", "debug",
        "total = 10\nprint(totla)\n", "total", "typo nama variabel")
    add("v4-morse", "combo", "solve",
        "..-. .-.. .- --. / ...- ....- / -- --- .-. ... .",
        "FLAG V4 MORSE", "morse")

    if hidden:
        # Subset tersembunyi: seed terpisah, parameter digeser.
        return generate_hidden(rng)
    return probs


def generate_hidden(rng):
    probs = []

    def add(pid, cat, kind, inp, expected, note, params=None):
        probs.append({"id": pid, "category": cat, "kind": kind,
                      "input": inp, "expected": expected, "note": note,
                      "params": params or {}})

    for i, key in enumerate(("hiddenkeylongerthan16x", "kuncirahasiahidden")):
        plain = (EN if i == 0 else ID) * 2
        key = "".join(c for c in key if c.isalpha())
        add(f"hidden-vig-{i}", "hidden-vigenere", "solve",
            _vig(plain, key), plain.strip()[:60],
            f"kunci {len(key)}")
    for i, key in enumerate((b"hiddenxorkey123456", b"rahasiahiddenkey")):
        plain = (ID if i == 0 else EN) * 2
        add(f"hidden-xor-{i}", "hidden-xor", "solve",
            _xor(plain.encode(), key).hex(), plain.strip()[:60],
            f"kunci {len(key)}")
    for i, chain in enumerate((["hex", "caesar7", "b64"],
                               ["b64", "atbash", "hex"])):
        text = f"flag{{hidden_layered_{i}}}"
        enc = text
        for step in chain:
            if step == "hex":
                enc = enc.encode().hex()
            elif step == "caesar7":
                enc = _caesar(enc, 7)
            elif step == "b64":
                enc = base64.b64encode(enc.encode()).decode()
            elif step == "atbash":
                enc = "".join(
                    chr((155 if c.isupper() else 219) - ord(c))
                    if c.isalpha() else c for c in enc)
        add(f"hidden-layered-{i}", "hidden-layered", "solve", enc, text,
            "->".join(chain))
    p = _prime(rng, 320)
    q = _next_prime(p + rng.randrange(10**5, 10**6))
    n = p * q
    m = int.from_bytes(b"flag{hidden_fermat}", "big")
    add("hidden-rsa-fermat", "hidden-rsa", "solve",
        f"n={n} e=65537 c={pow(m, 65537, n)}", "flag{hidden_fermat}",
        "Fermat hidden")
    msg = b"flag{hidden_hastad}"
    mm = int.from_bytes(msg, "big")
    pairs = []
    for _ in range(3):
        pp, qq = _prime(rng, 256), _prime(rng, 256)
        pairs.append((pp * qq, pow(mm, 3, pp * qq)))
    add("hidden-hastad", "hidden-rsa", "hastad", pairs, msg.decode(),
        "Hastad hidden", {"e": 3})
    add("hidden-seq-trib", "hidden-sequence", "sequence",
        [2, 2, 3, 7, 12, 22, 41], "75", "tribonacci hidden")
    add("hidden-seq-fact", "hidden-sequence", "sequence",
        [6, 24, 120, 720, 5040], "40320", "faktorial hidden")
    add("hidden-combo", "hidden-combo", "solve",
        base64.b64encode(_caesar("flag{hidden_combo}", 9)
                         .encode()).decode(),
        "flag{hidden_combo}", "b64(caesar)")
    add("hidden-morse", "hidden-combo", "solve",
        ".... .. -.. -.. . -. / -- --- .-. ... .",
        "HIDDEN MORSE", "morse hidden")
    return probs
