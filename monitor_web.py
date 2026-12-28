from __future__ import annotations

import json
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "monitor_dashboard.html"
MONITOR = ROOT / "monitor_reproduction.ps1"
HOST = "127.0.0.1"
PORT = 8765


def powershell_path() -> str:
    for candidate in ("pwsh.exe", "pwsh", "powershell.exe", "powershell"):
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    raise RuntimeError("找不到 PowerShell，無法讀取訓練日誌狀態。")


def get_status() -> dict:
    command = [
        powershell_path(),
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(MONITOR),
        "-Once",
        "-Json",
    ]
    completed = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        check=False,
    )
    if completed.returncode != 0:
        message = completed.stderr.strip() or completed.stdout.strip() or "PowerShell 狀態讀取失敗。"
        raise RuntimeError(message[-1000:])
    return json.loads(completed.stdout.strip())


class Handler(BaseHTTPRequestHandler):
    server_version = "MARTLocalMonitor/1.0"

    def send_bytes(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        route = urlsplit(self.path).path
        if route in ("/", "/monitor_dashboard.html"):
            self.send_bytes(200, "text/html; charset=utf-8", PAGE.read_bytes())
            return
        if route == "/api/status":
            try:
                body = json.dumps(get_status(), ensure_ascii=False).encode("utf-8")
                self.send_bytes(200, "application/json; charset=utf-8", body)
            except Exception as exc:
                body = json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")
                self.send_bytes(503, "application/json; charset=utf-8", body)
            return
        self.send_bytes(404, "text/plain; charset=utf-8", "Not found".encode("utf-8"))

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> None:
    if not PAGE.is_file() or not MONITOR.is_file():
        raise FileNotFoundError("監測頁面或 PowerShell 狀態讀取器不存在。")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"MART monitor available at http://{HOST}:{PORT}", flush=True)
    server.serve_forever(poll_interval=0.5)


if __name__ == "__main__":
    main()
