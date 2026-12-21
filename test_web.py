import json
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from unittest import TestCase
from http.server import ThreadingHTTPServer

from app import Handler, Engine


class WebTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.server.engine = Engine(Path("missing.gguf"))
        cls.port = cls.server.server_port
        Thread(target=cls.server.serve_forever,daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, path="/extract", text=None, mode="template", origin=None):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        self.addCleanup(conn.close)
        if text is None:
            conn.request("GET", path)
        else:
            conn.request("POST", path, json.dumps(dict(text=text,mode=mode)),
                         {"Content-Type":"application/json",
                          "Origin":origin or f"http://127.0.0.1:{self.port}"})
        r = conn.getresponse()
        return r.status,r.read()

    def test_page_and_private_files(self):
        self.assertEqual(self.request("/")[0],200)
        for p in ["/../app.py","/SHA256.txt","/Athmar-Q4_K_M.gguf"]:
            self.assertEqual(self.request(p)[0],404)

    def test_origin_and_limits(self):
        self.assertEqual(self.request(text="x",origin="https://example.org")[0],403)
        self.assertEqual(self.request(text="x"*601)[0],400)

    def test_invoice(self):
        code, data = self.request(text="فاتورة I1 | 10.00 + 1.50 | الإجمالي SAR 11.50")
        self.assertEqual(code,200)
        self.assertEqual(json.loads(data)["verified_template"]["amount"],1150)

    def test_hold(self):
        for t in ["سداد P1 SAR 5.00","Payment P1 SAR 123456789012345.10 Reference I2",
                  "Invoice I1 | 10.00 + 1.00 | Total SAR 12.00"]:
            self.assertIsNone(json.loads(self.request(text=t)[1])["verified_template"])

    def test_missing_model(self):
        self.assertEqual(self.request(text="input",mode="model")[0],422)
