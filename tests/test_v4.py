import base64
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx.coordinator import solve
from chx.models import Solution
from chx.solvers import cipher, programming
from chx.verification import audit_result
from chx.models import Challenge, Result

EN = ("The library opens early in the morning and students arrive with "
      "notebooks under their arms. Some read history while others "
      "solve problems about numbers and shapes. The teacher walks "
      "between the tables and answers questions with patience. ")


def vig(text, key):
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


class TestVerificationEngine(unittest.TestCase):
    def test_flag_pattern_alone_never_verified(self):
        sol = Solution("fake", "flag{totally_wrong}", "pola saja", 50,
                       True, "flag pattern")
        result = audit_result(Result(Challenge("x"), [sol]))
        self.assertFalse(result.solutions[0].verified)
        self.assertEqual(result.solutions[0].status, "solved-unverified")

    def test_wrong_flag_format_valid_not_verified(self):
        # Flag format valid hasil pencarian shift: bukan bukti.
        enc = "".join(
            chr((ord(c) - 97 + 5) % 26 + 97) if c.islower() else c
            for c in "flag{decoy_answer}")
        result = solve(enc)
        for sol in result.solutions:
            if sol.answer == "flag{decoy_answer}":
                self.assertFalse(sol.verified)

    def test_exact_decode_chain_verified(self):
        enc = base64.b64encode(b"flag{exact_chain}").decode()
        result = solve(enc)
        self.assertTrue(result.best.verified)
        self.assertEqual(result.best.proof, "exact-decode-chain")
        self.assertEqual(result.best.status, "solved-verified")

    def test_only_top_may_be_verified(self):
        good = Solution("a", "flag{right}", "", 30)
        good.mark_verified("exact-decode-chain", "rantai eksak")
        alt = Solution("b", "flag{wrong}", "", 20)
        alt.mark_verified("exact-decode-chain", "rantai eksak")
        result = audit_result(Result(Challenge("x"), [good, alt]))
        verified = [s for s in result.solutions if s.verified]
        self.assertEqual(len(verified), 1)
        self.assertEqual(verified[0].answer, "flag{right}")

    # Rekonstruksi 4 false positive V3: tidak boleh verified semu.
    def test_v3_false_positive_vigenere_longkey(self):
        result = solve(vig(EN, "abcdefghijklmnop"))
        self.assertFalse(any(s.verified for s in result.solutions))

    def test_v3_false_positive_xor_longkey(self):
        key = b"seventeenbytekey!"
        plain = (EN * 2).encode()
        enc = bytes(b ^ key[i % len(key)] for i, b in enumerate(plain))
        result = solve(enc.hex())
        self.assertFalse(any(
            s.verified and "library" not in s.answer
            for s in result.solutions))

    def test_v3_false_positive_combo_b64_vigenere(self):
        enc = base64.b64encode(vig(EN, "harbor").encode()).decode()
        result = solve(enc)
        self.assertFalse(any(
            s.verified and "library" not in s.answer
            for s in result.solutions))

    def test_v3_false_positive_combo_caesar_hex_xor(self):
        key = b"key"
        plain = b"flag{combo_case}"
        hexed = bytes(b ^ key[i % 3]
                      for i, b in enumerate(plain)).hex()
        enc = "".join(
            chr((ord(c) - 97 + 5) % 26 + 97) if c.islower() else c
            for c in hexed)
        result = solve(enc)
        self.assertFalse(any(
            s.verified and s.answer != "flag{combo_case}"
            for s in result.solutions))


class TestV4Engines(unittest.TestCase):
    def test_vigenere_key18_long_text(self):
        plain = EN * 3
        sols = cipher.solve_vigenere_crack(
            vig(plain, "qwertyuiopasdfghjk"))
        self.assertTrue(sols[0].answer.startswith("The library"))
        self.assertFalse(sols[0].verified)

    def test_xor_key24(self):
        key = b"twentyfourbytekeyvalue!!"
        plain = (EN * 3).encode()
        enc = bytes(b ^ key[i % len(key)] for i, b in enumerate(plain))
        sols = cipher.solve_xor_repeating(enc.hex())
        self.assertTrue(sols[0].answer.startswith("The library"))
        self.assertFalse(sols[0].verified)

    def test_xor_binary_classify(self):
        kind, _score = cipher.classify_plain_bytes(
            b"\x89PNG\r\n\x1a\n" + bytes(200))
        self.assertEqual(kind, "binary")
        kind, _score = cipher.classify_plain_bytes(b'{"a": 1}')
        self.assertEqual(kind, "structured")

    def test_sequence_new_patterns(self):
        self.assertEqual(
            programming.solve_sequence([1, 1, 2, 4, 7, 13])[0].answer,
            "24")
        self.assertEqual(
            programming.solve_sequence([2, 6, 24, 120])[0].answer,
            "720")
        sols = programming.solve_sequence([2, 5, 8, 11])
        self.assertFalse(sols[0].verified)
        self.assertEqual(sols[0].status, "solved-unverified")


if __name__ == "__main__":
    unittest.main()
