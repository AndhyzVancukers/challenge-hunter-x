import sqlite3
import threading
import time


class Store:
    def __init__(self, path="challenge_hunter_x.db"):
        # check_same_thread=False + lock: API melayani dari banyak thread.
        self._lock = threading.Lock()
        self.conn = sqlite3.connect(path, check_same_thread=False)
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

    def save(self, challenge, solution):
        with self._lock:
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
            return self.conn.execute(
                "SELECT category, method, answer, verified FROM solutions "
                "ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
