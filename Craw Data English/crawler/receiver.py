"""Local receiver: the moon.vn tab POSTs captured lesson JSON here; we save it under raw/.

Run:  python crawler/receiver.py        (listens on 127.0.0.1:8765)
POST /save  body: {"course_id":..., "lesson_id":..., ...}  -> raw/<course_id>/<lesson_id>.json
"""
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
ALLOWED_ORIGIN = "https://moon.vn"


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", ALLOWED_ORIGIN)
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if self.path == "/inpage.js":  # serve the in-page crawler so the tab can load it
            body = (ROOT / "crawler" / "inpage.js").read_bytes()
            self.send_response(200); self._cors()
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body); return
        # /exists?course=..&lesson=..  -> {"exists": bool}  (lets the page skip done lessons)
        m = re.match(r"^/exists\?course=(\d+)&lesson=(\d+)$", self.path)
        if not m:
            self.send_response(404); self._cors(); self.end_headers(); return
        exists = (RAW / m[1] / f"{m[2]}.json").exists()
        self._reply(200, {"exists": exists})

    def do_POST(self):
        if self.headers.get("Origin") not in (ALLOWED_ORIGIN, None):
            self._reply(403, {"error": "bad origin"}); return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            data = json.loads(body)
            course, lesson = int(data["course_id"]), int(data["lesson_id"])
        except Exception as e:  # noqa: BLE001
            self._reply(400, {"error": str(e)}); return
        out = RAW / str(course) / f"{lesson}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"saved {out.relative_to(ROOT)} ({len(body)} bytes)", flush=True)
        self._reply(200, {"saved": str(out.relative_to(ROOT))})

    def _reply(self, code, obj):
        payload = json.dumps(obj).encode()
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("receiver on http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
