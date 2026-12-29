"""Tes V4.2: Proof Engine struktural, XOR biner, Vigenere deadline,
deret campuran. Flag salah format valid tidak boleh verified."""
import io
import json
import struct
import unittest
import zipfile
import zlib

from chx.coordinator import solve
from chx.proof import structural_proof, validate_json, validate_png
from chx.solvers.cipher import (solve_vigenere_crack, solve_xor_repeating,
                                solve_xor_single)
from chx.solvers.programming import solve_sequence


def make_png():
    def chunk(ctype, body):
        return (struct.pack(">I", len(body)) + ctype + body
                + struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def make_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("flag.txt", "flag{zip_crc_proof}")
    return buf.getvalue()


def xor(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


class TestProofEngine(unittest.TestCase):
    def test_png_crc_sah(self):
        ok, _ = validate_png(make_png())
        self.assertTrue(ok)
        proof, _ = structural_proof(make_png())
        self.assertEqual(proof, "structural-checksum")

    def test_png_rusak_tidak_verified(self):
        bad = bytearray(make_png())
        bad[20] ^= 0xFF
        ok, _ = validate_png(bytes(bad))
        self.assertFalse(ok)
        self.assertEqual(structural_proof(bytes(bad))[0], "")

    def test_zip_crc_sah_dan_rusak(self):
        self.assertEqual(structural_proof(make_zip())[0],
                         "structural-checksum")
        bad = bytearray(make_zip())
        bad[40] ^= 0xFF
        self.assertEqual(structural_proof(bytes(bad))[0], "")

    def test_json_format_bukan_bukti(self):
        data = json.dumps({"flag": "flag{json}", "n": 3}).encode()
        ok, _, _ = validate_json(data)
        self.assertTrue(ok)
        self.assertEqual(structural_proof(data)[0], "")

    def test_flag_salah_format_valid_tidak_verified(self):
        # Caesar dari teks biasa yang kebetulan berbentuk flag{...}:
        # pencarian shift tidak boleh menghasilkan verified.
        result = solve("iodj{vrphwklqj}")
        self.assertFalse(any(s.verified for s in result.solutions))


class TestXorStructural(unittest.TestCase):
    def test_xor_png_repeating_verified_crc(self):
        ct = xor(make_png(), b"s3cr3tkey!")
        sols = solve_xor_repeating(ct)
        self.assertTrue(sols and sols[0].verified)
        self.assertEqual(sols[0].proof, "structural-checksum")

    def test_xor_zip_repeating_verified_crc(self):
        ct = xor(make_zip(), b"zipkey42")
        sols = solve_xor_repeating(ct)
        self.assertTrue(sols and sols[0].verified)
        self.assertEqual(sols[0].proof, "structural-checksum")

    def test_xor_single_png_verified(self):
        ct = xor(make_png(), b"\x5a")
        sols = solve_xor_single(ct)
        self.assertTrue(sols and sols[0].verified)

    def test_xor_json_unverified_tetapi_ketemu(self):
        plain = json.dumps({
            "user": "andhy", "flag": "flag{json_ok}", "score": 12345,
            "challenge": "structured data xor test with enough bytes",
            "items": ["alpha", "beta", "gamma", "delta"],
            "active": True, "level": 42}).encode()
        sols = solve_xor_repeating(xor(plain, b"jsonkey"))
        self.assertTrue(sols)
        self.assertIn("flag{json_ok}", sols[0].answer)
        self.assertFalse(sols[0].verified)


class TestVigenereDeadline(unittest.TestCase):
    def test_deadline_dihormati(self):
        import time
        text = ("the quick brown fox jumps over the lazy dog and then "
                "runs through the green forest near the river bank ") * 6
        key = "kuncirahasia"
        ct = []
        ki = 0
        for c in text:
            if c.isalpha():
                ct.append(chr((ord(c) - 97 + ord(key[ki % len(key)]) - 97)
                              % 26 + 97))
                ki += 1
            else:
                ct.append(c)
        start = time.monotonic()
        sols = solve_vigenere_crack("".join(ct), deadline_s=0.5)
        self.assertLess(time.monotonic() - start, 20)
        self.assertTrue(sols)


class TestSequenceV42(unittest.TestCase):
    def top(self, seq):
        sols = solve_sequence(seq)
        self.assertTrue(sols)
        self.assertFalse(any(s.verified for s in sols))
        return sols

    def test_power_offset(self):
        sols = self.top([2, 5, 10, 17, 26, 37])  # n^2+1
        self.assertIn("50", [s.answer for s in sols])

    def test_exponential_linear(self):
        sols = self.top([1, 5, 10, 17, 28, 47])  # 2^n + 3n, n=0..
        self.assertIn("82", [s.answer for s in sols])

    def test_recurrence_order3(self):
        seq = [1, 2, 3]
        for _ in range(6):
            seq.append(2 * seq[-1] - seq[-2] + seq[-3])
        sols = self.top(seq)
        expected = 2 * seq[-1] - seq[-2] + seq[-3]
        self.assertIn(str(expected), [s.answer for s in sols])


if __name__ == "__main__":
    unittest.main()
