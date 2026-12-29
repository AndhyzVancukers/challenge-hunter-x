"""Screenshot solver: baca soal dari gambar lewat OCR, lalu pipeline ke coordinator.

Backend OCR yang didukung, dideteksi saat runtime:
1. tesseract CLI di PATH (subprocess, tanpa paket Python tambahan)
2. pytesseract + PIL bila terpasang

Bila tidak ada backend, fungsi mengembalikan status "unavailable" dengan
penjelasan celah yang nyata. Modul ini tidak berpura-pura bisa OCR dan
tidak memasang paket apa pun.
"""
import re
import shutil
import subprocess

from ..models import Solution

_FLAG_RE = re.compile(r"[A-Za-z0-9_]+\{[^}\s]+\}")
_CODE_RE = re.compile(r"[A-Za-z0-9+/=_-]{12,}")


def ocr_backend():
    """Nama backend OCR yang tersedia, atau None."""
    if shutil.which("tesseract"):
        return "tesseract-cli"
    try:
        import pytesseract  # noqa: F401
        from PIL import Image  # noqa: F401
        return "pytesseract"
    except ImportError:
        pass
    try:
        from rapidocr_onnxruntime import RapidOCR  # noqa: F401
        return "rapidocr"
    except ImportError:
        return None


def image_info(path):
    """Metadata gambar via PIL bila ada; None bila PIL tidak tersedia."""
    try:
        from PIL import Image
    except ImportError:
        return None
    with Image.open(path) as img:
        return {"format": img.format, "size": img.size, "mode": img.mode}


def ocr_image(path, lang="eng+ind", timeout=30):
    """OCR satu gambar. Mengembalikan dict {backend, text, error}."""
    backend = ocr_backend()
    if backend is None:
        return {
            "backend": None,
            "text": "",
            "error": (
                "OCR tidak tersedia: tesseract CLI tidak ada di PATH dan "
                "pytesseract tidak terpasang. Pasang tesseract (mis. "
                "apt install tesseract-ocr, atau di Termux: "
                "pkg install tesseract) lalu coba lagi."
            ),
        }
    if backend == "tesseract-cli":
        try:
            proc = subprocess.run(
                ["tesseract", path, "stdout", "-l", lang],
                capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {"backend": backend, "text": "", "error": "OCR timeout"}
        if proc.returncode != 0:
            # Bahasa ind mungkin tidak terpasang; coba eng saja.
            proc = subprocess.run(
                ["tesseract", path, "stdout", "-l", "eng"],
                capture_output=True, text=True, timeout=timeout,
            )
        if proc.returncode != 0:
            return {"backend": backend, "text": "",
                    "error": f"tesseract gagal: {proc.stderr.strip()[:200]}"}
        return {"backend": backend, "text": proc.stdout, "error": ""}
    if backend == "rapidocr":
        from rapidocr_onnxruntime import RapidOCR
        result, _ = RapidOCR()(path)
        text = "\n".join(line[1] for line in result) if result else ""
        return {"backend": backend, "text": text, "error": ""}
    # pytesseract
    import pytesseract
    from PIL import Image
    with Image.open(path) as img:
        text = pytesseract.image_to_string(img, lang=lang)
    return {"backend": backend, "text": text, "error": ""}


def extract_candidates(text):
    """Kandidat flag dan token kode dari teks OCR."""
    flags = _FLAG_RE.findall(text)
    tokens = [t for t in _CODE_RE.findall(text) if t not in flags]
    return {"flags": flags, "tokens": tokens}


def solve_screenshot(path, store=None):
    """Pipeline: OCR -> ekstrak kandidat -> coordinator.solve per kandidat.

    Mengembalikan dict {backend, ocr_text, candidates, results, error}.
    results adalah daftar Result dari coordinator untuk tiap kandidat token
    (dan teks OCR penuh bila tidak ada kandidat).
    """
    from ..coordinator import solve

    ocr = ocr_image(path)
    out = {"backend": ocr["backend"], "ocr_text": ocr["text"],
           "candidates": {"flags": [], "tokens": []}, "results": [],
           "error": ocr["error"]}
    if ocr["error"]:
        return out
    out["candidates"] = extract_candidates(ocr["text"])
    if out["candidates"]["flags"]:
        from ..models import Challenge, Result
        flag = out["candidates"]["flags"][0]
        out["results"].append(Result(
            Challenge(text=ocr["text"], category="screenshot"),
            [Solution("screenshot ocr flag", flag,
                      "Flag terbaca OCR dari gambar; OCR dapat salah "
                      "baca, jadi belum terverifikasi independen",
                      30.0, False, "teks OCR, tanpa bukti independen",
                      status="solved-unverified")]))
    inputs = out["candidates"]["tokens"] or [ocr["text"].strip()]
    for text in inputs:
        if text:
            out["results"].append(solve(text, store=store))
    return out


def as_solution(path):
    """Bungkus hasil screenshot solver sebagai Solution untuk pelaporan."""
    res = solve_screenshot(path)
    if res["error"]:
        return Solution("screenshot ocr", "OCR tidak tersedia",
                        res["error"], 0.0, False, "")
    best = None
    for result in res["results"]:
        if result.best and (best is None or result.best.score > best.score):
            best = result.best
    if best is None:
        return Solution("screenshot ocr", res["ocr_text"].strip()[:200],
                        f"OCR via {res['backend']}, tanpa kandidat solver",
                        0.0, False, "")
    return Solution(f"screenshot ocr -> {best.method}", best.answer,
                    f"OCR via {res['backend']}; {best.explanation}",
                    best.score, best.verified, best.evidence,
                    proof=best.proof, status=best.status)
