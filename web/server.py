"""
server.py — Localhost Web Visualizer สำหรับ LoRaWAN Red-Team Simulator
รันด้วยคำสั่ง: python simulation/web/server.py
แล้วเปิดเบราว์เซอร์ไปที่ http://127.0.0.1:8080
"""

import json
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# เพิ่ม path ของโฟลเดอร์ simulation/ เพื่อให้ import โมดูลภายในได้
SIM_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

from agents.manual_agent import ManualAgent
from core.env import LoRaWANSimEnv

WEB_DIR = pathlib.Path(__file__).resolve().parent
INDEX_HTML = WEB_DIR / "index.html"

# สร้าง Simulator กลาง 1 ตัวสำหรับเซิร์ฟเวอร์นี้
ENV = LoRaWANSimEnv(seed=42, save_logs=True)


class SimulatorHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        sys.stdout.write(f"[Simulator] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _send_json(self, data, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = INDEX_HTML.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if self.path == "/api/state":
            self._send_json(ENV.get_state())
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self):
        try:
            payload = self._read_json_body()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON: {exc}"}, status=400)
            return

        if self.path == "/api/step":
            attack_type = payload.get("attack_type", "none")
            target_node = int(payload.get("target_node", 1))
            params = payload.get("params", {})
            action = ManualAgent.build_action(attack_type, target_node, params)
            try:
                record = ENV.step(action)
                state = ENV.get_state()
                state["step_record"] = record
                self._send_json(state)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if self.path == "/api/reset":
            state = ENV.reset()
            self._send_json(state)
            return

        if self.path == "/api/kill-switch":
            active = bool(payload.get("active", False))
            state = ENV.set_kill_switch(active)
            self._send_json(state)
            return

        self._send_json({"error": "Not found"}, status=404)


def run(host: str = "127.0.0.1", port: int = 8080):
    server = ThreadingHTTPServer((host, port), SimulatorHandler)
    print(f"LoRaWAN Red-Team Simulator running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down simulator server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run(port=port)
