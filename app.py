"""Athmar's local, single-user extraction UI. No ledger writes."""
import argparse
import importlib.util
import json
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from extract import extract, load
from guarded import parse_document

ROOT = Path(__file__).resolve().parent
ASSETS = {"/" + file.name: file for file in (ROOT / "web").iterdir()
          if file.suffix in {".html", ".css", ".js", ".svg", ".woff2"}}
ASSETS["/"] = ASSETS["/index.html"]


class Engine:
    def __init__(self, path):
        self.path = path
        self.model = None
        self.lock = threading.Lock()

    def available(self):
        return self.path.is_file() and self.path.stat().st_size == 1117320768

    def process(self, text, mode):
        if mode == "template":
            fields = parse_document(text)
            if fields and (not fields["amount"] or
                           fields["kind"] == "payment" and not fields["ref"]):
                fields = None
            return {"verified_template": fields, "raw": None}
        if not self.available():
            raise ValueError("ملف النموذج غير موجود أو غير مكتمل. اختر مطابقة القالب أو راجع دليل التشغيل.")
        with self.lock:
            if self.model is None:
                self.model = load(self.path)
            return extract(self.model, text)


class Handler(BaseHTTPRequestHandler):
    def valid_host(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",
                                             f"localhost:{self.server.server_port}")

    def send(self, status, data, mime="application/json"):
        if mime == "application/json":
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.valid_host():
            return self.send(403, {})
        if self.path == "/status":
            return self.send(200, {"available": self.server.engine.available(),
                                   "installed": importlib.util.find_spec("llama_cpp") is not None})
        path = ASSETS.get(self.path)
        if not path:
            return self.send(404, {})
        mime = {".js": "text/javascript", ".woff2": "font/woff2",
                ".svg": "image/svg+xml", ".css": "text/css"}.get(path.suffix)
        self.send(200, path.read_bytes(), mime or mimetypes.guess_type(path)[0])

    def do_POST(self):
        if (not self.valid_host() or self.path != "/extract"
                or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or self.headers.get_content_type() != "application/json"):
            return self.send(403, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                return self.send(413, {"error": "حجم الطلب غير مناسب."})
            request = json.loads(self.rfile.read(size))
            text, mode = request["text"], request["mode"]
            if (not isinstance(text, str) or not 0 < len(text.strip()) <= 600
                    or mode not in ("model", "template")):
                raise TypeError
        except (TypeError, KeyError, ValueError):
            return self.send(400, {"error": "أدخل نص مستند واحد حتى 600 حرف."})
        try:
            result = self.server.engine.process(text.strip(), mode)
        except ImportError:
            return self.send(503, {"error": "ثبّت مكتبة llama-cpp-python أو اختر مطابقة القالب."})
        except (SystemExit, Exception) as exc:
            if str(exc) == "Document too long":
                reason = "النص أطول من سعة النموذج. اختصره وأعد المحاولة."
            elif str(exc) == "Model checksum mismatch":
                reason = "بصمة ملف النموذج غير مطابقة. تحقّق من التنزيل."
            elif isinstance(exc, ValueError) and not self.server.engine.available():
                reason = str(exc)
            else:
                reason = "تعذّر تشغيل النموذج. راجع الذاكرة ومكتبة التشغيل."
            return self.send(422, {"error": reason})
        self.send(200, result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=ROOT / "Athmar-Q4_K_M.gguf")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.engine = Engine(args.model)
        address = f"http://127.0.0.1:{server.server_port}/"
        print(address, flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
