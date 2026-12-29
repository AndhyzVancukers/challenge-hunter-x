import sqlite3
import threading
import time


class Store:
    """Penyimpan SQLite. Pemilik objek wajib menutupnya: pakai
    ``with Store(...) as store:`` atau panggil ``close()`` (idempoten).
    Fungsi yang menerima ``store`` sebagai argumen (coordinator.solve,
    screenshot.solve_screenshot) TIDAK memiliki koneksi dan tidak
    menutupnya; penutupan tanggung jawab pembuat Store."""

    def __init__(self, path="challenge_hunter_x.db"):
        # check_same_thread=False + lock: API melayani dari banyak thread.
        self._lock = threading.Lock()
        self._closed = False
        self.conn = sqlite3.connect(path, check_same_thread=False)
        try:
            self._init_schema()
        except BaseException:
            self.conn.close()
            self._closed = True
            raise

    def _init_schema(self):
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS solutions (
                id INTEGER PRIMARY KEY,
                challenge TEXT, category TEXT, method TEXT,
                answer TEXT, verified INTEGER, created REAL
            );
            CREATE TABLE IF NOT EXISTS methods (
                method TEXT PRIMARY KEY, wins INTEGER DEFAULT 0
            );
            """
        )

    def close(self):
        """Tutup koneksi. Aman dipanggil lebih dari sekali dan dari
        thread mana pun; menunggu operasi yang sedang berjalan selesai
        karena memakai lock yang sama dengan save/history."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self.conn.close()

    @property
    def closed(self):
        return self._closed

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def save(self, challenge, solution):
        with self._lock:
            if self._closed:
                raise ValueError("Store sudah ditutup")
            self._save(challenge, solution)

    def _save(self, challenge, solution):
        self.conn.execute(
            "INSERT INTO solutions VALUES (NULL,?,?,?,?,?,?)",
            (challenge.text, challenge.category, solution.method,
             solution.answer, int(solution.verified), time.time()),
        )
        if solution.verified:
            self.conn.execute(
                "INSERT INTO methods VALUES (?,1) "
                "ON CONFLICT(method) DO UPDATE SET wins=wins+1",
                (solution.method,),
            )
        self.conn.commit()

    def history(self, limit=10):
        with self._lock:
            if self._closed:
                raise ValueError("Store sudah ditutup")
            return self.conn.execute(
                "SELECT category, method, answer, verified FROM solutions "
                "ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
