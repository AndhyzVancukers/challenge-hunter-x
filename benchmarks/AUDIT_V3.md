# Audit V2 — celah generalisasi (sebelum benchmark V3)

Audit statis atas implementasi V2 + 72 unit test, dilakukan sebelum
benchmark V3 dibuat. Tidak ada fitur ditambah/dihapus dari audit ini.

## Temuan utama

1. **Risiko overfit skor bahasa.** `chx/solvers/cipher.py` `_WORDS`
   memuat kata-kata khas paragraf benchmark V1/V2 ("hunter watches
   river waits secret signal appear dawn stone bridge..."). Skor
   n-gram karena itu ramah terhadap teks benchmark sendiri.
   Generalisasi ke teks Inggris lain dan bahasa Indonesia belum
   terbukti — V3 menguji keduanya dengan paragraf baru.
2. **Verified ≈ pola flag.** Coordinator menandai verified terutama
   dari pola `flag{}`/`ctf{}` di jawaban. Jawaban benar tanpa flag
   (Morse, Vigenère teks polos, diagnosis) tetap unverified, dan
   sebaliknya teks yang kebetulan berbentuk flag bisa terverifikasi
   semu. V3 memisahkan klaim solver dari verifikasi independen
   generator.
3. **Tes terlalu ramah di beberapa tempat.** Vigenère/XOR diuji
   dengan satu paragraf yang sama, kunci pendek (3–8), teks panjang.
   Deret diuji pola kanonis. Hastad diuji pesan flag. Belum ada:
   teks pendek, kunci lebih panjang dari 8, XOR data biner,
   transformasi berlapis urutan acak >3 lapis, RSA ukuran menengah
   dengan parameter campuran.
4. **Batas kunci 16.** Vigenère dan repeating XOR membatasi
   `max_key_len=16`; kunci lebih panjang gagal struktural.
5. **Classifier rapuh.** Kategori ditentukan regex sederhana;
   teks Vigenère yang kebetulan hex/base bisa salah rute. Input
   RSA harus persis pola `n= e= c=`.
6. **Deadline RSA** kini waktu dinding, tetapi metode yang tidak
   menghormati deadline di tengah loop besar masih bisa melewati
   anggaran pada modulus sangat besar.
7. **OCR** memuat model tiap proses (~7–10 dtk, RSS ratusan MB) —
   beban nyata untuk HP; belum teruji di Termux ARM64 asli.
8. **AES murni** ±17,5 KB/dtk: cukup CTF, bukan file besar.
9. **Benchmark lama** memakai generator yang sama dengan yang
   menginspirasi perbaikan V2, jadi skor 41/45 adalah batas atas
   optimistis, bukan estimasi generalisasi.

## Kesimpulan audit

V2 benar-benar memperbaiki bug yang ditemukan V1, tetapi bukti
generalisasinya lemah karena soal, paragraf, dan pola yang sama.
Benchmark V3 memakai seed baru, paragraf baru, bahasa Indonesia,
kunci lebih panjang, data biner, urutan transformasi acak, dan
verifikasi independen untuk mengukur itu apa adanya.
