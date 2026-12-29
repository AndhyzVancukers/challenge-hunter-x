# Audit V4.1 sebelum V4.2 (2026-12-30)

Basis: commit `870146b`, 91 tes unit lolos (`-W error::ResourceWarning`,
16,9 detik, Python 3.12.3 mesin ini), CI hijau Python 3.11/3.12.

## Temuan

1. **Verification Engine (V4) sehat tetapi sempit.** Verified hanya dengan
   8 jenis proof independen; pola flag bukan bukti; hanya jawaban teratas
   boleh verified; dekode eksak tak koheren diturunkan. Celah: belum ada
   proof berbasis struktur/checksum file (PNG/ZIP/JSON), sehingga XOR
   biner yang benar tidak pernah bisa verified walau buktinya kuat, dan
   sebaliknya skor teks adalah satu-satunya penentu kandidat biner.
2. **XOR biner lemah.** `classify_plain_bytes` memberi bonus magic header
   dan flag, tetapi tidak memvalidasi CRC/struktur; seed known-plaintext
   hanya `flag{`/`ctf{`, bukan header PNG/ZIP/JSON. Benchmark V4: XOR PNG
   dan JSON terstruktur gagal. `solve_xor_single` hanya menerima hasil
   UTF-8, jadi single-byte XOR atas file biner tidak pernah ditemukan.
3. **Vigenere tanpa batas waktu.** Kunci s.d. 24, IC+Kasiski+chi-squared+
   hill-climb+n-gram, kandidat alternatif sudah dikembalikan (top 5).
   Celah: tidak ada deadline/memori eksplisit; soal kunci panjang bisa
   6–23 detik. Kasiski hanya trigram.
4. **Sequence sudah luas** (aritmetika, geometri, kuadrat, Fibonacci,
   prima, prime gaps offset, polinomial derajat 3, alternating,
   rekurensi orde-2, Tribonacci, faktorial+offset, prima+aritmetika;
   ambiguitas dinyatakan; tidak pernah verified). Celah: rekurensi
   orde-3 umum, pangkat (kuadrat/kubik+offset), pola campuran
   eksponensial+linear belum ada.
5. **Benchmark V4** 48+12 hidden, FALSE_VERIFIED=0. Belum ada pemisahan
   development/hidden yang eksplisit per dataset dan belum ada
   CHANGELOG.md.
6. **Android**: Termux ARM64 asli belum pernah teruji (mesin ini x86_64,
   Python 3.12 saja; 3.11 teruji CI; 3.13/3.14 tidak tersedia di sini).
   Inti stdlib, dependensi opsional (RapidOCR/Pillow/SymPy) runtime-
   detected dan tidak merusak instalasi minimal.

## Rencana perubahan file V4.2

- `chx/proof.py` (baru): validator struktur/checksum PNG (signature,
  chunk, CRC32 tiap chunk, IHDR/IEND), ZIP (local header, central
  directory, CRC32 isi via zipfile), JSON (parse penuh + struktur);
  `structural_proof(data)` mengembalikan bukti terkuat yang sah.
- `chx/models.py`: tambah proof `structural-checksum` (CRC sah =
  bukti independen; parse JSON saja BUKAN bukti verified).
- `chx/solvers/cipher.py`: XOR seed header PNG/ZIP/JSON + validasi
  struktur dalam evaluasi; verified hanya bila CRC sah; single-byte
  XOR menerima biner terstruktur; Vigenere deadline + Kasiski 4-gram.
- `chx/solvers/programming.py`: rekurensi orde-3, kuadrat/kubik+offset,
  eksponensial+linear; tetap unverified + ambiguitas.
- `tests/test_v4_2.py`: tes tiap perubahan, termasuk flag salah format
  valid dan PNG/ZIP rusak tidak boleh verified.
- `benchmarks/generate_v4_2.py`, `run_v4_2.py`, `RESULTS_V4_2.md`:
  development vs hidden, seed independen, expected answer independen.
- `CHANGELOG.md`, `README.md`: dokumentasi + instruksi Termux.
- Tidak menyentuh API/CLI/MCP/database selain yang perlu; tidak push
  tanpa persetujuan Andhy.
