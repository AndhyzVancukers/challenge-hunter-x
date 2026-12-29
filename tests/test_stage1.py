import base64
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx.coordinator import solve
from chx.solvers import cipher, crypto
from chx.store import Store


class TestStage1(unittest.TestCase):
    def test_caesar(self):
        # "hello world" shifted by 3
        result = solve("khoor zruog")
        self.assertIn("hello world", [s.answer for s in result.solutions])

    def test_base64_flag(self):
        enc = base64.b64encode(b"flag{base64_works}").decode()
        result = solve(enc)
        self.assertTrue(result.best.verified)
        self.assertEqual(result.best.answer, "flag{base64_works}")

    def test_morse(self):
        result = solve(".... . .-.. .-.. ---")
        self.assertEqual(result.best.answer, "HELLO")

    def test_xor_single(self):
        plain = b"flag{xor_test}"
        enc = bytes(b ^ 0x42 for b in plain).hex()
        result = solve(enc)
        self.assertIn("flag{xor_test}", [s.answer for s in result.solutions])

    def test_rsa_small(self):
        p, q, e = 61, 53, 17
        n = p * q
        m = int.from_bytes(b"A", "big")
        c = pow(m, e, n)
        sols = crypto.solve_rsa(n, e, c)
        self.assertTrue(any(s.answer == "A" and s.verified for s in sols))

    def test_quadratic(self):
        result = solve("1x^2 -5x +6 = 0")
        self.assertIn("3.0", result.best.answer)
        self.assertTrue(result.best.verified)

    def test_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            with Store(os.path.join(tmp, "t.db")) as store:
                enc = base64.b64encode(b"flag{stored}").decode()
                solve(enc, store=store)
                self.assertEqual(len(store.history()), 1)


if __name__ == "__main__":
    unittest.main()
