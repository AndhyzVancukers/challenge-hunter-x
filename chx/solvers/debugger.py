"""Debugging agent: jalankan kode Python pengguna di subprocess terbatas,
tangkap traceback, klasifikasikan error, beri saran perbaikan konkret.

Batas isolasi (jujur): ini BUKAN sandbox keamanan. Stdlib tidak bisa
menjamin tanpa network, tanpa akses filesystem, atau batas CPU/memori yang
keras. Yang dilakukan: subprocess terpisah, cwd direktori temp kosong,
env minimal, timeout keras, output dibatasi. Jalankan hanya kode dari
tantangan CTF/lab atau kode pengguna sendiri, bukan kode asing tak dikenal.
"""
import os
import re
import subprocess
import sys
import tempfile

_MAX_OUTPUT = 20000

_SUGGESTIONS = {
    "NameError": "Nama belum didefinisikan: cek ejaan variabel/fungsi, "
                 "pastikan sudah di-assign atau di-import sebelum dipakai.",
    "TypeError": "Tipe data tidak cocok untuk operasi/fungsi: cek jumlah "
                 "argumen dan tipe tiap nilai (mis. str + int perlu konversi).",
    "IndexError": "Indeks di luar jangkauan list/string: cek len() dan "
                  "ingat indeks mulai dari 0.",
    "KeyError": "Kunci tidak ada di dict: pakai .get(kunci, default) atau "
                "cek kunci dengan 'in' sebelum mengakses.",
    "ValueError": "Nilai tidak valid untuk operasi ini: validasi input, "
                  "mis. int() pada teks non-angka.",
    "ZeroDivisionError": "Pembagian dengan nol: tambahkan cek penyebut != 0 "
                         "sebelum membagi.",
    "SyntaxError": "Sintaks tidak valid: cek tanda kurung, titik dua setelah "
                   "if/for/def, dan indentasi konsisten.",
    "IndentationError": "Indentasi tidak konsisten: samakan spasi di blok "
                        "yang sama, jangan campur tab dan spasi.",
    "AttributeError": "Atribut/metode tidak ada pada objek: cek ejaan dan "
                      "tipe objeknya (mis. list tidak punya .append? punya; "
                      "str tidak punya .push).",
    "ModuleNotFoundError": "Modul tidak terpasang: cek ejaan nama modul; "
                           "pasang hanya bila memang perlu dan gratis.",
    "RecursionError": "Rekursi terlalu dalam: pastikan base case tercapai "
                      "dan argumen bergerak menuju base case.",
    "FileNotFoundError": "File tidak ditemukan: cek path relatif terhadap "
                         "cwd saat program jalan.",
    "TimeoutError": "Program melebihi batas waktu: cek loop tak berujung "
                    "atau algoritma terlalu lambat untuk ukuran input.",
}

_ERR_RE = re.compile(r"^(\w+(?:Error|Exception|Interrupt|Exit)): ?(.*)$", re.M)
_LINE_RE = re.compile(r'File "<string>", line (\d+)')


def run_code(code, timeout=5):
    """Jalankan kode, kembalikan dict {ok, stdout, stderr, returncode, timed_out}."""
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryDirectory(prefix="chx-debug-") as cwd:
        try:
            proc = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True, text=True, timeout=timeout,
                cwd=cwd, env=env,
            )
            return {
                "ok": proc.returncode == 0,
                "stdout": proc.stdout[:_MAX_OUTPUT],
                "stderr": proc.stderr[:_MAX_OUTPUT],
                "returncode": proc.returncode,
                "timed_out": False,
            }
        except subprocess.TimeoutExpired as exc:
            return {
                "ok": False,
                "stdout": (exc.stdout or b"").decode(errors="replace")[:_MAX_OUTPUT]
                if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
                "stderr": "",
                "returncode": None,
                "timed_out": True,
            }


def classify_error(stderr, timed_out=False):
    """Klasifikasikan traceback: {error_type, message, line, suggestion}."""
    if timed_out:
        return {"error_type": "TimeoutError", "message": "melebihi batas waktu",
                "line": None, "suggestion": _SUGGESTIONS["TimeoutError"]}
    matches = _ERR_RE.findall(stderr)
    if not matches:
        return {"error_type": "Unknown", "message": stderr.strip()[-200:],
                "line": None, "suggestion": "Baca traceback dari baris terakhir."}
    error_type, message = matches[-1]
    lines = _LINE_RE.findall(stderr)
    return {
        "error_type": error_type,
        "message": message.strip(),
        "line": int(lines[-1]) if lines else None,
        "suggestion": _SUGGESTIONS.get(
            error_type, "Baca pesan error dan baris yang ditunjuk traceback."),
    }


def _try_simple_fix(code, diag):
    """Perbaikan otomatis sederhana; hanya dikembalikan bila terverifikasi
    dengan menjalankan ulang dan hasilnya ok. Mengembalikan (kode, catatan)
    atau None."""
    fixed = None
    note = ""
    if diag["error_type"] == "ZeroDivisionError":
        # Bungkus baris pembagian dengan cek penyebut sederhana tidak aman
        # digeneralisasi; lewati.
        return None
    if diag["error_type"] == "NameError":
        m = re.search(r"name '(\w+)' is not defined", diag["message"])
        if m:
            name = m.group(1)
            # Salah eja umum: True/False/None ditulis kecil.
            fixes = {"true": "True", "false": "False", "none": "None"}
            if name in fixes:
                fixed = re.sub(rf"\b{name}\b", fixes[name], code)
                note = f"{name} -> {fixes[name]} (kapitalisasi bawaan Python)"
    if diag["error_type"] in ("SyntaxError", "IndentationError"):
        # Tab campuran: normalisasi tab jadi 4 spasi.
        if "\t" in code:
            fixed = code.expandtabs(4)
            note = "tab dinormalisasi jadi 4 spasi"
    if fixed and fixed != code:
        rerun = run_code(fixed)
        if rerun["ok"]:
            return fixed, note, rerun
    return None


def run_and_diagnose(code, timeout=5):
    """Jalankan kode; bila error, klasifikasikan dan coba perbaikan sederhana.

    Mengembalikan dict {ok, stdout, diagnosis, fix} dengan fix None atau
    {code, note, stdout} yang sudah terverifikasi jalan.
    """
    run = run_code(code, timeout=timeout)
    if run["ok"]:
        return {"ok": True, "stdout": run["stdout"], "diagnosis": None,
                "fix": None}
    diag = classify_error(run["stderr"], timed_out=run["timed_out"])
    fix = None
    attempt = _try_simple_fix(code, diag)
    if attempt:
        fixed_code, note, rerun = attempt
        fix = {"code": fixed_code, "note": note, "stdout": rerun["stdout"]}
    return {"ok": False, "stdout": run["stdout"], "diagnosis": diag,
            "fix": fix}
