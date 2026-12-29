"""Proof Engine V4.2: validasi struktur/checksum independen.

Prinsip: round-trip enkripsi/dekripsi dan parse format saja BUKAN bukti
kebenaran (kunci salah pun round-trip; teks acak bisa kebetulan parse).
Bukti terkuat yang diakui di sini adalah checksum kriptografis-struktural
yang tidak bisa dipalsukan pencarian kunci secara praktis:

- PNG: signature 8 byte, urutan chunk sah, CRC32 setiap chunk cocok,
  IHDR pertama, IEND terakhir. CRC cocok = bytes persis file asli.
- ZIP: local header + central directory konsisten dan CRC32 setiap
  entri cocok saat dibaca (zipfile.testzip).
- JSON: parse penuh hanya bukti format (lemah) -> TIDAK menopang
  verified; hanya menaikkan skor kandidat. Dicatat jujur sebagai
  "format" bukan "checksum".
"""
import binascii
import io
import json
import struct
import zipfile

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(data):
    """(ok, detail). ok hanya bila semua CRC chunk cocok."""
    if not data.startswith(PNG_SIGNATURE):
        return False, "signature PNG tidak cocok"
    pos = len(PNG_SIGNATURE)
    chunks = []
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length
        if end + 4 > len(data):
            return False, f"chunk {ctype!r} terpotong"
        body = data[pos + 4:end]
        (crc_stored,) = struct.unpack(">I", data[end:end + 4])
        if binascii.crc32(body) & 0xFFFFFFFF != crc_stored:
            return False, f"CRC chunk {ctype.decode('latin1')} tidak cocok"
        chunks.append(ctype)
        pos = end + 4
        if ctype == b"IEND":
            break
    if not chunks or chunks[0] != b"IHDR":
        return False, "chunk pertama bukan IHDR"
    if chunks[-1] != b"IEND":
        return False, "tidak ada IEND"
    if pos != len(data):
        return False, "ada bytes sisa setelah IEND"
    return True, f"PNG sah: {len(chunks)} chunk, semua CRC32 cocok"


def validate_zip(data):
    """(ok, detail). ok hanya bila central directory + CRC entri sah."""
    if not data.startswith(b"PK\x03\x04"):
        return False, "signature ZIP tidak cocok"
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
            if not names:
                return False, "ZIP tanpa entri"
            bad = zf.testzip()  # membaca semua entri, cek CRC32
            if bad is not None:
                return False, f"CRC entri {bad!r} tidak cocok"
    except Exception as exc:  # BadZipFile, zlib error, dll.
        return False, f"ZIP tidak sah: {type(exc).__name__}"
    return True, f"ZIP sah: {len(names)} entri, semua CRC32 cocok"


def validate_json(data):
    """(ok, detail, parsed). Bukti format saja, bukan checksum."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return False, "bukan UTF-8", None
    stripped = text.strip()
    if not stripped or stripped[0] not in "{[":
        return False, "bukan objek/array JSON", None
    try:
        parsed = json.loads(stripped)
    except ValueError:
        return False, "JSON tidak parse penuh", None
    if isinstance(parsed, dict) and parsed:
        return True, f"JSON objek sah, {len(parsed)} kunci", parsed
    if isinstance(parsed, list) and parsed:
        return True, f"JSON array sah, {len(parsed)} elemen", parsed
    return False, "JSON kosong", None


def structural_proof(data):
    """Bukti terkuat untuk bytes hasil dekripsi.

    Mengembalikan (proof_type, detail) atau ("", detail_format).
    proof_type "structural-checksum" hanya untuk PNG/ZIP ber-CRC sah.
    JSON sah mengembalikan ("", ...) agar tetap unverified.
    """
    if data.startswith(PNG_SIGNATURE):
        ok, detail = validate_png(data)
        return ("structural-checksum", detail) if ok else ("", detail)
    if data.startswith(b"PK\x03\x04"):
        ok, detail = validate_zip(data)
        return ("structural-checksum", detail) if ok else ("", detail)
    ok, detail, _parsed = validate_json(data)
    if ok:
        return "", detail + " (format saja, bukan bukti verified)"
    return "", "tidak ada struktur/checksum yang sah"
