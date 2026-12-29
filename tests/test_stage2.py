import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx.solvers import debugger, programming, screenshot


class TestScreenshot(unittest.TestCase):
    def test_backend_detection_honest(self):
        # Di mesin ini tesseract/pytesseract tidak ada; backend harus None
        # atau nama backend nyata, tidak boleh mengarang.
        self.assertIn(screenshot.ocr_backend(),
                      (None, "tesseract-cli", "pytesseract"))

    def test_unavailable_reports_gap(self):
        if screenshot.ocr_backend() is not None:
            self.skipTest("backend OCR tersedia di mesin ini")
        res = screenshot.solve_screenshot("tidak-ada.png")
        self.assertIn("OCR tidak tersedia", res["error"])
        self.assertEqual(res["results"], [])

    def test_extract_candidates(self):
        text = "soal: flag{ocr_test} dan kode ZmxhZ3t0ZXN0fQ== selesai"
        cand = screenshot.extract_candidates(text)
        self.assertEqual(cand["flags"], ["flag{ocr_test}"])
        self.assertTrue(any("ZmxhZ3t0ZXN0fQ" in t for t in cand["tokens"]))

    def test_image_info_with_pil(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("PIL tidak tersedia")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "soal.png")
            Image.new("RGB", (10, 5), "white").save(path)
            info = screenshot.image_info(path)
            self.assertEqual(info["format"], "PNG")
            self.assertEqual(info["size"], (10, 5))


class TestDebugger(unittest.TestCase):
    def test_ok_code(self):
        out = debugger.run_and_diagnose("print(2 + 3)")
        self.assertTrue(out["ok"])
        self.assertIn("5", out["stdout"])

    def test_name_error_classified(self):
        out = debugger.run_and_diagnose("print(x)")
        self.assertFalse(out["ok"])
        self.assertEqual(out["diagnosis"]["error_type"], "NameError")
        self.assertEqual(out["diagnosis"]["line"], 1)

    def test_zero_division(self):
        out = debugger.run_and_diagnose("print(1 / 0)")
        self.assertEqual(out["diagnosis"]["error_type"], "ZeroDivisionError")

    def test_index_error(self):
        out = debugger.run_and_diagnose("a = [1]\nprint(a[5])")
        self.assertEqual(out["diagnosis"]["error_type"], "IndexError")
        self.assertEqual(out["diagnosis"]["line"], 2)

    def test_syntax_error(self):
        out = debugger.run_and_diagnose("def f(:\n    pass")
        self.assertEqual(out["diagnosis"]["error_type"], "SyntaxError")

    def test_timeout(self):
        out = debugger.run_and_diagnose("while True:\n    pass", timeout=1)
        self.assertFalse(out["ok"])
        self.assertEqual(out["diagnosis"]["error_type"], "TimeoutError")

    def test_simple_fix_verified(self):
        out = debugger.run_and_diagnose("x = true\nprint(x)")
        self.assertFalse(out["ok"])
        self.assertIsNotNone(out["fix"])
        self.assertIn("True", out["fix"]["stdout"])


class TestProgramming(unittest.TestCase):
    def test_sequence_arithmetic(self):
        sols = programming.solve_sequence([2, 5, 8, 11])
        self.assertTrue(any(s.answer == "14" and not s.verified for s in sols))

    def test_sequence_geometric(self):
        sols = programming.solve_sequence([3, 6, 12, 24])
        self.assertTrue(any(s.answer == "48" and not s.verified for s in sols))

    def test_sequence_fibonacci(self):
        sols = programming.solve_sequence([1, 1, 2, 3, 5, 8])
        self.assertTrue(any(s.answer == "13" and not s.verified for s in sols))

    def test_brute_force_pin(self):
        sols = programming.brute_force_pin(lambda c: c == "0420", length=4)
        self.assertEqual(sols[0].answer, "0420")
        self.assertTrue(sols[0].verified)

    def test_brute_force_limit(self):
        sols = programming.brute_force_pin(lambda c: False, length=6,
                                           limit=100)
        self.assertFalse(sols[0].verified)

    def test_run_solution_asserts(self):
        sol = programming.run_solution(
            "def f(n):\n    return n * n",
            ["assert f(3) == 9", "assert f(0) == 0"],
        )
        self.assertTrue(sol.verified)

    def test_run_solution_failing_assert(self):
        sol = programming.run_solution(
            "def f(n):\n    return n + 1", ["assert f(3) == 9"])
        self.assertFalse(sol.verified)


if __name__ == "__main__":
    unittest.main()
