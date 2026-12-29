# CHALLENGE HUNTER X V4.1 — SQLite Lifecycle Fix

Perbaikan peringatan `ResourceWarning: unclosed database in sqlite3.Connection`.
Hasil benchmark V4 tidak diubah; tidak ada fitur V4 dihapus.

## Audit jalur Store

Pembuat `Store` yang ditemukan (grep seluruh repo):

| Lokasi | Sebelum | Sesudah |
|---|---|---|
| `chx/api.py` `make_server` | Store bersama thread request, tidak pernah ditutup | Dimiliki server; ditutup di `server_close()` setelah shutdown, tidak per request. Gagal buat server menutup Store |
| `chx/mcp_server.py` `serve_stdio` | Tidak ditutup | `try/finally`, ditutup saat stdin habis/exception |
| `chx/cli.py` solve | `Store(args.db)` inline, bocor | `with Store(...)` |
| `chx/cli.py` screenshot | `Store(args.db)` inline, bocor | `with Store(...)` |
| `tests/test_stage1.py` | Tidak ditutup | `with Store(...)` |

`chx/coordinator.py` dan `chx/solvers/screenshot.py` menerima `store`
sebagai argumen dan tidak memilikinya; kepemilikan dinyatakan di docstring
`Store`. Screenshot solver sendiri tidak membuat Store.

## Perubahan

- `chx/store.py`: `close()` idempoten dan thread-safe (lock yang sama
  dengan save/history, jadi menunggu operasi berjalan), properti
  `closed`, `__enter__`/`__exit__` (menutup juga saat exception),
  operasi setelah tutup menimbulkan `ValueError` jelas, kegagalan
  inisialisasi skema menutup koneksi sebelum raise.
- `chx/api.py`: subclass server `_Server` dengan `server_close()`
  menutup Store di `finally`; koneksi tidak ditutup per request agar
  request thread lain aman.
- `chx/mcp_server.py`: loop dipisah ke `_serve_loop`, Store ditutup
  di `finally`.
- `chx/cli.py`: solve dan screenshot memakai context manager.
- `tests/test_v4_1.py`: 7 tes baru — close, close dua kali, context
  manager, exception di dalam context, tanpa ResourceWarning
  (warnings-as-errors + gc.collect), API server_close menutup Store
  dan idempoten, MCP serve_stdio menutup Store.

## Bukti pengujian

```
python3 -W error::ResourceWarning -m unittest discover tests
Ran 91 tests in 17.274s — OK
```

84 tes V4 + 7 tes V4.1, tanpa ResourceWarning.

## Benchmark Android subset

`python3 benchmarks/termux_test.py` di mesin ini (x86_64, Python 3.12.3,
BUKAN Termux ARM64 asli): subset 12 soal, 8 solved-verified,
1 solved-unverified, 3 failed, FALSE_VERIFIED=0, total 17,9 detik,
RSS maks 16716 KiB. Sama dengan subset V4; tidak ada regresi.
Uji Termux asli tetap menunggu dijalankan Andhy di HP.
