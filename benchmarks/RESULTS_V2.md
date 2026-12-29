# Hasil benchmark V2 — BRUTAL UPGRADE

Dijalankan dengan `.venv/bin/python benchmarks/run_v2.py` (RapidOCR
tersedia). 20 soal V1 yang sama persis (seed 20261229) dijalankan
ulang, ditambah 25 soal baru V2 (seed 20261230: 5 Hastad angka besar,
5 cipher berlapis, 5 Vigenere, 5 repeating XOR, 5 deret). Generator
independen; solver hanya menerima input soal. Timeout 30 detik
per soal. Memori puncak per soal via tracemalloc; RSS proses maksimum
675292 KiB. Total waktu solver 46.0 detik, memori
puncak per soal terbesar 147365 KiB.

**Skor V2 total: 41 solved-verified, 3 solved-unverified, 1 failed, 0 unavailable dari 45**

## Perbandingan V1 vs V2

| Benchmark | Skor |
|---|---|
| V1 (20 soal, sebelum upgrade) | 12 solved-verified, 2 solved-unverified, 6 failed, 0 unavailable dari 20 |
| V2 pada 20 soal lama yang sama | 16 solved-verified, 3 solved-unverified, 1 failed, 0 unavailable dari 20 |
| V2 pada 25 soal baru | 25 solved-verified, 0 solved-unverified, 0 failed, 0 unavailable dari 25 |
| V2 total 45 soal | 41 solved-verified, 3 solved-unverified, 1 failed, 0 unavailable dari 45 |

## 20 soal lama

| Soal | Kategori | Status | Waktu | Memori puncak | Detail |
|---|---|---|---|---|---|
| cipher-caesar | cipher | solved-verified | 0.06s | 1056 KiB | recursive decode: caesar shift 7 |
| cipher-layered-b64-caesar | cipher | solved-verified | 0.02s | 28 KiB | recursive decode: base64 -> caesar shift 5 |
| cipher-hex-xor | cipher | solved-verified | 0.16s | 42 KiB | recursive decode: hex+xor single-byte key 0x5a |
| cipher-morse | cipher | solved-unverified | 0.04s | 12 KiB | recursive decode: morse |
| cipher-vigenere-nokey | cipher | solved-unverified | 2.63s | 92 KiB | vigenere crack key=orange |
| cipher-xor-repeating | cipher | solved-verified | 0.23s | 46 KiB | xor repeating key=b'KEY' |
| rsa-small-factor | rsa | solved-verified | 0.06s | 7 KiB | rsa factor small n |
| rsa-fermat | rsa | solved-verified | 1.01s | 2 KiB | rsa fermat factorization |
| rsa-wiener | rsa | solved-verified | 3.17s | 4 KiB | rsa wiener |
| rsa-hastad | rsa | solved-verified | 0.00s | 1 KiB | rsa hastad broadcast |
| rsa-strong-1024 | rsa | failed | 3.11s | 2 KiB | terbaik: gagal: tidak ada serangan parameter-lemah yang berhasil |
| aes-ecb-key-given | aes-ecc | solved-verified | 0.04s | 47 KiB | aes-ecb |
| ecc-ecdlp-small | aes-ecc | solved-verified | 4.82s | 20654 KiB | k=487755 via ecc bsgs |
| sequence-primes | math | solved-verified | 0.04s | 416 KiB | sequence primes |
| quadratic-equation | math | solved-verified | 0.00s | 4 KiB | quadratic |
| forensics-appended-flag | forensics | solved-verified | 0.00s | 12 KiB | forensics identify+strings |
| screenshot-flag | screenshot | solved-verified | 10.13s | 147365 KiB | screenshot ocr flag |
| reverse-elf | reverse | solved-verified | 0.04s | 95 KiB | flag + NX=True |
| debug-fixable | debugging | solved-verified | 0.06s | 67 KiB | fix jalan ulang: true -> True (kapitalisasi bawaan Python) |
| debug-index-error | debugging | solved-unverified | 0.02s | 61 KiB | diagnosis benar, tanpa auto-fix |

## 25 soal baru V2

| Soal | Kategori | Status | Waktu | Memori puncak | Detail |
|---|---|---|---|---|---|
| v2-hastad-1 | hastad-v2 | solved-verified | 0.00s | 2 KiB | rsa hastad broadcast |
| v2-hastad-2 | hastad-v2 | solved-verified | 0.01s | 2 KiB | rsa hastad broadcast |
| v2-hastad-3 | hastad-v2 | solved-verified | 0.01s | 2 KiB | rsa hastad broadcast |
| v2-hastad-4 | hastad-v2 | solved-verified | 0.01s | 3 KiB | rsa hastad broadcast |
| v2-hastad-5 | hastad-v2 | solved-verified | 0.01s | 3 KiB | rsa hastad broadcast |
| v2-layered-1 | layered-v2 | solved-verified | 0.02s | 26 KiB | recursive decode: base64 -> caesar shift 9 |
| v2-layered-2 | layered-v2 | solved-verified | 0.22s | 42 KiB | recursive decode: hex -> base64 |
| v2-layered-3 | layered-v2 | solved-verified | 0.06s | 82 KiB | recursive decode: url-decode -> base64 -> rot13 |
| v2-layered-4 | layered-v2 | solved-verified | 0.45s | 48 KiB | recursive decode: binary -> caesar shift 4 |
| v2-layered-5 | layered-v2 | solved-verified | 0.04s | 25 KiB | recursive decode: base64 -> base64 -> atbash |
| v2-vigenere-1 | vigenere-v2 | solved-verified | 2.26s | 56 KiB | vigenere crack key=key |
| v2-vigenere-2 | vigenere-v2 | solved-verified | 3.10s | 55 KiB | vigenere crack key=lemon |
| v2-vigenere-3 | vigenere-v2 | solved-verified | 2.47s | 56 KiB | vigenere crack key=orange |
| v2-vigenere-4 | vigenere-v2 | solved-verified | 2.98s | 55 KiB | vigenere crack key=secret |
| v2-vigenere-5 | vigenere-v2 | solved-verified | 4.25s | 55 KiB | vigenere crack key=hunterx |
| v2-xor-1 | xor-v2 | solved-verified | 0.87s | 170 KiB | xor repeating key=b'KEY' |
| v2-xor-2 | xor-v2 | solved-verified | 0.78s | 93 KiB | xor repeating key=b'xor!' |
| v2-xor-3 | xor-v2 | solved-verified | 0.98s | 113 KiB | xor repeating key=b's3cret' |
| v2-xor-4 | xor-v2 | solved-verified | 0.86s | 93 KiB | xor repeating key=b'hunter7' |
| v2-xor-5 | xor-v2 | solved-verified | 0.83s | 140 KiB | xor repeating key=b'longkey!' |
| v2-sequence-1 | sequence-v2 | solved-verified | 0.03s | 62 KiB | sequence primes |
| v2-sequence-2 | sequence-v2 | solved-verified | 0.01s | 62 KiB | sequence prime gaps |
| v2-sequence-3 | sequence-v2 | solved-verified | 0.02s | 62 KiB | sequence polynomial degree 3 |
| v2-sequence-4 | sequence-v2 | solved-verified | 0.02s | 62 KiB | sequence alternating arithmetic |
| v2-sequence-5 | sequence-v2 | solved-verified | 0.02s | 62 KiB | sequence linear recurrence |

## Catatan jujur

- Kegagalan tidak dihapus: soal yang gagal tetap tercatat failed
  dengan sebabnya di tabel.
- RSA 1024-bit kuat tetap tidak terpecahkan (memang tidak diklaim
  bisa); yang berubah adalah kegagalannya kini cepat dan dilaporkan
  jujur dalam anggaran waktu, bukan timeout 30 detik.
- Solusi statistik (Vigenere/XOR teks Inggris tanpa flag) yang benar
  tetapi tanpa bukti verifikasi tetap solved-unverified.
