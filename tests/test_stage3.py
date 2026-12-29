import base64
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from chx import api, mcp_server


def _req(url, data=None, headers=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST" if data is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = api.make_server(
            host="127.0.0.1", port=0,
            db=os.path.join(cls.tmp.name, "t.db"), token="rahasia-uji")
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_health_tanpa_token(self):
        code, body = _req(self.base + "/health")
        self.assertEqual(code, 200)
        self.assertTrue(body["ok"])
        self.assertTrue(body["auth"])

    def test_solve_butuh_token(self):
        code, _ = _req(self.base + "/solve", {"text": "khoor zruog"})
        self.assertEqual(code, 401)
        code, _ = _req(self.base + "/solve", {"text": "khoor zruog"},
                       {"X-API-Key": "salah"})
        self.assertEqual(code, 401)

    def test_solve_dengan_token(self):
        enc = base64.b64encode(b"flag{api_works}").decode()
        code, body = _req(self.base + "/solve", {"text": enc},
                          {"X-API-Key": "rahasia-uji"})
        self.assertEqual(code, 200)
        self.assertEqual(body["category"], "base")
        best = body["solutions"][0]
        self.assertEqual(best["answer"], "flag{api_works}")
        self.assertTrue(best["verified"])

    def test_history(self):
        code, body = _req(self.base + "/history",
                          headers={"X-API-Key": "rahasia-uji"})
        self.assertEqual(code, 200)
        self.assertIn("history", body)

    def test_body_limit(self):
        code, _ = _req(self.base + "/solve",
                       {"text": "a" * (api.MAX_BODY + 1)},
                       {"X-API-Key": "rahasia-uji"})
        self.assertEqual(code, 413)

    def test_json_tidak_valid(self):
        req = urllib.request.Request(
            self.base + "/solve", data=b"bukan json",
            headers={"X-API-Key": "rahasia-uji"}, method="POST")
        try:
            urllib.request.urlopen(req, timeout=5)
            self.fail("harus 400")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)


class McpTest(unittest.TestCase):
    def test_initialize(self):
        resp = mcp_server.handle({"jsonrpc": "2.0", "id": 1,
                                  "method": "initialize", "params": {}})
        self.assertEqual(resp["id"], 1)
        self.assertEqual(resp["result"]["serverInfo"]["name"],
                         "challenge-hunter-x")

    def test_tools_list(self):
        resp = mcp_server.handle({"jsonrpc": "2.0", "id": 2,
                                  "method": "tools/list"})
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertEqual(names, ["solve_challenge", "backends", "history"])

    def test_tools_call_solve(self):
        enc = base64.b64encode(b"flag{mcp_works}").decode()
        resp = mcp_server.handle({
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "solve_challenge",
                       "arguments": {"text": enc}}})
        self.assertFalse(resp["result"]["isError"])
        payload = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(payload["solutions"][0]["answer"], "flag{mcp_works}")
        self.assertTrue(payload["solutions"][0]["verified"])

    def test_tools_call_error(self):
        resp = mcp_server.handle({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "tidak_ada", "arguments": {}}})
        self.assertTrue(resp["result"]["isError"])

    def test_method_tidak_dikenal_dan_notifikasi(self):
        resp = mcp_server.handle({"jsonrpc": "2.0", "id": 5,
                                  "method": "resources/list"})
        self.assertEqual(resp["error"]["code"], -32601)
        self.assertIsNone(mcp_server.handle(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}))


if __name__ == "__main__":
    unittest.main()
