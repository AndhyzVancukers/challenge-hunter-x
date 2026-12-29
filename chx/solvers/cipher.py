import base64
import binascii
import re
import time
from collections import Counter

from ..models import Solution
from ..proof import structural_proof, validate_json

# Rough English letter frequencies for scoring candidate plaintexts.
_FREQ = {
    "e": 12.7, "t": 9.1, "a": 8.2, "o": 7.5, "i": 7.0, "n": 6.7, "s": 6.3,
    "h": 6.1, "r": 6.0, "d": 4.3, "l": 4.0, "c": 2.8, "u": 2.8, "m": 2.4,
    "w": 2.4, "f": 2.2, "g": 2.0, "y": 2.0, "p": 1.9, "b": 1.5, "v": 1.0,
    "k": 0.8, "j": 0.15, "x": 0.15, "q": 0.1, "z": 0.07, " ": 13.0,
}
_COMMON = [" the ", " and ", " of ", " to ", " yang ", " dan ", " di ",
           "flag", "ctf"]
# Frekuensi huruf Indonesia (aproksimasi korpus umum).
_FREQ_ID = {
    "a": 19.0, "i": 8.5, "n": 8.0, "e": 7.5, "t": 6.0, "r": 5.5,
    "s": 4.5, "k": 4.0, "d": 4.0, "m": 3.8, "u": 3.5, "l": 3.5,
    "p": 3.0, "g": 2.5, "b": 2.2, "y": 2.0, "h": 1.8, "j": 1.5,
    "w": 1.2, "c": 1.0, "f": 0.8, "o": 2.5, "v": 0.5, "z": 0.3,
    "x": 0.2, "q": 0.1, " ": 14.0,
}


def score_text(text):
    if not text:
        return -100.0
    printable = sum(c.isprintable() for c in text) / len(text)
    if printable < 0.95:
        return -50.0 + printable
    score_en = sum(_FREQ.get(c.lower(), -2.0) for c in text) / len(text)
    score_id = sum(_FREQ_ID.get(c.lower(), -2.0) for c in text) / len(text)
    score = max(score_en, score_id)
    low = text.lower()
    score += 3.0 * sum(w in low for w in _COMMON)
    if re.search(r"(flag|ctf)\{[^}]+\}", text, re.I):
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
        proof, detail = structural_proof(plain)
        if proof:
            # CRC struktur sah: bukti independen, bukan skor teks.
            sol = Solution(f"xor single-byte key {key:#04x}",
                           plain[:64].hex() + "...",
                           "XOR satu byte, struktur file tervalidasi",
                           60.0)
            sol.mark_verified(proof, detail)
            sols.append(sol)
            continue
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
    sol = Solution("vigenere", plain,
                   "Vigenère dengan kunci yang diberikan soal",
                   score_text(plain))
    sol.mark_verified("given-key-decrypt",
                      "dekripsi deterministik dengan kunci dari soal")
    return [sol]


def solve_substitution_hint(text):
    letters = [c.lower() for c in text if c.isalpha()]
    if len(letters) < 40:
        return []
    common = Counter(letters).most_common(5)
    hint = ", ".join(f"{c}={n}" for c, n in common)
    return [Solution("substitution frequency hint", hint,
                     "Huruf tersering; petakan ke e/t/a/o/i lalu uji", 0.0)]


# --- Skor n-gram: bigram/trigram Inggris umum sebagai bonus bahasa ---
_BIGRAMS = ["th", "he", "in", "er", "an", "re", "on", "at", "en", "nd",
            "ti", "es", "or", "te", "of", "ed", "is", "it", "al", "ar",
            "st", "to", "nt", "ng", "se", "ha", "as", "ou", "io", "le",
            "an", "ka", "di", "me", "er", "te", "pe", "ra", "ta", "ke",
            "da", "ri", "ia", "ar", "ti", "pa", "ma", "sa", "na", "la"]
_TRIGRAMS = ["the", "and", "ing", "ion", "tio", "ent", "ati", "for",
             "her", "ter", "hat", "tha", "ere", "ate", "his", "con",
             "res", "ver", "all", "ons", "ang", "dan", "kan", "nya",
             "men", "ter", "ber", "per", "ara", "ala"]


# Kata umum Inggris + Indonesia (daftar umum, BUKAN frasa benchmark).
_BIGRAM_SET = set(_BIGRAMS)
_WORDS = set(
    "the of and a to in is you that it he was for on are as with his they "
    "at be this have from or one had by word but not what all were we when "
    "your can said there use an each which she do how their if will up "
    "other about out many then them these so some her would make like him "
    "into time has look two more write go see number no way could people "
    "my than first water been call who oil its now find long down day did "
    "get come made may part over new sound take only little work know "
    "place year live me back give most very after thing our just name "
    "good man think say great where help through much before line right "
    "too mean old any same tell boy follow came want show also around "
    "form three small set put end does another well large must big even "
    "such because turn here why ask went men read need land different "
    "home us move try kind hand picture again change off play spell air "
    "away animal house point page letter mother answer found study still "
    "learn should world high every near add food between own below "
    "country plant last school father keep tree never start city earth "
    "eye light thought head under story saw left few while along might "
    "close something seem next hard open example begin life always those "
    "both paper together got group often run "
    "yang dan di ke dari ini itu dengan untuk tidak ada adalah akan "
    "pada juga saya aku kamu dia mereka kita kami sudah bisa atau "
    "karena tetapi jika saat telah lebih sangat hanya seperti setelah "
    "sebelum tentang antara menjadi dapat harus oleh lain satu dua "
    "tiga orang hari tahun waktu rumah anak ibu ayah pergi datang "
    "melihat membuat berkata tahu ingin perlu baik besar kecil baru "
    "lama jauh dekat cepat lambat pagi malam sekarang kemarin besok "
    "selalu sering kadang mungkin tentu saja lagi masih belum pernah "
    "semua setiap banyak sedikit beberapa sendiri bersama tanpa "
    "dalam luar atas bawah depan belakang kiri kanan tengah jalan "
    "kota desa sungai gunung laut pantai hutan sawah pasar sekolah "
    "kantor buku surat cerita lagu suara cahaya gelap terang".split())


def ngram_score(text):
    """Skor bahasa: frekuensi huruf + bigram/trigram umum per karakter."""
    if not text:
        return -100.0
    low = text.lower()
    score = score_text(text)
    score += 2.0 * sum(low.count(b) for b in _BIGRAMS) / max(len(low), 1) * 10
    score += 3.0 * sum(low.count(t) for t in _TRIGRAMS) / max(len(low), 1) * 10
    upper = sum(c.isupper() for c in text) / max(len(text), 1)
    score -= 4.0 * upper
    symbols = sum(not c.isalnum() and c not in " .,!?;:'\"-_(){}"
                  for c in text) / max(len(text), 1)
    score -= 30.0 * symbols
    tokens = re.findall(r"[a-z]+", low)
    if len(tokens) >= 3:
        recognized = sum(t in _WORDS for t in tokens) / len(tokens)
        score += 16.0 * recognized
    return score


# --- P1: recursive cipher solver (decoder bertingkat) ---

def _printable_ratio(text):
    if not text:
        return 0.0
    return sum(c.isprintable() or c in "\n\t" for c in text) / len(text)


def _try_decode_bytes(raw):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text if _printable_ratio(text) >= 0.95 else None


def _transforms(text):
    """Semua transformasi dekode yang berlaku: [(nama, hasil), ...]."""
    out = []
    stripped = text.strip()
    compact = re.sub(r"\s+", "", stripped)

    # Morse
    for s in solve_morse(stripped):
        out.append(("morse", s.answer))
    # Binary (grup 8 bit)
    if re.fullmatch(r"[01]{8}( [01]{8})*", stripped):
        raw = bytes(int(g, 2) for g in stripped.split())
        decoded = _try_decode_bytes(raw)
        if decoded:
            out.append(("binary", decoded))
    elif re.fullmatch(r"[01]{16,}", compact) and len(compact) % 8 == 0:
        raw = bytes(int(compact[i:i + 8], 2)
                    for i in range(0, len(compact), 8))
        decoded = _try_decode_bytes(raw)
        if decoded:
            out.append(("binary", decoded))
    # Hex
    if re.fullmatch(r"[0-9a-fA-F]+", compact) and len(compact) >= 8 \
            and len(compact) % 2 == 0 and not re.fullmatch(r"[01]+", compact):
        try:
            raw = bytes.fromhex(compact)
        except ValueError:
            raw = b""
        decoded = _try_decode_bytes(raw)
        if decoded:
            out.append(("hex", decoded))
        else:
            # Hex non-printable: mungkin XOR satu byte di dalamnya.
            for s in solve_xor_single(raw)[:2]:
                if _printable_ratio(s.answer) >= 0.95:
                    out.append((f"hex+{s.method}", s.answer))
            for s in solve_xor_repeating(raw, max_key_len=8, top=1):
                if _printable_ratio(s.answer) >= 0.95:
                    out.append((f"hex+{s.method}", s.answer))
    # Base64 / Base32
    if re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", compact) \
            and len(compact) >= 8 and len(compact) % 4 == 0:
        try:
            decoded = _try_decode_bytes(base64.b64decode(compact,
                                                         validate=True))
        except (binascii.Error, ValueError):
            decoded = None
        if decoded and decoded != stripped:
            out.append(("base64", decoded))
    if re.fullmatch(r"[A-Z2-7]+={0,6}", compact) and len(compact) >= 8 \
            and len(compact) % 8 == 0:
        try:
            decoded = _try_decode_bytes(base64.b32decode(compact))
        except (binascii.Error, ValueError):
            decoded = None
        if decoded and decoded != stripped:
            out.append(("base32", decoded))
    # URL encoding
    if re.search(r"%[0-9a-fA-F]{2}", stripped):
        import urllib.parse
        decoded = urllib.parse.unquote(stripped)
        if decoded != stripped:
            out.append(("url-decode", decoded))
    # Unicode escapes: \uXXXX, \xXX, &#NN;
    if re.search(r"\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|&#\d+;", stripped):
        decoded = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))),
                         stripped)
        decoded = decoded.encode("utf-8", "ignore").decode(
            "unicode_escape", "ignore")
        if decoded != stripped and _printable_ratio(decoded) >= 0.95:
            out.append(("unicode-decode", decoded))
    # Reverse (deterministik)
    if len(stripped) >= 8:
        out.append(("reverse", stripped[::-1]))
    # Atbash & ROT13 & Caesar (hanya bila cukup huruf)
    letters = sum(c.isalpha() for c in stripped)
    if letters >= 4:
        atbash = "".join(
            chr((155 if c.isupper() else 219) - ord(c)) if c.isalpha() else c
            for c in stripped)
        out.append(("atbash", atbash))
        out.append(("rot13", _caesar(stripped, 13)))
        for shift in range(1, 26):
            if shift == 13:
                continue
            out.append((f"caesar shift {shift}", _caesar(stripped, shift)))
    return out


def solve_recursive(text, max_depth=5, beam_width=32, top=5):
    """Decoder bertingkat beam-search dengan cycle detection.

    Setiap kandidat menyimpan jejak transformasi lengkap. Skor memakai
    ngram_score; flag pattern memberi bonus besar lewat score_text.
    Mengembalikan Solution terurut skor, method memuat rantai dekode."""
    start = text.strip()
    # state: (skor, teks, jejak tuple)
    beam = [(ngram_score(start), start, ())]
    seen = {start}
    finished = []
    for _depth in range(max_depth):
        candidates = []
        for _score, current, trace in beam:
            for name, decoded in _transforms(current):
                if decoded in seen or decoded == current:
                    continue
                seen.add(decoded)
                new_trace = trace + (name,)
                score = ngram_score(decoded) - 2.5 * len(new_trace)
                if name in ("base64", "base32", "hex", "binary", "morse",
                            "url-decode", "unicode-decode", "atbash",
                            "rot13", "reverse"):
                    score += 2.0
                candidates.append((score, decoded, new_trace))
        if not candidates:
            break
        candidates.sort(key=lambda item: item[0], reverse=True)
        # Diversitas beam: kandidat dekode struktural (base64/hex/dll)
        # jangan sampai tersingkir cabang caesar yang skornya semu tinggi.
        structural = [c for c in candidates
                      if c[2][-1].split("+")[0] in
                      ("base64", "base32", "hex", "binary", "morse",
                       "url-decode", "unicode-decode")]
        beam = structural[:beam_width // 2]
        for cand in candidates:
            if cand not in beam:
                beam.append(cand)
            if len(beam) >= beam_width:
                break
        finished.extend(beam)
        # Berhenti dini bila flag sudah ketemu di kandidat teratas.
        if beam and re.search(r"(flag|ctf)\{[^}]+\}", beam[0][1], re.I):
            break
    finished.sort(key=lambda item: item[0], reverse=True)
    sols, used = [], set()
    for score, decoded, trace in finished:
        if decoded in used or not trace:
            continue
        used.add(decoded)
        deterministic = all(
            step in ("base64", "base32", "hex", "binary",
                     "morse", "url-decode", "unicode-decode",
                     "atbash", "rot13", "reverse")
            for step in trace)
        sol = Solution(
            "recursive decode: " + " -> ".join(trace), decoded,
            "jejak transformasi: " + " -> ".join(trace), score)
        if deterministic:
            # Rantai tanpa pencarian kunci/shift: hasil adalah satu-
            # satunya dekode yang mungkin dari input.
            sol.mark_verified(
                "exact-decode-chain",
                "seluruh langkah deterministik: " + " -> ".join(trace))
        else:
            sol.evidence = ("rantai memuat pencarian shift/kunci; "
                            "pola flag bukan bukti independen")
        sols.append(sol)
        if len(sols) >= top:
            break
    return sols


# --- P2: Vigenere solver tanpa kunci (IC + Kasiski + frekuensi + n-gram) ---

def _index_of_coincidence(letters):
    n = len(letters)
    if n < 2:
        return 0.0
    counts = Counter(letters)
    return sum(v * (v - 1) for v in counts.values()) / (n * (n - 1))


def _kasiski_key_lengths(letters, max_len=24):
    """Jarak pengulangan trigram+4-gram -> faktor persekutuan."""
    positions = {}
    for n in (3, 4):
        for i in range(len(letters) - n + 1):
            positions.setdefault(letters[i:i + n], []).append(i)
    votes = Counter()
    for places in positions.values():
        for a, b in zip(places, places[1:]):
            dist = b - a
            for length in range(2, max_len + 1):
                if dist % length == 0:
                    votes[length] += 1
    return votes


def _chi_squared_shift(column):
    """Shift Caesar terbaik untuk satu kolom via chi-squared frekuensi."""
    best = []
    n = len(column)
    for shift in range(26):
        counts = Counter((ord(c) - 97 - shift) % 26 for c in column)
        chi = min(
            sum((counts.get(i, 0)
                 - max(freq[chr(97 + i)] / 100.0 * n, 0.01)) ** 2
                / max(freq[chr(97 + i)] / 100.0 * n, 0.01)
                for i in range(26))
            for freq in (_FREQ, _FREQ_ID))
        best.append((chi, shift))
    return sorted(best)


def vigenere_key_length_candidates(text, max_len=24):
    letters = [c.lower() for c in text if c.isalpha()]
    kasiski = _kasiski_key_lengths("".join(letters), max_len)
    scored = []
    for length in range(1, max_len + 1):
        columns = [letters[i::length] for i in range(length)]
        avg_ic = sum(_index_of_coincidence(col) for col in columns) / length
        # IC Inggris ~0.066, acak ~0.038. Kasiski memberi bonus kecil.
        score = avg_ic + 0.002 * min(kasiski.get(length, 0), 20)
        scored.append((score, length, avg_ic))
    return sorted(scored, reverse=True)


def solve_vigenere_crack(text, max_key_len=24, top=5, deadline_s=15.0):
    """Pecahkan Vigenere tanpa kunci; kandidat berperingkat n-gram.

    Batas waktu dinding eksplisit (default 25 detik) agar aman di
    Termux: panjang kunci yang belum dicoba saat deadline lewat
    dilewati, kandidat yang sudah ada tetap dikembalikan jujur."""
    letters_only = [c for c in text if c.isalpha()]
    if len(letters_only) < 30:
        return []
    start = time.monotonic()
    sols = []
    tried_lengths = [length for _s, length, _ic in
                     vigenere_key_length_candidates(text, max_key_len)[:7]]
    # Panjang paling menjanjikan (IC/Kasiski) dicoba dulu agar deadline
    # tidak memakan kandidat terbaik; sisanya menyusul menaik.
    ordered = tried_lengths + [n for n in range(1, 9)
                               if n not in tried_lengths]
    for length in ordered:
        if sols and time.monotonic() - start > deadline_s:
            break
        letters = [c.lower() for c in text if c.isalpha()]
        # Mulai dari shift chi-squared terbaik per kolom, lalu hill-climb:
        # coba semua shift satu kolom, pertahankan yang menaikkan skor
        # n-gram plaintext penuh. Cepat dan menghindari overfit kombinasi.
        shifts = [_chi_squared_shift(letters[i::length])[0][1]
                  for i in range(length)]

        cipher_ints = [ord(c.lower()) - 97 for c in text if c.isalpha()]

        def evaluate(sh):
            # Skor cepat huruf-saja untuk hill-climb; skor akhir tetap
            # ngram_score penuh pada kandidat terbaik tiap panjang.
            plain_ints = [(c - sh[i % length]) % 26
                          for i, c in enumerate(cipher_ints)]
            uni = max(
                sum(freq[chr(97 + v)] for v in plain_ints)
                for freq in (_FREQ, _FREQ_ID)) / max(len(plain_ints), 1)
            big = sum(1 for a, b in zip(plain_ints, plain_ints[1:])
                      if chr(97 + a) + chr(97 + b) in _BIGRAM_SET)
            fast = uni + 6.0 * big / max(len(plain_ints), 1)
            key_try = "".join(chr(97 + s) for s in sh)
            return fast, key_try, None

        best = evaluate(shifts)
        for _pass in range(3):
            improved = False
            for i in range(length):
                for shift in range(26):
                    if shift == shifts[i]:
                        continue
                    trial = shifts.copy()
                    trial[i] = shift
                    cand = evaluate(trial)
                    if cand[0] > best[0]:
                        best, shifts, improved = cand, trial, True
            if not improved:
                break
        _bs, key, _none = best
        plain = solve_vigenere(text, key)[0].answer
        # Poles akhir: variasi satu karakter kunci dinilai n-gram penuh.
        best_full = ngram_score(plain)
        for i in range(length):
            for ch in "abcdefghijklmnopqrstuvwxyz":
                if ch == key[i]:
                    continue
                trial_key = key[:i] + ch + key[i + 1:]
                trial_plain = solve_vigenere(text, trial_key)[0].answer
                trial_score = ngram_score(trial_plain)
                if trial_score > best_full:
                    best_full, key, plain = trial_score, trial_key, trial_plain
        # Penalti kunci panjang: kelipatan panjang benar ikut cocok.
        score = ngram_score(plain) - 0.4 * length
        sols.append(Solution(
            f"vigenere crack key={key}", plain,
            f"panjang kunci {length} via IC+Kasiski, kunci dari "
            "frekuensi kolom (chi-squared), peringkat n-gram",
            score, False,
            "kunci hasil pencarian; re-encrypt round-trip bukan bukti",
            status="solved-unverified"))
    sols.sort(key=lambda s: s.score, reverse=True)
    # Dedupe plaintext sama (kunci kelipatan menghasilkan teks sama).
    out, used = [], set()
    for s in sols:
        if s.answer not in used:
            used.add(s.answer)
            out.append(s)
    return out[:top]


# --- P2: repeating-key XOR solver ---

def _hamming(a, b):
    return sum(bin(x ^ y).count("1") for x, y in zip(a, b))


def xor_key_length_candidates(data, max_len=32):
    scored = []
    for length in range(1, max_len + 1):
        blocks = [data[i:i + length]
                  for i in range(0, len(data) - length + 1, length)][:8]
        if len(blocks) < 2:
            continue
        dists = [_hamming(blocks[i], blocks[i + 1]) / length
                 for i in range(len(blocks) - 1)]
        scored.append((sum(dists) / len(dists), length))
    return sorted(scored)


_MAGIC_BYTES = [b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"%PDF",
                b"PK\x03\x04", b"\x7fELF", b"\x1f\x8b", b"BM"]


def classify_plain_bytes(data):
    """Bedakan teks / terstruktur / biner dan beri skor kewajaran.

    Mengembalikan (jenis, skor). Skor teks memakai bahasa; biner
    memakai magic header, rasio nol, dan entropi wajar."""
    if not data:
        return "empty", -100.0
    flag = re.search(rb"(flag|ctf)\{[^}]+\}", data, re.I)
    printable = sum(32 <= b < 127 or b in (9, 10, 13) for b in data)
    ratio = printable / len(data)
    if ratio >= 0.98:
        text = data.decode("utf-8", "ignore")
        stripped = text.strip()
        if stripped[:1] in "{[<" and ('"' in stripped or "</" in stripped):
            return "structured", ngram_score(text) + 4.0
        return "text", ngram_score(text)
    score = 0.0
    for magic in _MAGIC_BYTES:
        if data.startswith(magic):
            score += 25.0
            break
    zeros = data.count(0) / len(data)
    score += 6.0 * min(zeros * 4, 1.0)          # padding biner wajar
    score += 8.0 * ratio                          # string tertanam
    counts = Counter(data)
    import math as _math
    entropy = -sum((c / len(data)) * _math.log2(c / len(data))
                   for c in counts.values())
    if entropy > 7.5:
        score -= 10.0                             # tampak masih terenkripsi
    if flag:
        score += 15.0
    return "binary", score


def _xor_column_candidates(column, top=8):
    """Kandidat byte kunci per kolom: skor teks DAN skor biner."""
    scored = []
    for key in range(256):
        plain = bytes(b ^ key for b in column)
        printable = sum(32 <= b < 127 or b in (9, 10, 13)
                        for b in plain) / max(len(plain), 1)
        text_score = sum(_FREQ.get(chr(b).lower(), -3.0)
                         for b in plain if 32 <= b < 127)
        text_score += 4.0 * sum(b in b"_{}" for b in plain)
        text_score -= 30.0 * (1.0 - printable) * len(plain)
        # Skor biner: byte nol dan byte umum file biner dihargai.
        binary_score = (6.0 * plain.count(0)
                        + 2.0 * sum(b in (0xFF, 0xFE, 0x00, 0x01)
                                    for b in plain)
                        + 1.0 * sum(32 <= b < 127 for b in plain))
        n = max(len(plain), 1)
        scored.append((max(text_score / n, binary_score / n), key))
    return [key for _s, key in sorted(scored, reverse=True)[:top]]


def solve_xor_repeating(data, max_key_len=32, top=5):
    """Pecahkan XOR kunci berulang: Hamming untuk panjang kunci,
    skor frekuensi per kolom, validasi plaintext tercetak + n-gram."""
    if isinstance(data, str):
        try:
            data = bytes.fromhex(re.sub(r"\s+", "", data))
        except ValueError:
            return []
    if len(data) < 8:
        return []
    lengths = [length for _d, length in
               xor_key_length_candidates(data, max_key_len)[:7]]
    sols = []
    for length in sorted(set(lengths + list(range(1, 9)))):
        columns = [data[i::length] for i in range(length)]
        per_col = 10 if length <= 4 else 6 if length <= 12 else 5
        cand_per_col = [_xor_column_candidates(col, top=per_col)
                        for col in columns]
        if any(not c for c in cand_per_col):
            continue
        # Mulai dari kandidat kolom terbaik, lalu hill-climb per kolom
        # atas kandidat teratas dengan skor plaintext penuh.
        def evaluate(combo):
            plain_bytes = bytes(b ^ combo[i % length]
                                for i, b in enumerate(data))
            kind, kind_score = classify_plain_bytes(plain_bytes)
            # Bukti struktur/checksum mengalahkan skor teks: CRC sah
            # tidak bisa dihasilkan kunci salah secara praktis.
            proof, detail = structural_proof(plain_bytes)
            if proof:
                kind_score += 80.0
            elif plain_bytes[:4] in (b"\x89PNG", b"PK\x03\x04"):
                # Magic cocok tetapi CRC/struktur gagal: kunci salah
                # yang dipaksa seed header, bukan plaintext biner sah.
                kind_score -= 40.0
            else:
                ok_json, _d, _p = validate_json(plain_bytes)
                if ok_json:
                    kind_score += 30.0  # format saja: skor, bukan bukti
                elif plain_bytes[:1] in b"{[":
                    # Skor parsial JSON agar hill-climb punya gradien
                    # menuju parse penuh (tetap bukan bukti).
                    printable = sum(32 <= b < 127 for b in plain_bytes)
                    structural = sum(b in b'{}[]":,0123456789'
                                       for b in plain_bytes)
                    weird = sum(b in b"~`^\\|<>@#$%&*+=;'"
                                for b in plain_bytes)
                    if printable / len(plain_bytes) >= 0.98:
                        kind_score += (8.0 * structural / len(plain_bytes)
                                       - 25.0 * weird / len(plain_bytes))
            flag = re.search(rb"(flag|ctf)\{[^}]+\}", plain_bytes, re.I)
            if flag and (kind == "binary"
                         or len(flag.group(0)) >= 0.8 * len(plain_bytes)):
                plain = flag.group(0).decode("utf-8", "ignore")
            elif kind in ("text", "structured"):
                plain = plain_bytes.decode("utf-8", "ignore")
            else:
                plain = plain_bytes[:64].hex() + "..."
            return (kind_score - 0.9 * length * min(1.0, 300 / len(data)),
                    bytes(combo),
                    plain, kind, proof, detail)

        combo = [cand[0] for cand in cand_per_col]
        best = evaluate(combo)
        # Seed known-plaintext: flag CTF dan header file lazim.
        # Pencarian; verified hanya bila CRC struktur sah (proof.py).
        for prefix in (b"flag{", b"ctf{", b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR",
                       b"PK\x03\x04\x14\x00\x00\x00\x08\x00",
                       b"PK\x03\x04\x14\x00\x00\x00\x00\x00",
                       b"PK\x03\x04\x0a\x00\x00\x00\x00\x00",
                       b'{"', b"[{"):
            if len(prefix) <= len(data) and (
                    prefix[:1] in b"fc" and len(data) > 200):
                continue
            if len(prefix) <= len(data):
                seeded = combo.copy()
                for i, pb in enumerate(prefix):
                    seeded[i % length] = data[i] ^ pb
                cand = evaluate(seeded)
                if cand and (best is None or cand[0] > best[0]):
                    best, combo = cand, seeded
        # Seed flag{ pada offset tak diketahui (CTF lazim): turunkan
        # byte kunci kolom yang tertutup, nilai plaintext penuh.
        if len(data) <= 256:
            for offset in range(len(data) - 4):
                seeded = combo.copy()
                for i, pb in enumerate(b"flag{"):
                    seeded[(offset + i) % length] = data[offset + i] ^ pb
                cand = evaluate(seeded)
                if cand and cand[0] > best[0]:
                    best, combo = cand, seeded
        if best[4]:
            score, key, plain, kind, proof, detail = best
            sol = Solution(f"xor repeating key={key!r}", plain,
                           "seed header + validasi struktur/checksum",
                           score, False, "", status="solved-unverified")
            sol.mark_verified(proof, detail)
            sols.append(sol)
            continue
        # Data pendek: hill-climb semua 256 byte per kolom agar
        # plaintext terstruktur (JSON) tidak bergantung kandidat kolom.
        climb_keys = [range(256) if len(data) <= 512 and length <= 16
                      else cand_per_col[i] for i in range(length)]
        for _pass in range(3):
            improved = False
            for i in range(length):
                for key in climb_keys[i]:
                    if key == combo[i]:
                        continue
                    trial = combo.copy()
                    trial[i] = key
                    cand = evaluate(trial)
                    if cand and (best is None or cand[0] > best[0]):
                        best, combo, improved = cand, trial, True
            if not improved:
                break
        if best:
            score, key, plain, kind, proof, detail = best
            sol = Solution(
                f"xor repeating key={key!r}", plain,
                f"panjang kunci {length} via normalized Hamming, "
                f"kunci dari skor kolom/seed header, plaintext jenis "
                f"{kind} (binary-aware scoring)",
                score, False,
                "kunci hasil pencarian; round-trip bukan bukti",
                status="solved-unverified")
            if proof:
                sol.mark_verified(proof, detail)
            sols.append(sol)
    sols.sort(key=lambda s: s.score, reverse=True)
    out, used = [], set()
    for s in sols:
        if s.answer not in used:
            used.add(s.answer)
            out.append(s)
    return out[:top]
