"""Reverse engineering statis: parser ELF/PE + analisis pola, stdlib saja.

Analisis statis murni: modul ini hanya membaca bytes file. Ia tidak
menjalankan binary, bukan disassembler, dan bukan decompiler — tidak ada
instruksi mesin yang diterjemahkan. Hasilnya laporan terstruktur untuk
triage awal soal CTF/lab atau file yang memang boleh dianalisis.
"""
import math
import re
import struct
from collections import Counter

from ..models import Solution
from .forensics import identify, strings

# ---------------------------------------------------------------- pola umum

_SUSPICIOUS = [
    ("flag", re.compile(r"[A-Za-z0-9_]+\{[^}\s]{1,128}\}")),
    ("password/secret", re.compile(
        r"(?i)\b(password|passwd|secret|token|api[_-]?key|private[_-]?key)\b")),
    ("shell", re.compile(r"(/bin/(ba)?sh\b|cmd\.exe|powershell)")),
    ("format-string %n", re.compile(r"%[-+ #0-9.*]*n\b")),
    ("url", re.compile(r"https?://[^\s\"'<>]{4,}")),
]

# Konstanta kripto dikenal: nama -> pola bytes yang dicari.
_CRYPTO_CONSTANTS = [
    ("AES S-box", bytes.fromhex("637c777bf26b6fc53001672bfed7ab76")),
    ("AES inverse S-box", bytes.fromhex("52096ad53036a538bf40a39e81f3d7fb")),
    ("SHA-256 K", bytes.fromhex("428a2f9871374491b5c0fbcfe9b5dba5")),
    ("SHA-256 K (LE)", bytes.fromhex("982f8a4291443771cfb5c0b5a5dbb5e9")),
    ("SHA-256 H0", bytes.fromhex("6a09e667bb67ae853c6ef372a54ff53a")),
    ("MD5 T", bytes.fromhex("d76aa478e8c7b756242070dbc1bdceee")),
    ("MD5 T (LE)", bytes.fromhex("78a46ad756b7c7e8db702024eecebdc1")),
    ("SHA-1 K", bytes.fromhex("5a8279996ed9eba18f1bbcdc")),
    ("TEA delta", bytes.fromhex("9e3779b9")),
    ("TEA delta (LE)", bytes.fromhex("b979379e")),
    ("ChaCha/Salsa constant", b"expand 32-byte k"),
    ("Blowfish P-array", bytes.fromhex("243f6a8885a308d313198a2e03707344")),
    ("CRC32 table", bytes.fromhex("0000000077073096ee0e612c990951ba")),
]


def shannon_entropy(data):
    """Entropi Shannon 0..8 bit/byte; 0 untuk data kosong."""
    if not data:
        return 0.0
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in Counter(data).values())


def _utf16_strings(data, min_len=4):
    pattern = rb"(?:[\x20-\x7e]\x00){%d,}" % min_len
    return [s.decode("utf-16-le") for s in re.findall(pattern, data)]


def find_suspicious_strings(data):
    """String mencurigakan per kategori; dibatasi agar laporan ringkas."""
    found = {}
    for text in strings(data) + _utf16_strings(data):
        for label, regex in _SUSPICIOUS:
            if regex.search(text):
                bucket = found.setdefault(label, [])
                if text not in bucket and len(bucket) < 10:
                    bucket.append(text[:160])
    return found


def find_crypto_constants(data):
    """Konstanta kripto dikenal beserta offset pertamanya."""
    hits = []
    for name, pattern in _CRYPTO_CONSTANTS:
        offset = data.find(pattern)
        if offset >= 0:
            hits.append({"name": name, "offset": offset})
    return hits


def _section_entropy(data, sections):
    out = []
    for sec in sections:
        raw = data[sec["offset"]:sec["offset"] + sec["size"]] \
            if sec["size"] and sec["offset"] < len(data) \
            and sec.get("type") != 8 else b""  # SHT_NOBITS: tanpa isi file
        entropy = round(shannon_entropy(raw), 3)
        out.append({"name": sec["name"], "size": sec["size"],
                    "entropy": entropy,
                    "packed_suspect": bool(sec["size"] >= 256
                                           and entropy > 7.2)})
    return out


# ------------------------------------------------------------------- helper

def _need(data, offset, size, what):
    if offset < 0 or size < 0 or offset + size > len(data):
        raise ValueError(f"file terpotong: {what} di offset {offset} "
                         f"({size} byte) melewati ukuran file {len(data)}")


def _cstr(data, offset):
    if offset < 0 or offset >= len(data):
        return ""
    end = data.find(b"\x00", offset)
    if end < 0:
        end = len(data)
    return data[offset:end].decode("utf-8", errors="replace")


# ---------------------------------------------------------------------- ELF

_ELF_TYPES = {0: "ET_NONE", 1: "ET_REL", 2: "ET_EXEC", 3: "ET_DYN",
              4: "ET_CORE"}
_ELF_MACHINES = {3: "x86", 8: "MIPS", 20: "PowerPC", 21: "PowerPC64",
                 40: "ARM", 62: "x86-64", 183: "AArch64", 243: "RISC-V"}
_PT_TYPES = {0: "PT_NULL", 1: "PT_LOAD", 2: "PT_DYNAMIC", 3: "PT_INTERP",
             4: "PT_NOTE", 6: "PT_PHDR", 7: "PT_TLS",
             0x6474E550: "PT_GNU_EH_FRAME", 0x6474E551: "PT_GNU_STACK",
             0x6474E552: "PT_GNU_RELRO", 0x6474E553: "PT_GNU_PROPERTY"}
_SHT_TYPES = {0: "SHT_NULL", 1: "SHT_PROGBITS", 2: "SHT_SYMTAB",
              3: "SHT_STRTAB", 4: "SHT_RELA", 6: "SHT_DYNAMIC",
              7: "SHT_NOTE", 8: "SHT_NOBITS", 9: "SHT_REL",
              11: "SHT_DYNSYM", 14: "SHT_INIT_ARRAY", 15: "SHT_FINI_ARRAY"}
_DT_TAGS = {0: "DT_NULL", 1: "DT_NEEDED", 5: "DT_STRTAB", 10: "DT_STRSZ",
            14: "DT_SONAME", 15: "DT_RPATH", 24: "DT_BIND_NOW",
            29: "DT_RUNPATH", 30: "DT_FLAGS", 0x6FFFFFFB: "DT_FLAGS_1"}


def parse_elf(data):
    """Parse ELF32/ELF64 (little/big endian) menjadi dict terstruktur."""
    if not data.startswith(b"\x7fELF"):
        raise ValueError("bukan file ELF (magic tidak cocok)")
    _need(data, 0, 16, "e_ident")
    ei_class, ei_data = data[4], data[5]
    if ei_class not in (1, 2):
        raise ValueError(f"kelas ELF tidak dikenal: {ei_class}")
    if ei_data not in (1, 2):
        raise ValueError(f"encoding ELF tidak dikenal: {ei_data}")
    bits = 32 if ei_class == 1 else 64
    en = "<" if ei_data == 1 else ">"
    if bits == 32:
        _need(data, 16, 36, "ELF header")
        (e_type, e_machine, _ver, e_entry, e_phoff, e_shoff, _flags,
         _ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum,
         e_shstrndx) = struct.unpack_from(en + "HHIIIIIHHHHHH", data, 16)
    else:
        _need(data, 16, 48, "ELF header")
        (e_type, e_machine, _ver, e_entry, e_phoff, e_shoff, _flags,
         _ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum,
         e_shstrndx) = struct.unpack_from(en + "HHIQQQIHHHHHH", data, 16)

    # --- section headers (lebih dulu: extended numbering ada di section 0)
    raw_sections = []
    if e_shoff and e_shentsize:
        count = e_shnum
        _need(data, e_shoff, e_shentsize, "section header 0")
        first = _parse_section(data, en, bits, e_shoff)
        if count == 0:
            count = first["size"]  # extended section count
        if e_shstrndx == 0xFFFF:  # SHN_XINDEX
            e_shstrndx = first["link"]
        for i in range(count):
            off = e_shoff + i * e_shentsize
            _need(data, off, e_shentsize, f"section header {i}")
            raw_sections.append(_parse_section(data, en, bits, off))
    shstr = b""
    if 0 <= e_shstrndx < len(raw_sections):
        sec = raw_sections[e_shstrndx]
        shstr = data[sec["offset"]:sec["offset"] + sec["size"]]
    sections = []
    for sec in raw_sections:
        name = _cstr(shstr, sec["name_offset"]) if shstr else ""
        sections.append({**sec, "name": name,
                         "type_name": _SHT_TYPES.get(sec["type"],
                                                     str(sec["type"]))})

    # --- program headers
    segments = []
    phnum = e_phnum
    if phnum == 0xFFFF and raw_sections:  # PN_XNUM di sh_info section 0
        phnum = raw_sections[0]["info"]
    for i in range(phnum):
        off = e_phoff + i * e_phentsize
        _need(data, off, e_phentsize, f"program header {i}")
        if bits == 32:
            (p_type, p_offset, p_vaddr, _paddr, p_filesz, p_memsz,
             p_flags, _align) = struct.unpack_from(en + "IIIIIIII", data, off)
        else:
            (p_type, p_flags, p_offset, p_vaddr, _paddr, p_filesz,
             p_memsz, _align) = struct.unpack_from(en + "IIQQQQQQ", data, off)
        segments.append({"type": p_type,
                         "type_name": _PT_TYPES.get(p_type, hex(p_type)),
                         "offset": p_offset, "vaddr": p_vaddr,
                         "filesz": p_filesz, "memsz": p_memsz,
                         "flags": p_flags})

    interpreter = ""
    for seg in segments:
        if seg["type"] == 3:  # PT_INTERP
            interpreter = _cstr(data, seg["offset"])

    symbols = _elf_symbols(data, en, bits, sections)
    dynamic, needed = _elf_dynamic(data, en, bits, segments, sections)
    mitigations = _elf_mitigations(e_type, segments, dynamic, symbols,
                                   bool(interpreter))
    return {
        "format": "ELF", "bits": bits,
        "endian": "little" if ei_data == 1 else "big",
        "type": _ELF_TYPES.get(e_type, str(e_type)),
        "machine": _ELF_MACHINES.get(e_machine, str(e_machine)),
        "entry": e_entry, "interpreter": interpreter,
        "segments": segments, "sections": sections,
        "symbols": symbols, "dynamic": dynamic, "needed": needed,
        "mitigations": mitigations,
    }


def _parse_section(data, en, bits, off):
    if bits == 32:
        (name, s_type, flags, addr, offset, size, link, info, _align,
         entsize) = struct.unpack_from(en + "IIIIIIIIII", data, off)
    else:
        (name, s_type, flags, addr, offset, size, link, info, _align,
         entsize) = struct.unpack_from(en + "IIQQQQIIQQ", data, off)
    return {"name_offset": name, "type": s_type, "flags": flags,
            "addr": addr, "offset": offset, "size": size, "link": link,
            "info": info, "entsize": entsize}


def _elf_symbols(data, en, bits, sections):
    symbols = []
    for sec in sections:
        if sec["type"] not in (2, 11) or not sec["entsize"]:
            continue
        strtab = b""
        if 0 <= sec["link"] < len(sections):
            linked = sections[sec["link"]]
            strtab = data[linked["offset"]:linked["offset"] + linked["size"]]
        count = sec["size"] // sec["entsize"]
        for i in range(min(count, 20000)):
            off = sec["offset"] + i * sec["entsize"]
            if off + sec["entsize"] > len(data):
                break
            if bits == 32:
                st_name, st_value, st_size, st_info, _other, st_shndx = \
                    struct.unpack_from(en + "IIIBBH", data, off)
            else:
                st_name, st_info, _other, st_shndx, st_value, st_size = \
                    struct.unpack_from(en + "IBBHQQ", data, off)
            name = _cstr(strtab, st_name) if strtab else ""
            if name:
                symbols.append({"name": name, "value": st_value,
                                "size": st_size, "info": st_info,
                                "shndx": st_shndx,
                                "table": sec["name"] or sec["type_name"]})
    return symbols


def _vaddr_to_offset(segments, vaddr):
    for seg in segments:
        if seg["type"] == 1 and seg["vaddr"] <= vaddr < \
                seg["vaddr"] + seg["filesz"]:
            return seg["offset"] + (vaddr - seg["vaddr"])
    return None


def _elf_dynamic(data, en, bits, segments, sections):
    dynamic, needed = [], []
    dyn_seg = next((s for s in segments if s["type"] == 2), None)
    if dyn_seg is None:
        return dynamic, needed
    entsize = 8 if bits == 32 else 16
    fmt = en + ("iI" if bits == 32 else "qQ")
    entries = []
    for i in range(dyn_seg["filesz"] // entsize):
        off = dyn_seg["offset"] + i * entsize
        if off + entsize > len(data):
            break
        tag, val = struct.unpack_from(fmt, data, off)
        entries.append((tag, val))
        dynamic.append({"tag": _DT_TAGS.get(tag, hex(tag & 0xFFFFFFFF)),
                        "value": val})
        if tag == 0:
            break
    strtab_off = None
    for tag, val in entries:
        if tag == 5:  # DT_STRTAB
            strtab_off = _vaddr_to_offset(segments, val)
    if strtab_off is None:  # fallback: section .dynstr
        for sec in sections:
            if sec["name"] == ".dynstr":
                strtab_off = sec["offset"]
                break
    if strtab_off is not None:
        for tag, val in entries:
            if tag == 1:  # DT_NEEDED
                name = _cstr(data, strtab_off + val)
                if name:
                    needed.append(name)
    return dynamic, needed


def _elf_mitigations(e_type, segments, dynamic, symbols, has_interp):
    gnu_stack = next((s for s in segments if s["type"] == 0x6474E551), None)
    nx = None if gnu_stack is None else not (gnu_stack["flags"] & 1)
    has_relro = any(s["type"] == 0x6474E552 for s in segments)
    bind_now = any(
        d["tag"] == "DT_BIND_NOW"
        or (d["tag"] == "DT_FLAGS" and d["value"] & 0x8)
        or (d["tag"] == "DT_FLAGS_1" and d["value"] & 0x1)
        for d in dynamic)
    relro = "full" if has_relro and bind_now else \
        "partial" if has_relro else "none"
    names = {s["name"] for s in symbols}
    return {
        "nx": nx,
        "pie": bool(e_type == 3 and has_interp),
        "shared_library": bool(e_type == 3 and not has_interp),
        "relro": relro,
        "canary": "__stack_chk_fail" in names,
        "fortify_symbols": sum(1 for n in names if n.endswith("_chk")),
    }


# ----------------------------------------------------------------------- PE

_PE_MACHINES = {0x14C: "x86", 0x8664: "x86-64", 0x1C0: "ARM",
                0xAA64: "AArch64", 0x200: "IA64"}
_DLL_CHARACTERISTICS = [
    (0x0020, "high_entropy_va"), (0x0040, "aslr_dynamic_base"),
    (0x0080, "force_integrity"), (0x0100, "nx_compat"),
    (0x0400, "no_seh"), (0x4000, "guard_cf"),
]


def parse_pe(data):
    """Parse PE32/PE32+ dasar: header, sections, import DLL, mitigasi."""
    if not data.startswith(b"MZ"):
        raise ValueError("bukan file PE (magic MZ tidak cocok)")
    _need(data, 0x3C, 4, "e_lfanew")
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    _need(data, pe_off, 24, "PE header")
    if data[pe_off:pe_off + 4] != b"PE\x00\x00":
        raise ValueError("signature PE tidak ditemukan")
    (machine, num_sections, timestamp, _symtab, _nsyms, opt_size,
     characteristics) = struct.unpack_from("<HHIIIHH", data, pe_off + 4)
    opt_off = pe_off + 24
    _need(data, opt_off, opt_size, "optional header")
    magic = struct.unpack_from("<H", data, opt_off)[0] if opt_size >= 2 else 0
    if magic not in (0x10B, 0x20B):
        raise ValueError(f"magic optional header tidak dikenal: {magic:#x}")
    bits = 32 if magic == 0x10B else 64
    entry_rva = struct.unpack_from("<I", data, opt_off + 16)[0]
    image_base = struct.unpack_from(
        "<I" if bits == 32 else "<Q", data,
        opt_off + (28 if bits == 32 else 24))[0]
    subsystem = struct.unpack_from("<H", data, opt_off + 68)[0] \
        if opt_size >= 70 else 0
    dll_chars = struct.unpack_from("<H", data, opt_off + 70)[0] \
        if opt_size >= 72 else 0
    num_dirs = struct.unpack_from("<I", data, opt_off + (92 if bits == 32
                                                        else 108))[0] \
        if opt_size >= (96 if bits == 32 else 112) else 0
    dirs_off = opt_off + (96 if bits == 32 else 112)
    directories = []
    for i in range(min(num_dirs, 16)):
        off = dirs_off + i * 8
        if off + 8 > opt_off + opt_size:
            break
        rva, size = struct.unpack_from("<II", data, off)
        directories.append({"rva": rva, "size": size})

    sections = []
    sec_off = opt_off + opt_size
    for i in range(num_sections):
        off = sec_off + i * 40
        _need(data, off, 40, f"section header {i}")
        name = data[off:off + 8].split(b"\x00")[0].decode(
            "utf-8", errors="replace")
        vsize, vaddr, raw_size, raw_ptr = struct.unpack_from(
            "<IIII", data, off + 8)
        sec_chars = struct.unpack_from("<I", data, off + 36)[0]
        sections.append({"name": name, "vsize": vsize, "addr": vaddr,
                         "offset": raw_ptr, "size": raw_size,
                         "characteristics": sec_chars})

    imports = _pe_imports(data, sections, directories)
    mitigations = {label: bool(dll_chars & bit)
                   for bit, label in _DLL_CHARACTERISTICS}
    return {
        "format": "PE", "bits": bits,
        "machine": _PE_MACHINES.get(machine, hex(machine)),
        "timestamp": timestamp, "characteristics": characteristics,
        "entry_rva": entry_rva, "image_base": image_base,
        "subsystem": subsystem, "sections": sections,
        "imports": imports, "mitigations": mitigations,
    }


def _rva_to_offset(sections, rva):
    for sec in sections:
        span = max(sec["vsize"], sec["size"])
        if sec["addr"] <= rva < sec["addr"] + span:
            return sec["offset"] + (rva - sec["addr"])
    return rva if rva < 0x1000 else None  # header terpetakan apa adanya


def _pe_imports(data, sections, directories):
    imports = []
    if len(directories) <= 1 or not directories[1]["rva"]:
        return imports
    off = _rva_to_offset(sections, directories[1]["rva"])
    if off is None:
        return imports
    for i in range(256):
        desc = off + i * 20
        if desc + 20 > len(data):
            break
        oft, _ts, _fwd, name_rva, ft = struct.unpack_from("<IIIII", data, desc)
        if not any((oft, name_rva, ft)):
            break
        name_off = _rva_to_offset(sections, name_rva)
        dll = _cstr(data, name_off) if name_off is not None else ""
        functions = _pe_import_functions(data, sections, oft or ft)
        if dll:
            imports.append({"dll": dll, "functions": functions})
    return imports


def _pe_import_functions(data, sections, thunk_rva, cap=64):
    functions = []
    if not thunk_rva:
        return functions
    off = _rva_to_offset(sections, thunk_rva)
    if off is None:
        return functions
    # Ukuran thunk ditebak dari nilai: coba 8 byte, fallback 4 di pemanggil
    # tidak perlu — PE32+ umum; untuk PE32 nilai 4-byte terbaca juga karena
    # separuh atasnya nol pada file wajar, tapi langkahnya harus benar.
    # Deteksi sederhana: bila qword kedua nol dan dword kedua bukan nol,
    # anggap PE32.
    step = 8
    if off + 16 <= len(data):
        first_q, second_q = struct.unpack_from("<QQ", data, off)
        if first_q and first_q < 0x100000000 and second_q >= 0x100000000:
            step = 4
    for i in range(cap):
        pos = off + i * step
        if pos + step > len(data):
            break
        value = int.from_bytes(data[pos:pos + step], "little")
        if value == 0:
            break
        ordinal_bit = 1 << (step * 8 - 1)
        if value & ordinal_bit:
            functions.append(f"ordinal#{value & 0xFFFF}")
            continue
        name_off = _rva_to_offset(sections, value & 0x7FFFFFFF)
        if name_off is not None and name_off + 2 <= len(data):
            name = _cstr(data, name_off + 2)  # lewati hint 2 byte
            if name:
                functions.append(name)
    return functions


# ------------------------------------------------------------------ laporan

def analyze_bytes(data):
    """Laporan statis terstruktur untuk bytes ELF/PE (atau format lain)."""
    report = {"size": len(data), "kind": identify(data),
              "entropy": round(shannon_entropy(data), 3),
              "suspicious_strings": find_suspicious_strings(data),
              "crypto_constants": find_crypto_constants(data)}
    if data.startswith(b"\x7fELF"):
        parsed = parse_elf(data)
    elif data.startswith(b"MZ"):
        parsed = parse_pe(data)
    else:
        report["format"] = "unknown"
        return report
    report.update(parsed)
    report["section_entropy"] = _section_entropy(data, parsed["sections"])
    report["packed_suspects"] = [s["name"] for s in report["section_entropy"]
                                 if s["packed_suspect"]]
    return report


def analyze_file(path):
    with open(path, "rb") as fh:
        return analyze_bytes(fh.read())


def format_report(report):
    lines = [f"Format: {report.get('format', 'unknown')} "
             f"({report['kind']}, {report['size']} byte, "
             f"entropi {report['entropy']})"]
    if report.get("format") == "ELF":
        lines.append(f"ELF{report['bits']} {report['endian']} "
                     f"{report['machine']} {report['type']} "
                     f"entry={report['entry']:#x}")
        if report["interpreter"]:
            lines.append(f"Interpreter: {report['interpreter']}")
        if report["needed"]:
            lines.append("DT_NEEDED: " + ", ".join(report["needed"]))
        m = report["mitigations"]
        lines.append(
            f"Mitigasi: NX={m['nx']} PIE={m['pie']} RELRO={m['relro']} "
            f"canary={m['canary']} fortify_chk={m['fortify_symbols']}")
        lines.append(f"Simbol: {len(report['symbols'])}")
    elif report.get("format") == "PE":
        lines.append(f"PE{report['bits']} {report['machine']} "
                     f"entry_rva={report['entry_rva']:#x} "
                     f"image_base={report['image_base']:#x} "
                     f"subsystem={report['subsystem']}")
        for imp in report["imports"]:
            funcs = ", ".join(imp["functions"][:8])
            lines.append(f"Import: {imp['dll']}"
                         + (f" ({funcs})" if funcs else ""))
        m = report["mitigations"]
        lines.append("Mitigasi: " + " ".join(
            f"{k}={v}" for k, v in m.items()))
    for sec in report.get("section_entropy", []):
        mark = "  <-- packed suspect" if sec["packed_suspect"] else ""
        lines.append(f"Section {sec['name'] or '(tanpa nama)'}: "
                     f"{sec['size']} byte, entropi {sec['entropy']}{mark}")
    for label, values in report["suspicious_strings"].items():
        for value in values[:5]:
            lines.append(f"String [{label}]: {value}")
    for hit in report["crypto_constants"]:
        lines.append(f"Konstanta kripto: {hit['name']} @ {hit['offset']:#x}")
    lines.append("Catatan: analisis statis saja, binary tidak dijalankan; "
                 "ini bukan disassembler/decompiler.")
    return "\n".join(lines)


def as_solution(path):
    """Bungkus laporan reverse sebagai Solution untuk pelaporan ringkas."""
    report = analyze_file(path)
    flags = report["suspicious_strings"].get("flag", [])
    answer = flags[0] if flags else format_report(report).splitlines()[0]
    return Solution("reverse static", answer,
                    "parser ELF/PE + pola string/konstanta/entropi",
                    10.0 if flags else 5.0, bool(flags),
                    "flag pattern di strings" if flags else "")
