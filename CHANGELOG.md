# Changelog

## V4.2 (2026-12-30, belum di-push — menunggu persetujuan Andhy)
- Proof Engine struktural (`chx/proof.py`): validasi PNG (signature,
  chunk, CRC32, IHDR/IEND), ZIP (central directory + CRC entri),
  JSON (format saja, bukan bukti verified). Proof baru
  `structural-checksum`.
- XOR: seed header PNG/ZIP/JSON, seed `flag{` pada offset tak
  diketahui, penalti magic-tanpa-CRC, single-byte XOR biner
  terstruktur, hill-climb 256 byte untuk data pendek.
- Vigenere: Kasiski trigram+4-gram, deadline waktu dinding 15 detik,
  panjang kunci paling menjanjikan dicoba dulu.
- Sequence: pangkat+offset, eksponensial+linear berkoefisien,
  rekurensi linear orde-3 umum; tetap unverified + ambiguitas.
- Recursive decoder: transformasi reverse deterministik.
- Coordinator: kuadrat tanpa koefisien eksplisit (`x^2-15x+54=0`).
- Benchmark V4.2 development 34 + hidden 18, FALSE_VERIFIED=0;
  104 unit test. Detail `benchmarks/RESULTS_V4_2.md`,
  audit `benchmarks/AUDIT_V4_2.md`.

## V4.1
- SQLite lifecycle: `Store.close()` idempoten, context manager,
  penutupan di API/MCP/CLI, 91 tes tanpa ResourceWarning.

## V4
- Verification Engine: verified hanya dengan proof independen,
  FALSE_VERIFIED=0 pada 48+12 soal.

## V3
- Benchmark generalisasi 36 soal seed baru; ditemukan 4 verified semu.

## V2
- Hastad eksak, recursive cipher, Vigenere/XOR crack, deret diperluas.

## V1
- Fondasi modular, solver cipher/crypto/math/forensics, benchmark 20.
