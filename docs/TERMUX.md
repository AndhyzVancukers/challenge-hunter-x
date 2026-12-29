# CHALLENGE HUNTER X di Termux (Android ARM64)

Inti proyek ini Python stdlib saja, jadi jalan di Termux tanpa build native
dan tanpa API berbayar. Panduan ini tidak mengasumsikan akses filesystem HP
di luar folder Termux sendiri.

## Pasang

```bash
pkg update
pkg install python git
git clone https://github.com/AndhyzVancukers/challenge-hunter-x
cd challenge-hunter-x
python -m unittest discover tests
```

## Pakai CLI

```bash
python -m chx.cli solve "khoor zruog"
python -m chx.cli solve "ZmxhZ3tiYXNlNjRfd29ya3N9"
python -m chx.cli sequence "2,4,8,16"
python -m chx.cli backends
```

## API lokal di HP

```bash
python -m chx.cli serve            # http://127.0.0.1:8765, hanya di HP ini
```

Dari aplikasi/terminal lain di HP yang sama:

```bash
curl http://127.0.0.1:8765/health
curl -X POST http://127.0.0.1:8765/solve -d '{"text":"khoor zruog"}'
```

Dengan token (wajib bila bind bukan 127.0.0.1):

```bash
export CHX_API_TOKEN='ganti-dengan-token-acak-panjang'
python -m chx.cli serve --host 0.0.0.0 --port 8765
curl -X POST http://<ip-hp>:8765/solve -H "X-API-Key: $CHX_API_TOKEN" \
  -d '{"text":"khoor zruog"}'
```

## MCP (stdio)

```bash
python -m chx.cli mcp
```

Server membaca JSON-RPC 2.0 per baris dari stdin (subset MCP minimal:
initialize, tools/list, tools/call). Arahkan client MCP yang mendukung
transport stdio ke perintah itu.

## OCR opsional

```bash
pkg install tesseract
python -m chx.cli screenshot soal.png
```

Tanpa tesseract, screenshot solver melaporkan OCR tidak tersedia apa
adanya; solver teks tetap jalan penuh.

## Batasan jujur

- AES murni Python lambat (terukur ±17,5 KB/detik di mesin desktop);
  di HP lebih lambat lagi. Cukup untuk soal CTF kecil, bukan file besar.
- RapidOCR berat untuk HP (model + onnxruntime); di Termux pakai
  tesseract saja. Token Base64 di gambar juga rawan salah baca
  huruf besar/kecil oleh OCR mana pun.
- SymPy/Z3 opsional dan mungkin berat/gagal dipasang di Termux;
  tanpa mereka solver inti tetap jalan, `backends` melaporkan statusnya.
- Jangan expose API ke internet tanpa token DAN HTTPS
  (`serve --cert cert.pem --key key.pem`). HTTP polos + tanpa token
  hanya aman di 127.0.0.1. API ini tidak punya rate-limit bawaan.
- Debugging agent menjalankan kode Python di subprocess terbatas, tapi
  bukan sandbox keamanan: hanya jalankan kode CTF/lab atau kodemu sendiri.
