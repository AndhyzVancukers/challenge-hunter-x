# CHALLENGE HUNTER X

[![CI](https://github.com/AndhyzVancukers/challenge-hunter-x/actions/workflows/ci.yml/badge.svg)](https://github.com/AndhyzVancukers/challenge-hunter-x/actions/workflows/ci.yml)

AI agent spesialis pemecahan tantangan kode rahasia, kriptografi, programming, algoritma, matematika, dan CTF. Gratis, hemat komputasi, tanpa API berbayar. Inti Python stdlib saja, kompatibel Termux Android ARM64.

## Jalan
```bash
python3 -m chx.cli solve "khoor zruog"
python3 -m chx.cli solve "ZmxhZ3tiYXNlNjRfd29ya3N9"
python3 -m chx.cli backends
python3 -m chx.cli screenshot soal.png
python3 -m chx.cli debug "print(x)"
python3 -m chx.cli sequence "2,4,8,16"
python3 -m chx.cli aes-ecb <key_hex> <ct_hex>
python3 -m chx.cli ecdlp <a> <b> <p> <gx> <gy> <qx> <qy>
python3 -m chx.cli serve            # HTTP API 127.0.0.1:8765 (token: env CHX_API_TOKEN)
python3 -m chx.cli mcp              # MCP subset minimal via stdio
python3 -m chx.cli reverse <file>   # analisis statis ELF/PE, binary tidak dijalankan
python3 -m unittest discover tests
```

## Status
Tahap 1: riset repo, rancangan teknis (`docs/`), fondasi modular, solver cipher/crypto/math/forensics dasar, SQLite, CLI, tes.
Tahap 2: screenshot solver (OCR via tesseract CLI/pytesseract bila terpasang; bila tidak ada, celah dilaporkan apa adanya), debugging agent (subprocess terbatas + klasifikasi error + perbaikan sederhana terverifikasi), programming solver dasar (deret, brute force terbatas, runner assert).
Crypto diperdalam: AES-128/192/256 murni Python ECB/CBC/CTR (vektor NIST, deteksi ECB, analisis padding oracle lokal), ECC murni Python (point ops, ECDLP baby-step giant-step orde kecil, deteksi singular/anomali), RSA lanjutan (Fermat, Pollard rho, Wiener, Hastad broadcast, common factor, CRT) — semua terbatas iterasi.
Tahap 3: HTTP API stdlib (`/health`, `POST /solve`, `/history`; token opsional env `CHX_API_TOKEN` header `X-API-Key`, default bind 127.0.0.1, batas body 64 KiB, HTTPS bila sertifikat diberikan), MCP server subset minimal JSON-RPC stdio (initialize/tools/list/tools/call: solve_challenge, backends, history), panduan Termux di `docs/TERMUX.md`.
Reverse engineering diperdalam: parser ELF32/ELF64 (program/section header, simbol .symtab/.dynsym, DT_NEEDED, mitigasi NX/PIE/RELRO/canary) dan PE dasar (sections, import DLL/fungsi, ASLR/NX), string mencurigakan, konstanta kripto dikenal (AES/SHA-256/MD5/TEA/ChaCha/dll), entropi per section untuk deteksi packed. Analisis statis saja — bukan disassembler/decompiler, binary tidak dijalankan.
Uji lapangan: benchmark 20 soal campuran (`benchmarks/`, generator independen seed tetap) — 12 solved-verified, 2 solved-unverified, 6 failed. Detail `benchmarks/RESULTS.md`.
BRUTAL UPGRADE V2: akar integer Hastad eksak (Newton, tanpa float, validasi coprime CRT), recursive cipher solver (Base64/Hex/Binary/Caesar/ROT13/Atbash/Morse/URL/Unicode, beam-search + cycle detection + jejak transformasi), Vigenère crack (IC+Kasiski+frekuensi kolom+n-gram), repeating-XOR crack (normalized Hamming+skor kolom), deret diperluas (prima, prime gaps, polinomial, alternating, rekurensi linear), manajemen sumber daya RSA (klasifikasi serangan, deadline waktu dinding per metode, early stopping, laporan gagal jujur — RSA kuat gagal cepat, tidak diklaim pecah). Benchmark V2 45 soal (20 lama + 25 baru): 41 solved-verified, 3 solved-unverified, 1 failed (RSA 1024-bit kuat, gagal jujur). Detail `benchmarks/RESULTS_V2.md`.
V3 generalisasi & stress test: audit V2 di `benchmarks/AUDIT_V3.md`; benchmark 36 soal baru seed baru (paragraf baru, bahasa Indonesia, kunci panjang, XOR biner, transformasi acak, RSA variasi) dengan verifikasi independen: 17 solved-verified, 2 solved-unverified, 17 failed. Skor turun karena soal tidak dikenal solver — itu hasil jujurnya, bukan regresi fitur V2. Uji Termux ARM64 asli belum dilakukan; subset rlimit ala HP ada di `benchmarks/RESULTS_V3.md`. Sistem belum jadi.
BRUTAL MODE V4: Verification Engine — pola flag bukan bukti; status candidate/solved-unverified/solved-verified tegas terpisah, verified hanya dengan bukti independen (rantai dekode eksak, kunci dari soal, pow-check RSA, k*G=Q, substitusi matematika, assert rerun, bytes persis di file); pencarian kunci/shift selalu unverified. Vigenère kunci 16–24 + bahasa Inggris/Indonesia (skor bahasa umum, bukan frasa benchmark), XOR binary-aware kunci s.d. 32, deret prime-gaps offset/Tribonacci/faktorial/alternating geometri/kombinasi dengan ambiguitas dinyatakan. Benchmark V4 48 soal baru + 12 hidden: 14 verified, 26 unverified, 8 failed; hidden 3 verified, 7 unverified, 2 failed; FALSE_VERIFIED=0 di keduanya. Detail `benchmarks/RESULTS_V4.md`. Uji Termux ARM64 asli belum dilakukan; script `benchmarks/termux_test.py` disediakan.

## Batasan
Eksploitasi hanya di lingkungan CTF/lab atau target berizin. Solusi tidak diklaim benar sebelum verifikasi otomatis lolos.
V4.1 SQLite lifecycle: `Store.close()` idempoten + context manager; API menutup Store saat server_close (bukan per request), MCP/CLI/screenshot menutup setelah selesai; 91 tes unit lolos tanpa ResourceWarning (`-W error::ResourceWarning`). Detail `benchmarks/RESULTS_V4_1.md`.
V4.2 Proof Engine struktural: validasi PNG/ZIP ber-CRC (`structural-checksum` = bukti verified; JSON parse saja bukan bukti), XOR seed header + seed flag offset, Vigenère Kasiski 4-gram + deadline 15 detik, deret pangkat/eksponensial+linear/rekurensi orde-3, transformasi reverse. Benchmark V4.2 development 34 soal: 13 verified, 15 unverified, 6 failed; hidden 18 soal: 7 verified, 7 unverified, 4 failed; FALSE_VERIFIED=0 keduanya; 104 tes unit. Detail `benchmarks/RESULTS_V4_2.md`, perubahan `CHANGELOG.md`. Termux ARM64 asli belum teruji; Python 3.11/3.12 teruji CI, 3.13/3.14 belum diklaim.
