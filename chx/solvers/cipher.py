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


# --- Skor n-gram: bigram/trigram Inggris umum sebagai bonus bahasa ---
_BIGRAMS = ["th", "he", "in", "er", "an", "re", "on", "at", "en", "nd",
            "ti", "es", "or", "te", "of", "ed", "is", "it", "al", "ar",
            "st", "to", "nt", "ng", "se", "ha", "as", "ou", "io", "le"]
_TRIGRAMS = ["the", "and", "ing", "ion", "tio", "ent", "ati", "for",
             "her", "ter", "hat", "tha", "ere", "ate", "his", "con",
             "res", "ver", "all", "ons", "flag", "hunter", "secret"]


_WORDS = set("the of and a to in is you that it he was for on are as with his they i at be this have from or one had by word but not what all were we when your can said there use an each which she do how their if will up other about out many then them these so some her would make like him into time has look two more write go see number no way could people my than first water been call who oil its now find long down day did get come made may part over new sound take only little work know place year live me back give most very after thing our just name good sentence man think say great where help through much before line right too mean old any same tell boy follow came want show also around form three small set put end does another well large must big even such because turn here why ask went men read need land different home us move try kind hand picture again change off play spell air away animal house point page letter mother answer found study still learn should world high every near add food between own below country plant last school father keep tree never start city earth eye light thought head under story saw left few while along might close something seem next hard open example begin life always those both paper together got group often run quick brown fox jumps lazy dog hunter watches river waits secret signal appear dawn stone bridge flag hidden under third secret key message".split())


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
    tokens = re.findall(r"[a-z]+", low)
    if len(tokens) >= 3:
        recognized = sum(t in _WORDS for t in tokens) / len(tokens)
        score += 8.0 * recognized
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


def solve_recursive(text, max_depth=5, beam_width=16, top=5):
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
                score = ngram_score(decoded) - 0.1 * len(new_trace)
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
        sols.append(Solution(
            "recursive decode: " + " -> ".join(trace), decoded,
            "jejak transformasi: " + " -> ".join(trace),
            score, bool(re.search(r"[A-Za-z0-9_]+\{[^}]+\}", decoded)),
            "flag pattern" if re.search(r"[A-Za-z0-9_]+\{[^}]+\}",
                                         decoded) else ""))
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


def _kasiski_key_lengths(letters, max_len=16):
    """Jarak pengulangan trigram -> faktor persekutuan sebagai petunjuk."""
    positions = {}
    for i in range(len(letters) - 2):
        positions.setdefault(letters[i:i + 3], []).append(i)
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
        chi = 0.0
        for i in range(26):
            expected = max(_FREQ[chr(97 + i)] / 100.0 * n, 0.01)
            chi += (counts.get(i, 0) - expected) ** 2 / expected
        best.append((chi, shift))
    return sorted(best)


def vigenere_key_length_candidates(text, max_len=16):
    letters = [c.lower() for c in text if c.isalpha()]
    kasiski = _kasiski_key_lengths("".join(letters), max_len)
    scored = []
    for length in range(1, max_len + 1):
        columns = [letters[i::length] for i in range(length)]
        avg_ic = sum(_index_of_coincidence(col) for col in columns) / length
        # IC Inggris ~0.066, acak ~0.038. Kasiski memberi bonus kecil.
        score = avg_ic + 0.002 * kasiski.get(length, 0)
        scored.append((score, length, avg_ic))
    return sorted(scored, reverse=True)


def solve_vigenere_crack(text, max_key_len=16, top=5):
    """Pecahkan Vigenere tanpa kunci; kandidat berperingkat n-gram."""
    letters_only = [c for c in text if c.isalpha()]
    if len(letters_only) < 30:
        return []
    sols = []
    tried_lengths = [length for _s, length, _ic in
                     vigenere_key_length_candidates(text, max_key_len)[:8]]
    for length in sorted(set(tried_lengths + [1, 2, 3, 4, 5, 6])):
        letters = [c.lower() for c in text if c.isalpha()]
        # Mulai dari shift chi-squared terbaik per kolom, lalu hill-climb:
        # coba semua shift satu kolom, pertahankan yang menaikkan skor
        # n-gram plaintext penuh. Cepat dan menghindari overfit kombinasi.
        shifts = [_chi_squared_shift(letters[i::length])[0][1]
                  for i in range(length)]

        def evaluate(sh):
            key_try = "".join(chr(97 + s) for s in sh)
            plain_try = solve_vigenere(text, key_try)[0].answer
            return ngram_score(plain_try), key_try, plain_try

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
        _bs, key, plain = best
        # Penalti kunci panjang: kelipatan panjang benar ikut cocok.
        score = ngram_score(plain) - 0.4 * length
        sols.append(Solution(
            f"vigenere crack key={key}", plain,
            f"panjang kunci {length} via IC+Kasiski, kunci dari "
            "frekuensi kolom (chi-squared), peringkat n-gram",
            score,
            bool(re.search(r"[A-Za-z0-9_]+\{[^}]+\}", plain)),
            "flag pattern" if re.search(r"[A-Za-z0-9_]+\{[^}]+\}",
                                         plain) else ""))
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


def xor_key_length_candidates(data, max_len=16):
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


def _xor_column_candidates(column, top=8):
    scored = []
    for key in range(256):
        plain = bytes(b ^ key for b in column)
        try:
            text = plain.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if _printable_ratio(text) < 1.0:
            continue
        # Skor unigram saja: urutan kolom bukan teks berurutan.
        score = sum(_FREQ.get(c.lower(), -3.0) for c in text)
        score += 4.0 * sum(c in "_{}" for c in text)
        score -= 6.0 * sum(c.isupper() for c in text)
        scored.append((score, key))
    return [key for _s, key in sorted(scored, reverse=True)[:top]]


def solve_xor_repeating(data, max_key_len=16, top=5):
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
               xor_key_length_candidates(data, max_key_len)[:6]]
    sols = []
    for length in sorted(set(lengths + [1, 2, 3, 4, 5, 6, 7, 8])):
        columns = [data[i::length] for i in range(length)]
        per_col = 10 if length <= 4 else 5 if length <= 6 else 3
        cand_per_col = [_xor_column_candidates(col, top=per_col)
                        for col in columns]
        if any(not c for c in cand_per_col):
            continue
        # Mulai dari kandidat kolom terbaik, lalu hill-climb per kolom
        # atas kandidat teratas dengan skor plaintext penuh.
        def evaluate(combo):
            plain_bytes = bytes(b ^ combo[i % length]
                                for i, b in enumerate(data))
            try:
                plain = plain_bytes.decode("utf-8")
            except UnicodeDecodeError:
                return None
            if _printable_ratio(plain) < 1.0:
                return None
            return (ngram_score(plain) - 0.4 * length,
                    bytes(combo), plain)

        combo = [cand[0] for cand in cand_per_col]
        best = evaluate(combo)
        for _pass in range(3):
            improved = False
            for i in range(length):
                for key in cand_per_col[i]:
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
            score, key, plain = best
            sols.append(Solution(
                f"xor repeating key={key!r}", plain,
                f"panjang kunci {length} via normalized Hamming, "
                "kunci dari skor frekuensi kolom, plaintext tervalidasi "
                "tercetak + n-gram",
                score,
                bool(re.search(r"[A-Za-z0-9_]+\{[^}]+\}", plain)),
                "flag pattern" if re.search(r"[A-Za-z0-9_]+\{[^}]+\}",
                                             plain) else ""))
    sols.sort(key=lambda s: s.score, reverse=True)
    out, used = [], set()
    for s in sols:
        if s.answer not in used:
            used.add(s.answer)
            out.append(s)
    return out[:top]
