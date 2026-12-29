"""AES-128/192/256 murni Python (ECB/CBC/CTR), tanpa dependensi.

Jalur murni selalu jalan (stdlib saja, cocok Termux ARM64). Bila
PyCryptodome terpasang, backend cepatnya terdeteksi runtime dan dipakai
untuk operasi blok; hasil identik, terverifikasi vektor uji NIST.

Kecepatan jalur murni: orde puluhan KB/detik di CPU biasa — cukup untuk
soal CTF, bukan untuk enkripsi file besar.
"""
from collections import Counter

from ..models import Solution


def _gf_mul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return p


def _gf_pow(a, e):
    r = 1
    while e:
        if e & 1:
            r = _gf_mul(r, a)
        a = _gf_mul(a, a)
        e >>= 1
    return r


def _build_sboxes():
    sbox, inv = [0] * 256, [0] * 256
    for i in range(256):
        x = 0 if i == 0 else _gf_pow(i, 254)
        s = x
        for shift in (1, 2, 3, 4):
            s ^= ((x << shift) | (x >> (8 - shift))) & 0xFF
        s = (s ^ 0x63) & 0xFF
        sbox[i] = s
        inv[s] = i
    return sbox, inv


_SBOX, _INV_SBOX = _build_sboxes()
_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36,
         0x6C, 0xD8, 0xAB, 0x4D]


def _expand_key(key):
    nk = len(key) // 4
    if nk not in (4, 6, 8):
        raise ValueError("kunci AES harus 16, 24, atau 32 byte")
    nr = nk + 6
    words = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    for i in range(nk, 4 * (nr + 1)):
        temp = list(words[i - 1])
        if i % nk == 0:
            temp = temp[1:] + temp[:1]
            temp = [_SBOX[b] for b in temp]
            temp[0] ^= _RCON[i // nk - 1]
        elif nk > 6 and i % nk == 4:
            temp = [_SBOX[b] for b in temp]
        words.append([a ^ b for a, b in zip(words[i - nk], temp)])
    # Round keys as flat 16-byte lists, column-major like the state.
    return [[words[4 * r + c][row] for c in range(4) for row in range(4)]
            for r in range(nr + 1)], nr


def _add_round_key(state, rk):
    return [s ^ k for s, k in zip(state, rk)]


def _reorder(s, inverse):
    # state index = row + 4*col. ShiftRows: row r rotates left by r.
    out = [0] * 16
    for r in range(4):
        for c in range(4):
            src_c = (c - r) % 4 if inverse else (c + r) % 4
            out[r + 4 * c] = s[r + 4 * src_c]
    return out


def _mix_columns(s, inverse):
    out = [0] * 16
    coeffs = (14, 11, 13, 9) if inverse else (2, 3, 1, 1)
    for c in range(4):
        col = s[4 * c:4 * c + 4]
        for r in range(4):
            out[4 * c + r] = (
                _gf_mul(col[r], coeffs[0]) ^ _gf_mul(col[(r + 1) % 4], coeffs[1])
                ^ _gf_mul(col[(r + 2) % 4], coeffs[2])
                ^ _gf_mul(col[(r + 3) % 4], coeffs[3]))
    return out


def encrypt_block(key, block):
    if len(block) != 16:
        raise ValueError("blok AES harus 16 byte")
    fast = _fast_cipher(key)
    if fast is not None:
        return fast.encrypt(block)
    rks, nr = _expand_key(key)
    state = _add_round_key(list(block), rks[0])
    for rnd in range(1, nr):
        state = [_SBOX[b] for b in state]
        state = _reorder(state, inverse=False)
        state = _mix_columns(state, inverse=False)
        state = _add_round_key(state, rks[rnd])
    state = [_SBOX[b] for b in state]
    state = _reorder(state, inverse=False)
    state = _add_round_key(state, rks[nr])
    return bytes(state)


def decrypt_block(key, block):
    if len(block) != 16:
        raise ValueError("blok AES harus 16 byte")
    fast = _fast_cipher(key)
    if fast is not None:
        return fast.decrypt(block)
    rks, nr = _expand_key(key)
    state = _add_round_key(list(block), rks[nr])
    for rnd in range(nr - 1, 0, -1):
        state = _reorder(state, inverse=True)
        state = [_INV_SBOX[b] for b in state]
        state = _add_round_key(state, rks[rnd])
        state = _mix_columns(state, inverse=True)
    state = _reorder(state, inverse=True)
    state = [_INV_SBOX[b] for b in state]
    state = _add_round_key(state, rks[0])
    return bytes(state)


def _fast_cipher(key):
    try:
        from Crypto.Cipher import AES
        return AES.new(key, AES.MODE_ECB)
    except ImportError:
        return None


def backend():
    return "pycryptodome" if _fast_cipher(b"\x00" * 16) else "pure-python"


def pkcs7_pad(data, block=16):
    n = block - len(data) % block
    return data + bytes([n]) * n


def pkcs7_unpad(data, block=16):
    if not data or len(data) % block:
        raise ValueError("padding tidak valid")
    n = data[-1]
    if n < 1 or n > block or data[-n:] != bytes([n]) * n:
        raise ValueError("padding tidak valid")
    return data[:-n]


def _xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def encrypt_ecb(key, data, pad=True):
    if pad:
        data = pkcs7_pad(data)
    return b"".join(encrypt_block(key, data[i:i + 16])
                    for i in range(0, len(data), 16))


def decrypt_ecb(key, data, pad=True):
    out = b"".join(decrypt_block(key, data[i:i + 16])
                   for i in range(0, len(data), 16))
    return pkcs7_unpad(out) if pad else out


def encrypt_cbc(key, iv, data, pad=True):
    if pad:
        data = pkcs7_pad(data)
    out, prev = [], iv
    for i in range(0, len(data), 16):
        prev = encrypt_block(key, _xor(data[i:i + 16], prev))
        out.append(prev)
    return b"".join(out)


def decrypt_cbc(key, iv, data, pad=True):
    out, prev = [], iv
    for i in range(0, len(data), 16):
        block = data[i:i + 16]
        out.append(_xor(decrypt_block(key, block), prev))
        prev = block
    plain = b"".join(out)
    return pkcs7_unpad(plain) if pad else plain


def _ctr_crypt(key, nonce, data):
    # nonce: 16-byte initial counter block, incremented big-endian.
    out = []
    counter = int.from_bytes(nonce, "big")
    for i in range(0, len(data), 16):
        keystream = encrypt_block(key, counter.to_bytes(16, "big"))
        out.append(_xor(data[i:i + 16], keystream))
        counter = (counter + 1) % (1 << 128)
    return b"".join(out)


encrypt_ctr = _ctr_crypt
decrypt_ctr = _ctr_crypt


def detect_ecb(data):
    """Blok 16-byte berulang = indikasi kuat mode ECB."""
    blocks = [data[i:i + 16] for i in range(0, len(data) - 15, 16)]
    if not blocks:
        return {"ecb_likely": False, "repeated": 0, "blocks": 0}
    repeated = sum(n - 1 for n in Counter(blocks).values() if n > 1)
    return {"ecb_likely": repeated > 0, "repeated": repeated,
            "blocks": len(blocks)}


def padding_oracle_analyze(iv, ciphertext):
    """Analisis lokal struktur CBC untuk serangan padding oracle (CTF saja).

    Mengembalikan rencana serangan: jumlah blok dan byte yang bisa
    dipulihkan per blok. Eksekusi oracle-nya sendiri harus disediakan
    pemanggil terhadap target lab/berizin.
    """
    if len(ciphertext) % 16 or not ciphertext:
        return {"ok": False, "error": "ciphertext bukan kelipatan 16 byte"}
    blocks = len(ciphertext) // 16
    return {"ok": True, "blocks": blocks, "recoverable_bytes": blocks * 16,
            "queries_estimate": blocks * 16 * 128,
            "note": "serangan byte-per-byte dari blok terakhir; "
                    "hanya untuk oracle CTF/lab berizin"}


def solve_aes_ecb_hex(key_hex, ct_hex):
    try:
        key, ct = bytes.fromhex(key_hex), bytes.fromhex(ct_hex)
        plain = decrypt_ecb(key, ct)
        text = plain.decode("utf-8")
    except (ValueError, UnicodeDecodeError) as exc:
        return [Solution("aes-ecb", f"gagal: {exc}", "dekripsi AES-ECB", 0)]
    return [Solution("aes-ecb", text, f"AES-{len(key) * 8}-ECB, backend {backend()}",
                     10, encrypt_ecb(key, plain) == ct, "re-encrypt == ct",
                     proof="given-key-decrypt")]
