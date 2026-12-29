# CHALLENGE HUNTER X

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
python3 -m unittest discover tests
```

## Status
Tahap 1: riset repo, rancangan teknis (`docs/`), fondasi modular, solver cipher/crypto/math/forensics dasar, SQLite, CLI, tes.
Tahap 2: screenshot solver (OCR via tesseract CLI/pytesseract bila terpasang; bila tidak ada, celah dilaporkan apa adanya), debugging agent (subprocess terbatas + klasifikasi error + perbaikan sederhana terverifikasi), programming solver dasar (deret, brute force terbatas, runner assert).
Crypto diperdalam: AES-128/192/256 murni Python ECB/CBC/CTR (vektor NIST, deteksi ECB, analisis padding oracle lokal), ECC murni Python (point ops, ECDLP baby-step giant-step orde kecil, deteksi singular/anomali), RSA lanjutan (Fermat, Pollard rho, Wiener, Hastad broadcast, common factor, CRT) — semua terbatas iterasi.
Belum selesai: API/MCP, backend Termux. Sistem belum jadi.

## Batasan
Eksploitasi hanya di lingkungan CTF/lab atau target berizin. Solusi tidak diklaim benar sebelum verifikasi otomatis lolos.
