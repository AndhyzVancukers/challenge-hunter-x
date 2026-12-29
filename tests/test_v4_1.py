import gc
import io
import json
import os
import sys
import tempfile
import unittest
import warnings

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx import api, mcp_server
from chx.models import Challenge, Solution
from chx.store import Store


def _tmpdb(test):
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    return os.path.join(tmp.name, "t.db")


class TestStoreLifecycle(unittest.TestCase):
    def test_close(self):
        store = Store(_tmpdb(self))
        store.save(Challenge("x"), Solution("m", "a", "e"))
        store.close()
        self.assertTrue(store.closed)
        with self.assertRaises(ValueError):
            store.history()

    def test_close_twice_idempotent(self):
        store = Store(_tmpdb(self))
        store.close()
        store.close()  # tidak boleh error
        self.assertTrue(store.closed)

    def test_context_manager(self):
        with Store(_tmpdb(self)) as store:
            store.save(Challenge("x"), Solution("m", "a", "e"))
            self.assertEqual(len(store.history()), 1)
        self.assertTrue(store.closed)

    def test_context_manager_exception_closes(self):
        with self.assertRaises(RuntimeError):
            with Store(_tmpdb(self)) as store:
                raise RuntimeError("boom")
        self.assertTrue(store.closed)

    def test_no_resource_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", ResourceWarning)
            with Store(_tmpdb(self)) as store:
                store.save(Challenge("x"), Solution("m", "a", "e"))
            store2 = Store(_tmpdb(self))
            store2.close()
            store2.close()
            del store, store2
            gc.collect()  # ResourceWarning muncul saat GC bila bocor

    def test_api_server_close_closes_store(self):
        server = api.make_server(port=0, db=_tmpdb(self), token="t")
        store = server.chx_store
        self.assertFalse(store.closed)
        server.server_close()
        self.assertTrue(store.closed)
        server.server_close()  # idempoten

    def test_mcp_serve_stdio_closes_store(self):
        # stdin habis -> finally menutup Store; buktikan lewat tidak
        # adanya ResourceWarning dan file bisa dibuka ulang bersih.
        db = _tmpdb(self)
        req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"})
        out = io.StringIO()
        with warnings.catch_warnings():
            warnings.simplefilter("error", ResourceWarning)
            mcp_server.serve_stdio(db=db, stdin=io.StringIO(req + "\n"),
                                   stdout=out)
            gc.collect()
        self.assertIn('"result"', out.getvalue())
        with Store(db) as store:
            self.assertEqual(store.history(), [])


if __name__ == "__main__":
    unittest.main()
