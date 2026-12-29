"""HTTP API CHALLENGE HUNTER X memakai http.server stdlib saja.

Endpoint:
- GET  /health          -> {"ok": true, ...}
- POST /solve {text}    -> kategori + solusi terverifikasi/kandidat
- GET  /history         -> riwayat solusi dari SQLite

Keamanan (baca sebelum expose):
- Token opsional via env CHX_API_TOKEN; bila diset, semua endpoint kecuali
  /health wajib header X-API-Key yang cocok (perbandingan constant-time).
- Bila token TIDAK diset, server hanya bind 127.0.0.1 secara default dan
  siapa pun yang bisa mencapai port itu bisa memakai API tanpa autentikasi.
  Jangan bind ke 0.0.0.0 / expose ke internet tanpa token DAN HTTPS.
- HTTPS hanya bila sertifikat+key diberikan (ssl stdlib). Tanpa sertifikat
  ini HTTP polos: token dan soal terkirim terbuka di jaringan.
- Batas ukuran body dan timeout koneksi diterapkan; ini bukan pengganti
  rate-limit/reverse-proxy untuk pemakaian publik.
"""
import hmac
import json
import os
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .coordinator import solve
from .store import Store

MAX_BODY = 64 * 1024  # 64 KiB, cukup untuk teks soal
TIMEOUT = 10  # detik per koneksi


def result_to_dict(result):
    return {
        "category": result.challenge.category,
        "solutions": [
            {
                "method": s.method,
                "answer": s.answer,
                "explanation": s.explanation,
                "score": s.score,
                "verified": s.verified,
                "evidence": s.evidence,
            }
            for s in result.solutions[:10]
        ],
    }


def make_handler(store, token=None):
    class Handler(BaseHTTPRequestHandler):
        timeout = TIMEOUT
        server_version = "ChallengeHunterX/3"

        def log_message(self, *args):  # diam; jangan log soal/token
            pass

        def _send(self, code, payload):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self):
            if not token:
                return True
            given = self.headers.get("X-API-Key", "")
            return hmac.compare_digest(given, token)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, {"ok": True, "service": "challenge-hunter-x",
                                 "auth": bool(token)})
                return
            if not self._authorized():
                self._send(401, {"error": "unauthorized"})
                return
            if self.path == "/history":
                rows = store.history(limit=20) if store else []
                self._send(200, {"history": [
                    {"category": r[0], "method": r[1], "answer": r[2],
                     "verified": bool(r[3])} for r in rows]})
                return
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/solve":
                self._send(404, {"error": "not found"})
                return
            if not self._authorized():
                self._send(401, {"error": "unauthorized"})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                length = 0
            if length <= 0:
                self._send(400, {"error": "body kosong"})
                return
            if length > MAX_BODY:
                # Buang body (terbatas) agar klien tidak kena reset saat
                # masih mengirim, baru balas 413.
                remaining = min(length, 2 * 1024 * 1024)
                while remaining > 0:
                    chunk = self.rfile.read(min(remaining, 65536))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                self._send(413, {"error": f"body melebihi {MAX_BODY} byte"})
                return
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                text = data["text"]
                if not isinstance(text, str) or not text.strip():
                    raise ValueError
            except (ValueError, KeyError, UnicodeDecodeError):
                self._send(400, {"error": "JSON tidak valid; perlu {\"text\": \"...\"}"})
                return
            self._send(200, result_to_dict(solve(text, store=store)))

    return Handler


class _Server(ThreadingHTTPServer):
    """Server yang memiliki Store bersama semua thread request.
    Store ditutup hanya di server_close() (setelah shutdown), tidak
    pernah per request, agar request lain yang berjalan tidak kehilangan
    koneksi. server_close() idempoten mengikuti Store.close()."""

    chx_store = None

    def server_close(self):
        try:
            super().server_close()
        finally:
            if self.chx_store is not None:
                self.chx_store.close()


def make_server(host=None, port=8765, db="challenge_hunter_x.db",
                token=None, certfile=None, keyfile=None):
    """Buat server (belum serve). Default host 127.0.0.1.

    token None -> baca env CHX_API_TOKEN. HTTPS bila certfile diberikan.
    Pemanggil wajib shutdown() lalu server_close(); yang terakhir juga
    menutup Store.
    """
    if token is None:
        token = os.environ.get("CHX_API_TOKEN") or None
    if host is None:
        host = "127.0.0.1"
    store = Store(db) if db else None
    try:
        server = _Server((host, port), make_handler(store, token))
    except BaseException:
        if store is not None:
            store.close()
        raise
    server.chx_store = store
    server.daemon_threads = True
    if certfile:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=certfile, keyfile=keyfile)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
    server.chx_token_set = bool(token)
    server.chx_https = bool(certfile)
    return server


def serve(host=None, port=8765, db="challenge_hunter_x.db",
          certfile=None, keyfile=None):
    server = make_server(host, port, db, certfile=certfile, keyfile=keyfile)
    scheme = "https" if server.chx_https else "http"
    print(f"CHALLENGE HUNTER X API di {scheme}://{server.server_address[0]}:"
          f"{server.server_address[1]} (auth token: "
          f"{'ya' if server.chx_token_set else 'TIDAK - hanya lokal'})")
    if not server.chx_https:
        print("Peringatan: HTTP polos, hanya untuk lokal. Untuk jaringan/"
              "internet pakai --cert/--key (HTTPS) + env CHX_API_TOKEN.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
