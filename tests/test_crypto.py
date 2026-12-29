import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx.solvers import aes, crypto, ecc


class TestAES(unittest.TestCase):
    def test_nist_aes128(self):
        key = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
        plain = bytes.fromhex("00112233445566778899aabbccddeeff")
        ct = bytes.fromhex("69c4e0d86a7b0430d8cdb78070b4c55a")
        self.assertEqual(aes.encrypt_block(key, plain), ct)
        self.assertEqual(aes.decrypt_block(key, ct), plain)

    def test_nist_aes192_256(self):
        plain = bytes.fromhex("00112233445566778899aabbccddeeff")
        key192 = bytes.fromhex("000102030405060708090a0b0c0d0e0f1011121314151617")
        self.assertEqual(aes.encrypt_block(key192, plain).hex(),
                         "dda97ca4864cdfe06eaf70a0ec0d7191")
        key256 = bytes.fromhex(
            "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f")
        self.assertEqual(aes.encrypt_block(key256, plain).hex(),
                         "8ea2b7ca516745bfeafc49904b496089")
        self.assertEqual(aes.decrypt_block(key256, aes.encrypt_block(key256, plain)),
                         plain)

    def test_cbc_ctr_roundtrip(self):
        key, iv = b"\x01" * 16, b"\x02" * 16
        data = b"flag{aes_modes_work} plus extra bytes!!"
        self.assertEqual(aes.decrypt_cbc(key, iv, aes.encrypt_cbc(key, iv, data)),
                         data)
        self.assertEqual(aes.decrypt_ctr(key, iv, aes.encrypt_ctr(key, iv, data)),
                         data)
        self.assertEqual(aes.decrypt_ecb(key, aes.encrypt_ecb(key, data)), data)

    def test_detect_ecb_and_oracle_plan(self):
        key = b"\x03" * 16
        ct = aes.encrypt_ecb(key, b"A" * 48)
        self.assertTrue(aes.detect_ecb(ct)["ecb_likely"])
        plan = aes.padding_oracle_analyze(b"\x00" * 16, ct)
        self.assertTrue(plan["ok"])
        self.assertEqual(plan["blocks"], len(ct) // 16)


class TestECC(unittest.TestCase):
    def setUp(self):
        self.curve = ecc.Curve(2, 3, 97)
        self.G = (3, 6)  # 36 = 27+6+3 mod 97

    def test_point_ops(self):
        self.assertTrue(self.curve.on_curve(self.G))
        self.assertEqual(self.curve.mul(0, self.G), ecc.INF)
        self.assertEqual(self.curve.mul(1, self.G), self.G)
        self.assertEqual(self.curve.mul(2, self.G),
                         self.curve.add(self.G, self.G))
        order = self.curve.order_of(self.G, limit=1000)
        self.assertIsNotNone(order)
        self.assertEqual(self.curve.mul(order, self.G), ecc.INF)

    def test_ecdlp_small(self):
        Q = self.curve.mul(37, self.G)
        sols = ecc.solve_ecdlp(2, 3, 97, self.G, Q, order_bound=1000)
        self.assertTrue(sols[0].verified)
        self.assertEqual(self.curve.mul(int(sols[0].answer), self.G), Q)

    def test_singular(self):
        self.assertTrue(ecc.Curve(0, 0, 97).is_singular())
        self.assertFalse(self.curve.is_singular())


class TestRSAAdvanced(unittest.TestCase):
    def test_fermat(self):
        p, q = 1000003, 1000033  # berdekatan
        self.assertEqual(set(crypto.fermat_factor(p * q)), {p, q})

    def test_pollard_rho(self):
        p, q = 999999937, 1000003
        f = crypto.pollard_rho(p * q)
        self.assertIn(f, (p, q))

    def test_wiener(self):
        p, q = 1000003, 999983
        n, phi = p * q, (p - 1) * (q - 1)
        d = 101
        while __import__("math").gcd(d, phi) != 1:
            d += 2
        e = pow(d, -1, phi)
        self.assertEqual(crypto.wiener_attack(n, e), d)

    def test_hastad(self):
        e, m = 3, int.from_bytes(b"hi!", "big")
        primes = [(1000003, 999983), (999979, 999961), (999953, 999931)]
        pairs = [(p * q, pow(m, e, p * q)) for p, q in primes]
        sols = crypto.hastad_broadcast(pairs, e)
        self.assertTrue(sols and sols[0].verified)
        self.assertEqual(sols[0].answer, "hi!")

    def test_common_factor_and_crt(self):
        p, q, r = 1000003, 999983, 999979
        found = crypto.common_factor([p * q, p * r])
        self.assertEqual(found, [(0, 1, p)])
        n, e = p * q, 65537
        d = pow(e, -1, (p - 1) * (q - 1))
        m = int.from_bytes(b"CRT", "big")
        self.assertEqual(crypto.crt_decrypt(pow(m, e, n), p, q, d), m)

    def test_solve_rsa_advanced_fermat(self):
        p, q, e = 1000003, 1000033, 65537
        n = p * q
        m = int.from_bytes(b"hi", "big")
        sols = crypto.solve_rsa_advanced(n, e, pow(m, e, n))
        self.assertTrue(any(s.verified and s.answer == "hi"
                            for s in sols))


if __name__ == "__main__":
    unittest.main()
