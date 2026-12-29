# Hasil benchmark V3 — generalisasi & stress test

Generator independen seed BARU 20270115, 36 soal baru, tidak memakai
ulang soal/paragraf V1/V2. Verifikasi independen: status ditentukan
jawaban generator, bukan klaim solver. Timeout 30 detik/soal.
Total waktu solver 57.0 detik, memori puncak per soal
terbesar 1127 KiB (tracemalloc), RSS proses maks 17268 KiB.
Audit pendahulu: `benchmarks/AUDIT_V3.md`.

**Skor V3: 17 solved-verified, 2 solved-unverified, 17 failed, 0 unavailable dari 36**

## Per kategori

- combo-v3: 3 solved-verified, 0 solved-unverified, 3 failed, 0 unavailable dari 6
- layered-v3: 4 solved-verified, 0 solved-unverified, 2 failed, 0 unavailable dari 6
- rsa-v3: 3 solved-verified, 0 solved-unverified, 3 failed, 0 unavailable dari 6
- sequence-v3: 2 solved-verified, 0 solved-unverified, 4 failed, 0 unavailable dari 6
- vigenere-v3: 1 solved-verified, 2 solved-unverified, 3 failed, 0 unavailable dari 6
- xor-v3: 4 solved-verified, 0 solved-unverified, 2 failed, 0 unavailable dari 6

## Perbandingan

| Benchmark | Skor |
|---|---|
| V1 (20 soal) | 12 verified, 2 unverified, 6 failed |
| V2 (45 soal, termasuk soal lama) | 41 verified, 3 unverified, 1 failed |
| V3 (36 soal baru, seed baru) | 17 solved-verified, 2 solved-unverified, 17 failed, 0 unavailable dari 36 |

V3 sengaja lebih sulit dan tidak dikenal solver; skornya tidak
sebanding langsung dengan V2 dan tidak diklaim sebagai peningkatan.

## Tabel V3

| Soal | Kategori | Status | Waktu | Memori | Catatan soal | Detail |
|---|---|---|---|---|---|---|
| v3-rsa-close-512 | rsa-v3 | failed | 5.06s | 1127 KiB | prima acak 256-bit (mungkin tidak dekat) | terbaik: gagal: tidak ada serangan parameter-lemah yang berhasil |
| v3-rsa-fermat-768 | rsa-v3 | solved-verified | 1.12s | 3 KiB | Fermat celah lebih lebar | rsa fermat factorization |
| v3-rsa-wiener-640 | rsa-v3 | solved-verified | 3.15s | 3 KiB | Wiener d 80-bit, modulus 640-bit | rsa wiener |
| v3-hastad-long | rsa-v3 | solved-verified | 0.00s | 2 KiB | Hastad pesan panjang | rsa hastad broadcast |
| v3-rsa-smallfactor | rsa-v3 | failed | 3.17s | 2 KiB | satu faktor ~20-bit | terbaik: gagal: tidak ada serangan parameter-lemah yang berhasil |
| v3-rsa-strong-2048 | rsa-v3 | failed | 3.28s | 3 KiB | RSA kuat 2048-bit: harus gagal jujur | terbaik: gagal: tidak ada serangan parameter-lemah yang berhasil |
| v3-layered-1 | layered-v3 | solved-verified | 0.19s | 68 KiB | caesar5->b64->hex | recursive decode: hex -> base64 -> caesar shift 5 |
| v3-layered-2 | layered-v3 | solved-verified | 0.04s | 25 KiB | atbash->hex->b64 | recursive decode: base64 -> hex -> atbash |
| v3-layered-3 | layered-v3 | failed | 0.02s | 12 KiB | b64->rot13->url | terbaik: GteoG3a2T19zFEssjtCrEgU9 |
| v3-layered-4 | layered-v3 | failed | 0.06s | 33 KiB | hex->caesar5->b32 | terbaik: fkagzv3^kayered^4/ |
| v3-layered-5 | layered-v3 | solved-verified | 0.06s | 28 KiB | binary->b64 | recursive decode: base64 -> binary |
| v3-layered-6 | layered-v3 | solved-verified | 0.25s | 43 KiB | rot13->atbash->b64->hex | recursive decode: hex -> base64 -> atbash -> rot13 |
| v3-vig-short-en | vigenere-v3 | solved-unverified | 1.99s | 90 KiB | kunci 4, teks 140 char | vigenere crack key=boat |
| v3-vig-long-en | vigenere-v3 | failed | 4.89s | 75 KiB | kunci 7, teks 591 char | terbaik: A smahl worksdop near phe harbkur repaers woodan boats bor fisharmen w |
| v3-vig-id | vigenere-v3 | solved-verified | 3.91s | 54 KiB | kunci 5, teks 309 char | vigenere crack key=pasar |
| v3-vig-id-long | vigenere-v3 | solved-unverified | 6.75s | 105 KiB | kunci 6, teks 563 char | vigenere crack key=sungai |
| v3-vig-longkey | vigenere-v3 | failed | 4.18s | 54 KiB | kunci 16, teks 317 char | KLAIM VERIFIED SEMU: solver verified, verifikasi independen gagal |
| v3-vig-verylongkey | vigenere-v3 | failed | 7.13s | 112 KiB | kunci 18, teks 591 char | terbaik: D kmafl workshcp skag wze hurbour redanxs lrgdeh boats fof fnyhtueen q |
| v3-xor-en | xor-v3 | solved-verified | 0.75s | 89 KiB | kunci 4 byte, plain 311 byte | xor repeating key=b'dock' |
| v3-xor-id | xor-v3 | solved-verified | 0.72s | 85 KiB | kunci 5 byte, plain 297 byte | xor repeating key=b'pasar' |
| v3-xor-binary | xor-v3 | failed | 0.78s | 139 KiB | kunci 3 byte, plain 768 byte | terbaik: 62686f616g6e646h666e63656h64606g797i707d7d777i797d70747975737f764h434e |
| v3-xor-short | xor-v3 | solved-verified | 0.36s | 43 KiB | kunci 3 byte, plain 39 byte | xor repeating key=b'key' |
| v3-xor-longkey | xor-v3 | failed | 0.86s | 205 KiB | kunci 17 byte, plain 313 byte | KLAIM VERIFIED SEMU: solver verified, verifikasi independen gagal |
| v3-xor-flagonly | xor-v3 | solved-verified | 0.20s | 41 KiB | kunci 2 byte, plain 27 byte | recursive decode: hex+xor single-byte key 0x7a |
| v3-seq-squares-offset | sequence-v3 | solved-verified | 0.06s | 653 KiB | kuadrat offset | sequence quadratic |
| v3-seq-prime-gaps-big | sequence-v3 | failed | 0.02s | 62 KiB | prime gaps mulai 31 | terbaik: (kosong) |
| v3-seq-alt-geom | sequence-v3 | failed | 0.02s | 62 KiB | alternating geometri/konstan | terbaik: (kosong) |
| v3-seq-recurrence3 | sequence-v3 | failed | 0.02s | 62 KiB | tribonacci | terbaik: (kosong) |
| v3-seq-factorial-ish | sequence-v3 | failed | 0.02s | 62 KiB | faktorial | terbaik: (kosong) |
| v3-seq-ambiguous | sequence-v3 | solved-verified | 0.02s | 62 KiB | geometri vs polinomial ambigu | sequence geometric |
| v3-combo-1 | combo-v3 | failed | 0.28s | 69 KiB | b64(vigenere) | KLAIM VERIFIED SEMU: solver verified, verifikasi independen gagal |
| v3-combo-2 | combo-v3 | failed | 7.61s | 146 KiB | caesar(hex(xor)) | KLAIM VERIFIED SEMU: solver verified, verifikasi independen gagal |
| v3-combo-3 | combo-v3 | solved-verified | 0.00s | 4 KiB | kuadrat koefisien baru | quadratic |
| v3-combo-4 | combo-v3 | failed | 0.02s | 68 KiB | typo nama variabel | terbaik: (kosong) |
| v3-combo-5 | combo-v3 | solved-verified | 0.00s | 9 KiB | caesar shift 19 | recursive decode: caesar shift 19 |
| v3-combo-6 | combo-v3 | solved-verified | 0.04s | 62 KiB | rekurensi 2a-1 | sequence linear recurrence |

## Subset batas sumber daya ala HP (bukan Termux asli)

12 soal pertama dijalankan ulang di subprocess dengan
`resource.setrlimit`: memori virtual 512 MiB, CPU 10 detik, wall
timeout 15 detik. Ini menyerupai batas HP, BUKAN pengujian Android
Termux ARM64 asli — lingkungan itu tidak tersedia di mesin ini dan
uji aslinya belum dilakukan.

| Soal | Status subset | Waktu | Detail |
|---|---|---|---|
| v3-rsa-close-512 | failed | 6.17s |  |
| v3-rsa-fermat-768 | solved-verified | 1.35s | rsa fermat factorization |
| v3-rsa-wiener-640 | solved-verified | 1.60s | rsa wiener |
| v3-hastad-long | solved-verified | 1.17s | rsa hastad broadcast |
| v3-rsa-smallfactor | failed | 1.55s |  |
| v3-rsa-strong-2048 | failed | 2.37s |  |
| v3-layered-1 | solved-verified | 1.23s | recursive decode: hex -> base64 -> caesar shift 5 |
| v3-layered-2 | solved-verified | 1.18s | recursive decode: base64 -> hex -> atbash |
| v3-layered-3 | failed | 1.23s |  |
| v3-layered-4 | failed | 1.20s |  |
| v3-layered-5 | solved-verified | 1.20s | recursive decode: base64 -> binary |
| v3-layered-6 | solved-verified | 1.23s | recursive decode: hex -> base64 -> atbash -> rot13 |

Untuk uji Termux asli di HP Andhy:
`pkg install python git && git clone https://github.com/AndhyzVancukers/challenge-hunter-x && cd challenge-hunter-x && python benchmarks/run_v3.py`
lalu bandingkan tabelnya dengan hasil di atas.

## Catatan jujur

- Kegagalan tidak dihapus dan tidak dituning ke soal V3.
- RSA kuat 2048-bit memang harus gagal; yang dinilai adalah
  kegagalan cepat dan jujur.
- Klaim verified solver yang tidak lolos verifikasi independen
  dicatat failed sebagai klaim semu bila terjadi.
