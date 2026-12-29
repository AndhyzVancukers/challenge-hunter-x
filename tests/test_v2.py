import base64
import os
import sys
import time
import unittest
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx.coordinator import solve
from chx.solvers import cipher, crypto
from chx.solvers.programming import solve_sequence


def _caesar(text, shift):
    out = []
    for c in text:
        if c.isalpha():
            base = ord("A") if c.isupper() else ord("a")
            out.append(chr((ord(c) - base + shift) % 26 + base))
        else:
            out.append(c)
    return "".join(out)


def _vigenere(text, key):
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


PLAIN = ("the quick brown fox jumps over the lazy dog while the hunter "
         "watches the river and waits for the secret signal to appear "
         "at dawn near the old stone bridge and the flag is hidden "
         "under the third stone from the water")


class TestHastadExactRoot(unittest.TestCase):
    def test_integer_nth_root_floor(self):
        for x, n in [(10**187 + 12345, 3), (2**300, 5), (10**50, 2),
                     (0, 3), (1, 7), (999**4, 4)]:
            r = crypto.integer_nth_root(x, n)
            self.assertLessEqual(r**n, x)
            self.assertLess(x, (r + 1)**n)

    def test_hastad_flag_size_regression(self):
        # m^3 ratusan digit: jalur float lama kehilangan presisi di sini.
        flag = "flag{hastad_big_regression_test_0123456789abcdef}"
        m = int.from_bytes(flag.encode(), "big")
        self.assertGreater(len(str(m**3)), 300)
        # Modulus prima besar hasil kali dua prima Mersenne-ish terverifikasi
        # sederhana: pakai prima dari generator benchmark tidak; pakai
        # bilangan prima kecil yang diketahui dikali prima besar berbeda.
        primes = [2**521 - 1, 2**607 - 1, 2**1279 - 1]
        pairs = [(p, pow(m, 3, p)) for p in primes]
        sols = crypto.hastad_broadcast(pairs, 3)
        self.assertTrue(sols[0].verified)
        self.assertEqual(sols[0].answer, flag)

    def test_hastad_non_coprime_honest_failure(self):
        pairs = [(15, 8), (21, 8), (35, 8)]
        sols = crypto.hastad_broadcast(pairs, 3)
        self.assertFalse(sols[0].verified)
        self.assertIn("tidak coprime", sols[0].answer)


class TestRecursiveCipher(unittest.TestCase):
    def test_layered_base64_caesar(self):
        flag = "flag{layered_base64_caesar}"
        layered = base64.b64encode(_caesar(flag, 5).encode()).decode()
        result = solve(layered)
        self.assertEqual(result.best.answer, flag)
        self.assertIn("base64 -> caesar", result.best.method)

    def test_layered_url_base64_rot13(self):
        flag = "flag{triple_layer_ok}"
        layered = urllib.parse.quote(
            base64.b64encode(_caesar(flag, 13).encode()).decode(), safe="")
        sols = cipher.solve_recursive(layered)
        self.assertIn(flag, [s.answer for s in sols])

    def test_binary_and_atbash(self):
        flag = "flag{binary_layer}"
        binary = " ".join(format(b, "08b") for b in flag.encode())
        self.assertIn(flag, [s.answer for s in cipher.solve_recursive(binary)])
        atbash = "".join(
            chr(219 - ord(c)) if c.islower() else c for c in flag)
        self.assertIn(flag, [s.answer for s in cipher.solve_recursive(atbash)])

    def test_max_depth_and_cycle(self):
        layered = "flag{deep}"
        for _ in range(6):
            layered = base64.b64encode(layered.encode()).decode()
        shallow = cipher.solve_recursive(layered, max_depth=2)
        self.assertNotIn("flag{deep}", [s.answer for s in shallow])
        deep = cipher.solve_recursive(layered, max_depth=8)
        self.assertIn("flag{deep}", [s.answer for s in deep])


class TestVigenereXorCrack(unittest.TestCase):
    def test_vigenere_crack(self):
        sols = cipher.solve_vigenere_crack(_vigenere(PLAIN, "orange"))
        self.assertEqual(sols[0].answer, PLAIN)
        self.assertIn("key=orange", sols[0].method)

    def test_xor_repeating_short_flag(self):
        flag = "flag{repeating_xor_key}"
        key = b"KEY"
        rep = bytes(b ^ key[i % 3] for i, b in enumerate(flag.encode()))
        sols = cipher.solve_xor_repeating(rep.hex())
        self.assertEqual(sols[0].answer, flag)
        self.assertFalse(sols[0].verified)  # V4: crack != bukti

    def test_xor_repeating_longer(self):
        plain = (PLAIN + " flag{xor_longer_key_ok}").encode()
        key = b"s3cret!"
        rep = bytes(b ^ key[i % len(key)] for i, b in enumerate(plain))
        sols = cipher.solve_xor_repeating(rep.hex())
        self.assertEqual(sols[0].answer, plain.decode())


class TestSequenceV2(unittest.TestCase):
    def test_primes_and_gaps(self):
        self.assertEqual(solve_sequence([2, 3, 5, 7, 11, 13])[0].answer, "17")
        answers = [s.answer for s in solve_sequence([1, 2, 2, 4, 2, 4, 2])]
        self.assertIn("4", answers)

    def test_polynomial_alternating_recurrence(self):
        self.assertIn("216", [s.answer for s in
                               solve_sequence([1, 8, 27, 64, 125])])
        self.assertIn("4", [s.answer for s in
                             solve_sequence([1, 10, 2, 20, 3, 30])])
        self.assertIn("239", [s.answer for s in
                               solve_sequence([1, 3, 7, 17, 41, 99])])


class TestRsaResourceManagement(unittest.TestCase):
    def test_strong_rsa_fails_fast_and_honest(self):
        # n 1024-bit dari dua prima Mersenne besar (hasil kali ~1024 bit).
        p, q = 2**521 - 1, 2**521 - 1
        n = (2**521 - 1) * (2**607 - 1)
        start = time.time()
        sols = crypto.solve_rsa_advanced(n, 65537, 12345, timeout=2.0)
        elapsed = time.time() - start
        self.assertLess(elapsed, 4.0)
        self.assertFalse(any(s.verified for s in sols))
        self.assertIn("gagal", sols[-1].answer)
        self.assertIn("dicoba", sols[-1].explanation)

    def test_classify(self):
        plan = dict((name, ok) for name, _r, ok in
                    crypto.classify_rsa_attack(2**1024, 65537))
        self.assertFalse(plan["pollard rho"])
        self.assertTrue(plan["wiener"])


if __name__ == "__main__":
    unittest.main()
