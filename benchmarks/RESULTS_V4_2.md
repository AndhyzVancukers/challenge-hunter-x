# Benchmark V4.2 — development + hidden (2026-12-30)

Generator independen seed baru (`generate_v4_2.py`), expected answer
independen, FALSE_VERIFIED dihitung terpisah. Development seed 42042;
hidden seed 987654 dijalankan sekali di akhir, tidak dipakai tuning.
Mesin x86_64 Python 3.12.3 — BUKAN Termux ARM64 asli.

## Hasil persis

- **Development 34 soal: 13 solved-verified, 15 solved-unverified,
  6 failed, FALSE_VERIFIED=0**, total 229,1 detik, RSS maks 18.700 KiB.
- **Hidden 18 soal: 7 solved-verified, 7 solved-unverified, 4 failed,
  FALSE_VERIFIED=0**, total 120,6 detik, RSS maks 18.520 KiB.
- Unit test: **104 lolos** (91 lama + 13 baru V4.2),
  `-W error::ResourceWarning`, 37,4 detik.
- Subset ala HP (`termux_test.py`, mesin ini): 12 soal, 8 verified,
  1 unverified, 3 failed, FALSE_VERIFIED=0, 26,9 detik, RSS 17.144 KiB.

## Berhasil

- Proof Engine struktural: XOR PNG/ZIP dengan CRC sah kini
  solved-verified (`structural-checksum`); PNG/ZIP rusak dan JSON
  parse-saja tidak pernah verified. Dev PNG 2/3, ZIP 2/3 verified;
  hidden PNG 1/2, ZIP 2/2 verified.
- XOR JSON terstruktur ketemu (unverified jujur) dev 2/2, hidden 1/1.
- Vigenere kunci 8/12/16/20 (dev) dan 14/18 (hidden), Inggris dan
  Indonesia: semua terpecahkan, unverified, deadline 15 detik.
- Cipher berlapis termasuk reverse: dev 5/6, hidden 2/3.
- Deret: dev 6/6, hidden 3/3 (termasuk eksponensial+linear,
  faktorial, Tribonacci), selalu unverified + ambiguitas.
- RSA Fermat dan kuadrat tanpa koefisien eksplisit: verified.
- FALSE_VERIFIED tetap 0 di dev dan hidden.

## Belum berhasil (tidak dihapus)

- XOR teks pendek kunci panjang (13–17 byte, ~110 karakter): dev 2/4,
  hidden 1/2. Data per kolom terlalu sedikit.
- XOR PNG kunci 14 dan ZIP kunci 11 (dev), PNG kunci 10 (hidden)
  gagal: seed header tidak menutup seluruh kunci.
- Satu cipher berlapis dev dan satu hidden gagal.
- RSA kuat 1024-bit gagal jujur ~3,1 detik di kedua dataset.
- Performa: soal XOR/Vigenere 7–19 detik di mesin ini; di HP ARM64
  kemungkinan lebih lambat. Ini kelemahan nyata V4.2.

## Android / Termux

Termux ARM64 asli BELUM teruji. Python 3.11/3.12 teruji CI; 3.13/3.14
tidak tersedia di mesin ini dan belum diklaim. Inti stdlib, tanpa
layanan berbayar, dependensi opsional runtime-detected.

Instalasi dan pengujian di HP:

```bash
pkg update && pkg upgrade -y
pkg install git python -y
git clone https://github.com/AndhyzVancukers/challenge-hunter-x.git
cd challenge-hunter-x
python --version
python -m unittest discover tests
python benchmarks/termux_test.py
```
