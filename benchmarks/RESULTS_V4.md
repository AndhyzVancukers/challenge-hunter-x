# Hasil benchmark V4 — trust, generalization & deep solver

Generator independen seed baru 20270220, 48 soal baru; hidden subset 12 soal seed terpisah dijalankan sekali di akhir. Verifikasi independen dari expected generator. Klaim verified solver dengan jawaban salah dihitung FALSE_VERIFIED.

**V4: 14 solved-verified, 26 solved-unverified, 8 failed, 0 unavailable dari 48; FALSE_VERIFIED=0**

**Hidden: 3 solved-verified, 7 solved-unverified, 2 failed dari 12; FALSE_VERIFIED=0**

Total waktu solver 367.6 detik, RSS proses maks 19108 KiB.

## Perbandingan

| Benchmark | Skor |
|---|---|
| V1 (20) | 12 verified, 2 unverified, 6 failed |
| V2 (45) | 41 verified, 3 unverified, 1 failed |
| V3 (36 baru) | 17 verified, 2 unverified, 17 failed, 4 verified semu |
| V4 (48 baru) | 14 verified, 26 unverified, 8 failed, FALSE_VERIFIED=0 |
| V4 hidden (12) | 3 verified, 7 unverified, 2 failed, FALSE_VERIFIED=0 |

Catatan: V4 verified lebih ketat dari V2/V3 — pencarian kunci/shift tidak lagi boleh verified, jadi sebagian jawaban benar berpindah ke solved-unverified. Itu kejujuran, bukan regresi.

## Tabel V4

| Soal | Kategori | Status | Waktu | Memori | Catatan | Detail |
|---|---|---|---|---|---|---|
| v4-rsa-balanced-256 | rsa | failed | 5.00s | 4 KiB | RSA seimbang 512-bit | rsa attacks exhausted |
| v4-rsa-balanced-384 | rsa | failed | 3.07s | 2 KiB | RSA seimbang 768-bit | rsa attacks exhausted |
| v4-rsa-fermat | rsa | solved-verified | 1.09s | 2 KiB | Fermat celah lebar | rsa fermat factorization |
| v4-rsa-wiener | rsa | solved-verified | 3.12s | 3 KiB | Wiener d 70-bit | rsa wiener |
| v4-hastad-e3 | rsa | solved-verified | 0.00s | 1 KiB | Hastad e=3 | rsa hastad broadcast |
| v4-hastad-e5 | rsa | solved-verified | 0.00s | 1 KiB | Hastad e=5 | rsa hastad broadcast |
| v4-rsa-small-e | rsa | solved-verified | 1.12s | 1 KiB | e kecil tanpa wrap | rsa small exponent |
| v4-rsa-strong-2048 | rsa | failed | 3.32s | 3 KiB | RSA kuat: harus gagal jujur | rsa attacks exhausted |
| v4-layered-0 | layered | solved-verified | 0.62s | 71 KiB | b64->hex | recursive decode: hex -> base64 |
| v4-layered-1 | layered | solved-verified | 0.05s | 26 KiB | hex->b64->rot13 | recursive decode: rot13 -> base64 -> hex |
| v4-layered-2 | layered | solved-unverified | 0.02s | 21 KiB | caesar7->b64 | recursive decode: base64 -> caesar shift 7 |
| v4-layered-3 | layered | solved-verified | 0.60s | 46 KiB | b32->hex | recursive decode: hex -> base32 |
| v4-layered-4 | layered | solved-verified | 0.03s | 57 KiB | url->b64 | recursive decode: base64 -> url-decode |
| v4-layered-5 | layered | solved-unverified | 4.61s | 39 KiB | binary->b64 | vigenere crack key=waos |
| v4-layered-6 | layered | solved-unverified | 0.48s | 54 KiB | atbash->caesar7->hex | xor repeating key=b'\x04\x1a\x06\x06\x00\x02Q>' |
| v4-layered-7 | layered | solved-verified | 0.11s | 95 KiB | rot13->url->b64 | recursive decode: base64 -> url-decode -> rot13 |
| v4-vig-en-key16 | vigenere | failed | 25.28s | 297 KiB | kunci 16, teks 1590 | vigenere crack key=abcokfghimklmnop |
| v4-vig-en-key18 | vigenere | failed | 28.83s | 296 KiB | kunci 18, teks 1590 | vigenere crack key=qcertjuvopasdfghjk |
| v4-vig-id-key16 | vigenere | solved-unverified | 26.76s | 256 KiB | kunci 16, teks 1362 | vigenere crack key=kuncipanjangseka |
| v4-vig-id-key18 | vigenere | solved-unverified | 25.39s | 254 KiB | kunci 18, teks 1362 | vigenere crack key=rahasianegarakitaa |
| v4-vig-en-short | vigenere | solved-unverified | 4.01s | 41 KiB | kunci 4, teks 220 | vigenere crack key=lime |
| v4-vig-id-medium | vigenere | solved-unverified | 10.15s | 124 KiB | kunci 9, teks 681 | vigenere crack key=pasarbaru |
| v4-vig-en-key12 | vigenere | solved-unverified | 29.21s | 293 KiB | kunci 12, teks 1590 | vigenere crack key=mountainlake |
| v4-vig-id-key10 | vigenere | solved-unverified | 23.54s | 251 KiB | kunci 10, teks 1362 | vigenere crack key=sungaimeng |
| v4-xor-en-key17 | xor | solved-unverified | 16.22s | 625 KiB | kunci 17 byte | xor repeating key=b'seventeenbytekey!' |
| v4-xor-en-key24 | xor | solved-unverified | 17.71s | 1386 KiB | kunci 24 byte | xor repeating key=b'twentyfourbytekeyvalue!!' |
| v4-xor-id-key20 | xor | solved-unverified | 14.68s | 1031 KiB | kunci 20 byte | xor repeating key=b'kunciduapuluhbyte123' |
| v4-xor-binary-png | xor | failed | 3.80s | 102 KiB | kunci 6 byte | xor repeating key=b'r' |
| v4-xor-structured | xor | failed | 1.71s | 51 KiB | kunci 7 byte | recursive decode: hex+xor repeating key=b'r%|f9e{' |
| v4-xor-en-key8 | xor | solved-unverified | 6.23s | 259 KiB | kunci 8 byte | recursive decode: hex+xor repeating key=b'eightkey' |
| v4-xor-flagonly | xor | solved-unverified | 0.74s | 44 KiB | kunci 2 byte | xor repeating key=b'zzzzzm`qvp' |
| v4-xor-id-key13 | xor | solved-unverified | 11.71s | 332 KiB | kunci 13 byte | xor repeating key=b'tigabelasbyte' |
| v4-seq-tribonacci | sequence | solved-unverified | 0.05s | 61 KiB | tribonacci | sequence tribonacci |
| v4-seq-factorial | sequence | solved-unverified | 0.04s | 61 KiB | factorial | sequence factorial |
| v4-seq-factorial-offset | sequence | solved-unverified | 0.04s | 61 KiB | factorial-offset | sequence factorial |
| v4-seq-alt-geometric | sequence | solved-unverified | 0.05s | 61 KiB | alt-geometric | sequence linear recurrence |
| v4-seq-recurrence | sequence | solved-unverified | 0.05s | 61 KiB | recurrence | sequence linear recurrence |
| v4-seq-poly3 | sequence | solved-unverified | 0.04s | 61 KiB | poly3 | sequence polynomial degree 3 |
| v4-seq-prime-gaps-101 | sequence | solved-unverified | 0.04s | 61 KiB | prime gaps offset 101 | sequence prime gaps |
| v4-seq-prime-arith | sequence | solved-unverified | 0.02s | 61 KiB | prima + aritmetika | sequence prime+arithmetic |
| v4-combo-b64-vig | combo | solved-unverified | 21.83s | 150 KiB | b64(vigenere) | vigenere crack key=bulvil |
| v4-combo-hex-xor-caesar | combo | failed | 0.37s | 44 KiB | caesar(hex(xor)) | recursive decode: caesar shift 5 -> hex+xor repeating key=b'n}~w\x7f{:o' |
| v4-math-quadratic | combo | solved-verified | 0.00s | 4 KiB | kuadrat koefisien baru | quadratic |
| v4-math-linear | combo | solved-verified | 0.00s | 3 KiB | linear | linear equation |
| v4-aes-ecb | combo | solved-verified | 0.04s | 10 KiB | AES-ECB kunci diberikan | aes-ecb |
| v4-ecdlp | combo | solved-verified | 0.67s | 1 KiB | ECDLP kecil | ecc bsgs |
| v4-debug-typo | combo | solved-unverified | 0.03s | 67 KiB | typo nama variabel | debugger |
| v4-morse | combo | solved-unverified | 0.03s | 11 KiB | morse | recursive decode: morse |

## Tabel hidden

| Soal | Kategori | Status | Waktu | Memori | Catatan | Detail |
|---|---|---|---|---|---|---|
| hidden-vig-0 | hidden-vigenere | failed | 22.61s | 294 KiB | kunci 20 | vigenere crack key=hiddenkeblongerthani |
| hidden-vig-1 | hidden-vigenere | solved-unverified | 23.25s | 258 KiB | kunci 18 | vigenere crack key=kuncirahasiahidden |
| hidden-xor-0 | hidden-xor | solved-unverified | 12.34s | 589 KiB | kunci 18 | xor repeating key=b'hiddenxorkey123456' |
| hidden-xor-1 | hidden-xor | solved-unverified | 14.89s | 1228 KiB | kunci 16 | xor repeating key=b'rahasiahiddenkey' |
| hidden-layered-0 | hidden-layered | failed | 0.11s | 40 KiB | hex->caesar7->b64 | recursive decode: caesar shift 9 |
| hidden-layered-1 | hidden-layered | solved-verified | 0.59s | 45 KiB | b64->atbash->hex | recursive decode: hex -> atbash -> base64 |
| hidden-rsa-fermat | hidden-rsa | solved-verified | 1.07s | 2 KiB | Fermat hidden | rsa fermat factorization |
| hidden-hastad | hidden-rsa | solved-verified | 0.00s | 1 KiB | Hastad hidden | rsa hastad broadcast |
| hidden-seq-trib | hidden-sequence | solved-unverified | 0.05s | 61 KiB | tribonacci hidden | sequence tribonacci |
| hidden-seq-fact | hidden-sequence | solved-unverified | 0.06s | 89 KiB | faktorial hidden | sequence factorial |
| hidden-combo | hidden-combo | solved-unverified | 0.03s | 21 KiB | b64(caesar) | recursive decode: base64 -> caesar shift 9 |
| hidden-morse | hidden-combo | solved-unverified | 0.03s | 11 KiB | morse hidden | recursive decode: morse |

## Per kategori

- combo: 4 verified, 3 unverified, 1 failed
- hidden-combo: 0 verified, 2 unverified, 0 failed
- hidden-layered: 1 verified, 0 unverified, 1 failed
- hidden-rsa: 2 verified, 0 unverified, 0 failed
- hidden-sequence: 0 verified, 2 unverified, 0 failed
- hidden-vigenere: 0 verified, 1 unverified, 1 failed
- hidden-xor: 0 verified, 2 unverified, 0 failed
- layered: 5 verified, 3 unverified, 0 failed
- rsa: 5 verified, 0 unverified, 3 failed
- sequence: 0 verified, 8 unverified, 0 failed
- vigenere: 0 verified, 6 unverified, 2 failed
- xor: 0 verified, 6 unverified, 2 failed

## Android / Termux

Uji Termux ARM64 asli BELUM dilakukan (tidak tersedia di mesin ini). Script `benchmarks/termux_test.py` mencatat waktu/RAM/CPU/versi Python; subset rlimit ala HP dijalankan terpisah dan dilaporkan di laporan V4.

## Catatan jujur

- Kegagalan tidak dihapus, solver tidak dituning ke soal V4/hidden.
- RSA kuat harus gagal; yang dinilai kegagalan cepat dan jujur.
