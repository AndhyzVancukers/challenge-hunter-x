import re
import struct

from ..models import Solution

_MAGIC = [
    (b"\x89PNG", "PNG image"), (b"\xff\xd8\xff", "JPEG image"),
    (b"GIF8", "GIF image"), (b"%PDF", "PDF document"),
    (b"PK\x03\x04", "ZIP archive"), (b"\x7fELF", "ELF binary"),
    (b"MZ", "PE/Windows binary"), (b"ID3", "MP3 audio"),
    (b"RIFF", "RIFF container (WAV/AVI)"),
]


def identify(data):
    for magic, name in _MAGIC:
        if data.startswith(magic):
            return name
    return "unknown"


def strings(data, min_len=4):
    return [s.decode() for s in re.findall(rb"[\x20-\x7e]{%d,}" % min_len, data)]


def analyze_file(path):
    with open(path, "rb") as fh:
        data = fh.read()
    kind = identify(data)
    found = strings(data)
    flags = [s for s in found if re.search(r"[A-Za-z0-9_]+\{[^}]+\}", s)]
    answer = f"{kind}, {len(data)} bytes, {len(found)} strings"
    if flags:
        answer += "; flag-like: " + "; ".join(flags[:3])
    sol = Solution("forensics identify+strings", answer,
                   "magic bytes + strings tercetak", 5)
    if flags:
        # String persis ada di bytes file: bukti keberadaan, bukan pola.
        sol.mark_verified("exact-bytes-in-file",
                          "string flag persis ditemukan di bytes file")
    return [sol]


def elf_arch(data):
    if not data.startswith(b"\x7fELF") or len(data) < 20:
        return None
    bits = {1: 32, 2: 64}.get(data[4])
    endian = {1: "little", 2: "big"}.get(data[5])
    machine = struct.unpack("<H" if endian == "little" else ">H", data[18:20])[0]
    names = {3: "x86", 62: "x86-64", 40: "ARM", 183: "AArch64"}
    return f"ELF{bits} {endian} {names.get(machine, machine)}"
