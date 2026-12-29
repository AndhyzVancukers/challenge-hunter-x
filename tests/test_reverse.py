import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx.solvers import reverse

BASE = 0x400000


def build_elf64():
    """ELF64 sintetis: PIE, NX, RELRO full, canary, DT_NEEDED, packed."""
    interp = b"/lib64/ld-linux-x86-64.so.2\x00"
    text = (b"\x55\x48\x89\xe5" + bytes.fromhex(
        "637c777bf26b6fc53001672bfed7ab76")  # AES S-box
        + bytes.fromhex("428a2f9871374491b5c0fbcfe9b5dba5")  # SHA-256 K
        + b"flag{reverse_ok}\x00/bin/sh\x00password\x00%n\x00")
    packed = bytes(range(256)) * 4
    dynstr = b"\x00libc.so.6\x00__stack_chk_fail\x00main\x00"
    name_libc = 1
    name_canary = dynstr.index(b"__stack_chk_fail")
    name_main = dynstr.index(b"main")
    shstr = b"\x00.text\x00.packed\x00.dynsym\x00.dynstr\x00.dynamic\x00.shstrtab\x00"

    ehsize, phentsize, phnum = 64, 56, 5
    off = ehsize + phentsize * phnum
    interp_off = off; off += len(interp)
    text_off = off; off += len(text)
    packed_off = off; off += len(packed)
    dynstr_off = off; off += len(dynstr)
    # dynsym: null + canary + main
    dynsym = b"\x00" * 24
    dynsym += struct.pack("<IBBHQQ", name_canary, 0x12, 0, 0, 0, 0)
    dynsym += struct.pack("<IBBHQQ", name_main, 0x12, 0, 1,
                          BASE + text_off, 16)
    dynsym_off = off; off += len(dynsym)
    dynamic = b"".join(struct.pack("<qQ", tag, val) for tag, val in [
        (1, name_libc),                 # DT_NEEDED libc.so.6
        (5, BASE + dynstr_off),         # DT_STRTAB
        (10, len(dynstr)),              # DT_STRSZ
        (30, 0x8),                      # DT_FLAGS BIND_NOW
        (0, 0),
    ])
    dynamic_off = off; off += len(dynamic)
    shstr_off = off; off += len(shstr)
    shoff = off
    shnum, shstrndx = 7, 6

    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + b"\x00" * 8
    header = ident + struct.pack(
        "<HHIQQQIHHHHHH", 3, 62, 1, BASE + text_off, ehsize, shoff, 0,
        ehsize, phentsize, phnum, 64, shnum, shstrndx)

    def phdr(p_type, flags, offset, filesz):
        return struct.pack("<IIQQQQQQ", p_type, flags, offset,
                           BASE + offset, BASE + offset, filesz, filesz, 0x1000)

    phdrs = b"".join([
        phdr(1, 5, 0, shoff),                    # PT_LOAD R+X
        phdr(3, 4, interp_off, len(interp)),     # PT_INTERP
        phdr(2, 6, dynamic_off, len(dynamic)),   # PT_DYNAMIC
        phdr(0x6474E551, 6, 0, 0),               # PT_GNU_STACK RW (NX)
        phdr(0x6474E552, 4, dynamic_off, len(dynamic)),  # PT_GNU_RELRO
    ])

    def shdr(name, s_type, flags, offset, size, link=0, info=0, entsize=0):
        return struct.pack("<IIQQQQIIQQ", shstr.index(name) if name else 0,
                           s_type, flags, BASE + offset if offset else 0,
                           offset, size, link, info, 8, entsize)

    sections = b"".join([
        b"\x00" * 64,
        shdr(b".text", 1, 6, text_off, len(text)),
        shdr(b".packed", 1, 2, packed_off, len(packed)),
        shdr(b".dynsym", 11, 2, dynsym_off, len(dynsym), link=4, info=1,
             entsize=24),
        shdr(b".dynstr", 3, 2, dynstr_off, len(dynstr)),
        shdr(b".dynamic", 6, 3, dynamic_off, len(dynamic), link=4,
             entsize=16),
        shdr(b".shstrtab", 3, 0, shstr_off, len(shstr)),
    ])
    return header + phdrs + interp + text + packed + dynstr + dynsym \
        + dynamic + shstr + sections


def build_pe64():
    """PE32+ sintetis: ASLR+NX, import KERNEL32.dll!ExitProcess."""
    pe_off = 64
    opt_size = 240
    num_sections = 2
    headers_size = pe_off + 4 + 20 + opt_size + num_sections * 40
    text_rva, text_off, text_size = 0x1000, 0x200, 0x200
    rdata_rva, rdata_off, rdata_size = 0x2000, 0x400, 0x200

    # .rdata: import descriptor, null descriptor, nama DLL, thunk, nama func
    dll_name = b"KERNEL32.dll\x00"
    func_name = b"\x00\x00ExitProcess\x00"
    desc_off = 0
    dll_off = 40
    thunk_off = dll_off + len(dll_name)
    thunk_off += thunk_off % 8
    func_off = thunk_off + 16
    rdata = bytearray(rdata_size)
    rdata[dll_off:dll_off + len(dll_name)] = dll_name
    rdata[func_off:func_off + len(func_name)] = func_name
    struct.pack_into("<Q", rdata, thunk_off, rdata_rva + func_off)
    struct.pack_into("<IIIII", rdata, desc_off, rdata_rva + thunk_off, 0, 0,
                     rdata_rva + dll_off, rdata_rva + thunk_off)

    dos = bytearray(pe_off)
    dos[0:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, pe_off)
    coff = struct.pack("<HHIIIHH", 0x8664, num_sections, 0, 0, 0, opt_size,
                       0x0022)
    opt = bytearray(opt_size)
    struct.pack_into("<H", opt, 0, 0x20B)
    struct.pack_into("<I", opt, 16, text_rva)          # entry RVA
    struct.pack_into("<Q", opt, 24, 0x140000000)       # image base
    struct.pack_into("<H", opt, 68, 3)                 # subsystem console
    struct.pack_into("<H", opt, 70, 0x0040 | 0x0100)   # ASLR + NX
    struct.pack_into("<I", opt, 108, 16)               # num directories
    struct.pack_into("<II", opt, 112 + 8, rdata_rva, 40)  # import dir

    def section(name, vsize, vaddr, raw_size, raw_ptr, chars):
        return struct.pack("<8sIIIIIIHHI", name.ljust(8, b"\x00"), vsize,
                           vaddr, raw_size, raw_ptr, 0, 0, 0, 0, chars)

    sections = section(b".text", text_size, text_rva, text_size, text_off,
                       0x60000020) \
        + section(b".rdata", rdata_size, rdata_rva, rdata_size, rdata_off,
                  0x40000040)
    blob = bytearray(rdata_off + rdata_size)
    blob[0:pe_off] = dos
    blob[pe_off:pe_off + 4] = b"PE\x00\x00"
    blob[pe_off + 4:pe_off + 24] = coff
    blob[pe_off + 24:pe_off + 24 + opt_size] = opt
    blob[pe_off + 24 + opt_size:headers_size] = sections
    blob[text_off:text_off + 4] = b"\x55\x48\x89\xe5"
    blob[rdata_off:rdata_off + rdata_size] = rdata
    return bytes(blob)


class TestReverseElf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build_elf64()
        cls.report = reverse.analyze_bytes(cls.data)

    def test_header_sections_segments(self):
        r = self.report
        self.assertEqual((r["format"], r["bits"], r["machine"]),
                         ("ELF", 64, "x86-64"))
        self.assertEqual(r["type"], "ET_DYN")
        self.assertEqual(r["interpreter"], "/lib64/ld-linux-x86-64.so.2")
        names = [s["name"] for s in r["sections"]]
        self.assertIn(".text", names)
        self.assertIn(".dynsym", names)
        types = [s["type_name"] for s in r["segments"]]
        self.assertIn("PT_GNU_STACK", types)

    def test_symbols_needed_mitigations(self):
        r = self.report
        self.assertEqual(r["needed"], ["libc.so.6"])
        self.assertIn("__stack_chk_fail",
                      [s["name"] for s in r["symbols"]])
        m = r["mitigations"]
        self.assertTrue(m["nx"])
        self.assertTrue(m["pie"])
        self.assertEqual(m["relro"], "full")
        self.assertTrue(m["canary"])

    def test_patterns_and_entropy(self):
        r = self.report
        self.assertIn("flag{reverse_ok}",
                      r["suspicious_strings"].get("flag", []))
        self.assertTrue(r["suspicious_strings"].get("shell"))
        consts = [c["name"] for c in r["crypto_constants"]]
        self.assertIn("AES S-box", consts)
        self.assertIn("SHA-256 K", consts)
        self.assertIn(".packed", r["packed_suspects"])
        text_sec = next(s for s in r["section_entropy"]
                        if s["name"] == ".text")
        self.assertFalse(text_sec["packed_suspect"])

    def test_elf32_minimal(self):
        ident = b"\x7fELF" + bytes([1, 1, 1, 0]) + b"\x00" * 8
        data = ident + struct.pack("<HHIIIIIHHHHHH", 2, 3, 1, 0x8048000,
                                   0, 0, 0, 52, 0, 0, 0, 0, 0)
        parsed = reverse.parse_elf(data)
        self.assertEqual((parsed["bits"], parsed["machine"],
                          parsed["entry"]), (32, "x86", 0x8048000))
        self.assertEqual(parsed["mitigations"]["relro"], "none")

    def test_malformed(self):
        with self.assertRaises(ValueError):
            reverse.parse_elf(b"NOPE" + b"\x00" * 60)
        with self.assertRaises(ValueError):
            reverse.parse_elf(b"\x7fELF\x02\x01")
        with self.assertRaises(ValueError):
            reverse.parse_pe(b"MZ" + b"\x00" * 10)


class TestReversePe(unittest.TestCase):
    def test_pe64(self):
        report = reverse.analyze_bytes(build_pe64())
        self.assertEqual((report["format"], report["bits"],
                          report["machine"]), ("PE", 64, "x86-64"))
        self.assertEqual([s["name"] for s in report["sections"]],
                         [".text", ".rdata"])
        self.assertEqual(report["imports"][0]["dll"], "KERNEL32.dll")
        self.assertIn("ExitProcess", report["imports"][0]["functions"])
        self.assertTrue(report["mitigations"]["aslr_dynamic_base"])
        self.assertTrue(report["mitigations"]["nx_compat"])
        self.assertFalse(report["mitigations"]["guard_cf"])


class TestReverseMisc(unittest.TestCase):
    def test_entropy(self):
        self.assertEqual(reverse.shannon_entropy(b""), 0.0)
        self.assertEqual(reverse.shannon_entropy(b"\x00" * 100), 0.0)
        self.assertAlmostEqual(
            reverse.shannon_entropy(bytes(range(256))), 8.0)

    def test_unknown_format_report(self):
        report = reverse.analyze_bytes(b"hello flag{plain_text}")
        self.assertEqual(report["format"], "unknown")
        self.assertTrue(any("flag{plain_text}" in s for s in
                            report["suspicious_strings"]["flag"]))

    def test_system_binary_static_read(self):
        path = "/bin/true"
        if not os.path.exists(path):
            self.skipTest("/bin/true tidak ada")
        report = reverse.analyze_file(path)  # baca statis, tidak dijalankan
        self.assertEqual(report["format"], "ELF")
        self.assertIn("Mitigasi:", reverse.format_report(report))


if __name__ == "__main__":
    unittest.main()
