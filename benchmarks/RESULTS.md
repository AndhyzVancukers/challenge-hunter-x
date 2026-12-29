# Hasil benchmark uji lapangan — 20 soal campuran

Dijalankan 2026-12-29 dengan `.venv/bin/python benchmarks/run.py`
(RapidOCR tersedia). Generator independen (`benchmarks/generate.py`,
seed 20261229) membuat soal dan jawaban; solver hanya menerima input
soal lewat API publik proyek. Timeout 30 detik per soal. Solver tidak
diubah untuk menaikkan skor.

**Skor: 12 solved-verified, 2 solved-unverified, 6 failed, 0 unavailable**
dari 20 soal. Total waktu solver 38,6 detik, 30 detik di antaranya soal
RSA kuat yang timeout. Di python sistem tanpa OCR, soal screenshot
tercatat `unavailable` (terverifikasi terpisah), bukan failed.

| Soal | Kategori | Status | Waktu | Detail |
|---|---|---|---|---|
| cipher-caesar | cipher | solved-verified | 0,03s | caesar shift 7 |
| cipher-layered-b64-caesar | cipher | failed | 0,00s | berhenti di lapisan caesar: `kqfl{qfdjwji_...}` |
| cipher-hex-xor | cipher | solved-verified | 0,00s | xor single-byte 0x5a |
| cipher-morse | cipher | solved-unverified | 0,00s | morse benar, tanpa bukti verifikasi |
| cipher-vigenere-nokey | cipher | failed | 0,00s | hanya kandidat caesar |
| cipher-xor-repeating | cipher | failed | 0,00s | xor kunci berulang tidak ditangani |
| rsa-small-factor | rsa | solved-verified | 0,00s | faktor kecil |
| rsa-fermat | rsa | solved-verified | 0,13s | fermat |
| rsa-wiener | rsa | solved-verified | 0,62s | wiener |
| rsa-hastad | rsa | failed | 0,00s | bug solver, lihat analisis |
| rsa-strong-1024 | rsa | failed | 30,00s | timeout, gagal jujur tapi lambat |
| aes-ecb-key-given | aes-ecc | solved-verified | 0,01s | aes-ecb |
| ecc-ecdlp-small | aes-ecc | solved-verified | 0,21s | k ditemukan, k*G == Q |
| sequence-primes | math | failed | 0,01s | pola prima tidak dikenal |
| quadratic-equation | math | solved-verified | 0,00s | akar 1 dan 3 |
| forensics-appended-flag | forensics | solved-verified | 0,00s | magic + strings |
| screenshot-flag | screenshot | solved-verified | 7,49s | RapidOCR membaca flag persis |
| reverse-elf | reverse | solved-verified | 0,03s | flag + NX=True |
| debug-fixable | debugging | solved-verified | 0,06s | fix `true`→`True` jalan ulang |
| debug-index-error | debugging | solved-unverified | 0,02s | diagnosis benar, tanpa auto-fix |

Per kategori: cipher 2 verified + 1 unverified dari 6; rsa 3 dari 5;
aes-ecc 2 dari 2; math 1 dari 2; forensics/screenshot/reverse 3 dari 3;
debugging 1 verified + 1 unverified dari 2.

## Analisis kelemahan

1. **Bug Hastad (paling serius).** CRT benar menghasilkan m³, tetapi
   `_int_nth_root` memakai akar float untuk x < 10^300; pada m³ 187
   digit presisi float hilang dan kandidat ±2 tidak pernah kena.
   Serangan yang diklaim ada ternyata gagal pada ukuran flag realistis.
   Tes unit lama lolos karena pesannya kecil.
2. **Tidak ada pemecahan berlapis.** Coordinator satu tembakan: base64
   yang isinya caesar berhenti sebagai teks caesar. Soal CTF nyata
   sering berlapis, ini kegagalan paling umum yang terlihat.
3. **Cipher klasik tanpa kunci belum ada.** Vigenère tanpa kunci dan XOR
   kunci berulang gagal total; padahal keduanya standar CTF dan bisa
   dipecahkan statistik (IC/kasiski + frekuensi per kolom).
4. **RSA kuat membakar waktu.** Pollard rho 5 polinomial × 500 ribu
   langkah pada n 1024-bit berjalan jauh melewati 30 detik sebelum
   menyerah. Gagalnya jujur, tetapi batas iterasi tidak diterjemahkan
   menjadi batas waktu yang masuk akal untuk pengguna.
5. **Deret hanya 4 pola.** Prima dan pola lain di luar
   aritmetika/geometri/kuadrat/Fibonacci tidak dikenali.
6. **Screenshot lambat dan pesan backend basi.** OCR 7,5 detik per
   gambar (muat model RapidOCR tiap proses). Pesan "OCR tidak tersedia"
   di python sistem masih menyebut tesseract/pytesseract saja, tidak
   menyebut RapidOCR yang kini didukung.
7. **Morse dan diagnosis debug tanpa verifikasi.** Jawaban benar tetapi
   tidak ada bukti uji, sesuai desain; skor unverified memang tempatnya.

## Rekomendasi perbaikan, terurut nilai

1. Perbaiki `_int_nth_root` dengan akar integer Newton/binary search
   untuk semua ukuran, tambah tes Hastad ukuran flag. Kecil, menutup
   bug nyata.
2. Solver berlapis rekursif di coordinator: hasil dekode yang masih
   terlihat seperti cipher/encoding dimasukkan lagi ke solver dengan
   batas kedalaman dan skor bahasa sebagai rem.
3. Vigenère dan XOR berulang tanpa kunci via index of coincidence +
   analisis frekuensi per kolom.
4. Batas waktu dinding untuk serangan RSA (deadline, bukan hanya
   iterasi), dan Pollard rho batched-gcd agar lebih cepat per langkah.
5. Cache model OCR per proses dan perbarui pesan backend tidak tersedia.
6. Pola deret tambahan (prima, faktorial, pangkat) — nilai rendah,
   kerjakan terakhir.
