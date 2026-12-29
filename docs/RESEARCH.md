# Riset repositori — Tahap 1 (2026-12-29)

Repo yang benar-benar diperiksa isinya (clone read-only, tidak ada kode asing dijalankan):

| Repo | Isi | Lisensi | Dependensi | Keputusan |
|---|---|---|---|---|
| rmjohnson12/ctf_agents | Framework multi-agent Python untuk CTF: coordinator, spesialis crypto/web/pwn/forensics/blockchain/dll, playbook deterministik, recovery loop terbatas | MIT | Python, extras opsional (pwntools, z3, fpylll, web3) | Ambil pola arsitekturnya (klasifikasi → spesialis → bukti → verifikasi). Framework tidak diinstall; extras berat, butuh persetujuan |
| Awarexone/Agentic-Bug-Hunter (web3/) | Rantai markdown metodologi smart-contract hunting dari laporan Immunefi | MIT | Tidak ada (markdown) | Referensi metodologi web3; sudah jadi skill web3_bug_hunter |
| insecrez/Bug-bounty-Writeups | Awesome-list tools + writeup bug bounty web | Tidak jelas di repo | Tidak ada (README) | Referensi kategori recon/bug class; sudah jadi skill bug_bounty_writeups |

Kesimpulan fondasi:
- Python stdlib saja untuk inti (hemat komputasi, jalan di Termux ARM64 tanpa build native).
- SymPy/Z3/pwntools sebagai extras opsional yang dideteksi saat runtime; ketiadaan mereka dilaporkan sebagai celah nyata, bukan error diam-diam.
- SQLite bawaan Python untuk menyimpan solusi dan metode yang berhasil.
- Verifikasi wajib: solusi hanya "verified" bila uji otomatis lolos (flag pattern, round-trip, atau assert), mengikuti pola ctf_agents.
- MCP/HTTPS API: tahap lanjut, setelah solver lokal terbukti.
