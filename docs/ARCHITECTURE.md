# CHALLENGE HUNTER X — Rancangan teknis

## Tujuan
AI agent spesialis pemecahan tantangan kode rahasia, kriptografi, programming, algoritma, matematika, dan CTF. Gratis, hemat AI/komputasi, tanpa API berbayar.

## Prinsip
1. Solver lokal deterministik dulu, AI hanya untuk klasifikasi dan hipotesis bila solver mentok.
2. Stdlib Python untuk inti; dependensi berat (SymPy, Z3, pwntools) opsional dan dideteksi runtime.
3. Tidak ada klaim benar sebelum verifikasi otomatis lolos.
4. Eksploitasi hanya di lingkungan CTF/lab atau target berizin.
5. Kompatibel Termux Android ARM64: tidak ada build native wajib, tidak mengasumsikan akses filesystem HP.

## Modul
- `chx/models.py` — Challenge, Hypothesis, Solution, Verification.
- `chx/classifier.py` — klasifikasi kategori dari teks/artefak (heuristik lokal).
- `chx/solvers/cipher.py` — Caesar, Vigenère, Base64/32/16, Morse, XOR single-byte, substitution (frekuensi).
- `chx/solvers/crypto.py` — RSA (faktor kecil, e kecil, common modulus), XOR multi-byte (kasiski ringan), AES hanya bila pustaka tersedia.
- `chx/solvers/math_solver.py` — persamaan linear/kuadrat stdlib; SymPy/Z3 bila terpasang.
- `chx/solvers/forensics.py` — magic bytes, metadata dasar, strings, LSB stego PNG sederhana.
- `chx/solvers/reverse.py` — header ELF/PE, strings, arsitektur (tahap 1: inspeksi saja, tidak menjalankan binary).
- `chx/store.py` — SQLite: challenges, solutions, methods.
- `chx/coordinator.py` — alur: klasifikasi → spesialis → hipotesis → solver → verifikasi → bandingkan → simpan.
- `chx/cli.py` — CLI `python3 -m chx.cli solve "<soal>"`.

## Alur pemecahan
1. Identifikasi kategori. 2. Pilih spesialis. 3. Buat hipotesis. 4. Jalankan solver lokal. 5. Uji hasil otomatis. 6. Bandingkan kandidat (skor bahasa Inggris/Indonesia + flag pattern). 7. Jawaban final + penjelasan + bukti uji. 8. Simpan metode berhasil ke SQLite.

## Tahapan
- Tahap 1 (sekarang): riset, fondasi, cipher/crypto/math/forensics dasar, SQLite, CLI, tes.
- Tahap 2: screenshot solver (OCR lokal), debugging agent (jalankan kode di sandbox terbatas), programming solver.
- Tahap 3: API HTTPS/MCP remote aman, backend Termux, repo GitHub publik (butuh persetujuan Andhy).
