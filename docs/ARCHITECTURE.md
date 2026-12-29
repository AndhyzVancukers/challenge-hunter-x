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
- `chx/solvers/crypto.py` — RSA dasar + lanjutan (Fermat, Pollard rho, Wiener, Hastad, common factor, CRT), semua terbatas iterasi.
- `chx/solvers/aes.py` — AES-128/192/256 murni Python ECB/CBC/CTR (PyCryptodome opsional terdeteksi runtime), deteksi ECB, analisis padding oracle lokal.
- `chx/solvers/ecc.py` — ECC murni Python, ECDLP BSGS orde kecil, deteksi singular/anomali.
- `chx/solvers/math_solver.py` — persamaan linear/kuadrat stdlib; SymPy/Z3 bila terpasang.
- `chx/solvers/forensics.py` — magic bytes, metadata dasar, strings, LSB stego PNG sederhana.
- `chx/solvers/reverse.py` — parser ELF32/ELF64 (program/section header, simbol, DT_NEEDED, mitigasi NX/PIE/RELRO/canary) + PE dasar (sections, import DLL, ASLR/NX), string mencurigakan, konstanta kripto, entropi per section. Statis saja, bukan disassembler/decompiler, binary tidak dijalankan.
- `chx/solvers/screenshot.py` — OCR gambar soal (tesseract CLI/pytesseract bila ada; celah dilaporkan jujur bila tidak ada), ekstrak kandidat flag/kode, pipeline ke coordinator.
- `chx/solvers/debugger.py` — jalankan kode Python di subprocess terbatas (timeout, cwd temp, env minimal; bukan sandbox keamanan, network tidak bisa dijamin mati), klasifikasi error + saran, perbaikan sederhana terverifikasi jalan ulang.
- `chx/solvers/programming.py` — pola deret, brute force kecil terbatas, runner solusi dengan assert verifikasi.
- `chx/store.py` — SQLite: challenges, solutions, methods.
- `chx/coordinator.py` — alur: klasifikasi → spesialis → hipotesis → solver → verifikasi → bandingkan → simpan.
- `chx/api.py` — HTTP API stdlib: `/health`, `POST /solve`, `/history`; token opsional `CHX_API_TOKEN` (header `X-API-Key`), default bind 127.0.0.1, batas body 64 KiB, HTTPS bila sertifikat diberikan. Tanpa token+HTTPS hanya untuk lokal.
- `chx/mcp_server.py` — MCP subset minimal JSON-RPC 2.0 stdio (initialize, tools/list, tools/call); bukan MCP penuh.
- `chx/cli.py` — CLI `python3 -m chx.cli solve "<soal>"`, `serve`, `mcp`.

## Alur pemecahan
1. Identifikasi kategori. 2. Pilih spesialis. 3. Buat hipotesis. 4. Jalankan solver lokal. 5. Uji hasil otomatis. 6. Bandingkan kandidat (skor bahasa Inggris/Indonesia + flag pattern). 7. Jawaban final + penjelasan + bukti uji. 8. Simpan metode berhasil ke SQLite.

## Tahapan
- Tahap 1 (selesai): riset, fondasi, cipher/crypto/math/forensics dasar, SQLite, CLI, tes.
- Tahap 2 (selesai): screenshot solver (OCR backend dideteksi runtime; di mesin ini tesseract belum terpasang), debugging agent subprocess terbatas, programming solver dasar.
- Crypto diperdalam (selesai): AES/ECC murni Python + RSA lanjutan, terverifikasi vektor NIST dan tes serangan.
- Tahap 3 (selesai): HTTP API stdlib dengan token opsional + HTTPS bersertifikat, MCP subset minimal stdio, panduan Termux (`docs/TERMUX.md`).
- Reverse engineering diperdalam (selesai): parser ELF/PE statis + mitigasi + pola string/konstanta/entropi, CLI `reverse`.
- Berikutnya: uji lapangan soal nyata.
