"""Phone Preview v3.0 — Standalone local dev server (optional Chrome launcher, zero ADB).

Features:
- Serves static project folders (--dir) with live reload + auto-injected dev_probe.js
- Wraps running dev servers (--url http://localhost:5173) and exposes /probe.js
- Optional --lan flag to test on a real phone over Wi-Fi without ADB
- Optional --audit DIR CLI check
- Exclusively launches Google Chrome (never Microsoft Edge)
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import shutil
import socket
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import mcp_server  # noqa: E402
import project_auditor  # noqa: E402

PLUGIN_ROOT = SCRIPT_DIR.parent
ASSETS_DIR = PLUGIN_ROOT / "assets"
APP_HTML_PATH = ASSETS_DIR / "app.html"
PROBE_JS_PATH = ASSETS_DIR / "dev_probe.js"

CHROME_PATHS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
)


def find_chrome() -> str | None:
    for path in CHROME_PATHS:
        if os.path.isfile(path):
            return path
    return shutil.which("chrome") or shutil.which("google-chrome")


def open_in_chrome(url: str, app_mode: bool = True) -> bool:
    chrome = find_chrome()
    if not chrome:
        print("WARN: Google Chrome non trovato nei percorsi standard.", file=sys.stderr)
        return False
    cmd = [chrome, f"--app={url}", "--window-size=980,940"] if app_mode else [chrome, url]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError as exc:
        print(f"WARN: Impossibile avviare Chrome: {exc}", file=sys.stderr)
        return False


def get_lan_ip() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return None


def dir_signature(root: Path) -> str:
    mtimes = []
    for fpath in project_auditor.walk_project_files(root):
        try:
            mtimes.append(fpath.stat().st_mtime_ns)
        except OSError:
            pass
    return f"{len(mtimes)}-{max(mtimes, default=0)}"


def serve(args: argparse.Namespace) -> int:
    root = Path(args.dir).expanduser().resolve() if args.dir else None
    if root and not root.is_dir():
        print(f"ERROR: Cartella non trovata: {root}", file=sys.stderr)
        return 2

    lan_ip = get_lan_ip() if args.lan else None
    entry = args.entry.lstrip("/")
    target_url = args.url or (f"/app/{entry}" if root else "")
    cfg: dict[str, Any] = {
        "url": target_url,
        "watch": bool(root and not args.no_watch),
        "device": args.device,
        "compare_device": args.compare or "",
        "title": root.name if root else (args.url or "Phone Preview"),
        "can_audit": bool(root),
    }

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *a: Any) -> None:  # noqa: A002
            return

        def _send(self, body: bytes, ctype: str, code: int = 200) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, obj: Any, code: int = 200) -> None:
            self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", code)

        def do_GET(self) -> None:  # noqa: N802
            port = self.server.server_port
            allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if lan_ip:
                allowed_hosts.add(f"{lan_ip}:{port}")
            host_hdr = self.headers.get("Host", "")
            if host_hdr and host_hdr not in allowed_hosts:
                self._send_json({"error": "Host non consentito"}, 403)
                return

            path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
            if path in ("/", "/index.html"):
                inject = f"<script>window.__PP_STANDALONE_CFG__={json.dumps(cfg).replace('<', '\\u003c')};</script></head>"
                html = APP_HTML_PATH.read_text(encoding="utf-8").replace("</head>", inject, 1)
                self._send(html.encode("utf-8"), "text/html; charset=utf-8")
                return

            if path == "/health":
                self._send_json({"ok": True})
                return

            if path == "/probe.js":
                self._send(PROBE_JS_PATH.read_bytes(), "text/javascript; charset=utf-8")
                return

            if path == "/api/mtime":
                sig = dir_signature(root) if root else "0-0"
                self._send_json({"sig": sig})
                return

            if path == "/api/audit":
                if not root:
                    self._send_json({"ok": False, "error": "Audit richiede --dir."}, 400)
                    return
                self._send_json(project_auditor.audit_project(root))
                return

            if root:
                rel = path[5:] if path.startswith("/app/") else path
                if rel.strip("/") == "":
                    rel = entry
                target = mcp_server.safe_inside(root, rel)
                if target and target.is_dir():
                    target = target / "index.html"
                if target and target.is_file():
                    if target.suffix.lower() in (".html", ".htm"):
                        html = mcp_server.inject_probe(target.read_text(encoding="utf-8", errors="replace"))
                        self._send(html.encode("utf-8"), "text/html; charset=utf-8")
                        return
                    ctype = {".js": "text/javascript", ".mjs": "text/javascript"}.get(target.suffix.lower())
                    ctype = ctype or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
                    self._send(target.read_bytes(), ctype)
                    return

            self._send_json({"error": "Not found"}, 404)

    bind_host = "0.0.0.0" if args.lan else "127.0.0.1"
    server = ThreadingHTTPServer((bind_host, args.port), Handler)
    port = server.server_port
    local_url = f"http://127.0.0.1:{port}/"
    print(f"PHONE_PREVIEW_URL={local_url}", flush=True)
    if lan_ip and root:
        print(f"PHONE_PREVIEW_LAN=http://{lan_ip}:{port}/app/{entry}", flush=True)
    if not args.no_open:
        opened = open_in_chrome(local_url, app_mode=not args.tab)
        print(f"CHROME_OPENED={opened}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Phone Preview v3.0 — Developer Mobile Studio (zero ADB).")
    ap.add_argument("--dir", help="Cartella progetto web statico (live reload attivo).")
    ap.add_argument("--url", help="URL server di sviluppo locale (es. http://localhost:5173).")
    ap.add_argument("--entry", default="index.html", help="File HTML iniziale dentro --dir.")
    ap.add_argument("--device", default="androidbase", choices=mcp_server.VALID_DEVICES)
    ap.add_argument("--compare", default="", help="Secondo dispositivo opzionale per confronto side-by-side.")
    ap.add_argument("--port", type=int, default=8765, help="Porta locale (0 = automatica).")
    ap.add_argument("--lan", action="store_true", help="Rende il progetto apribile dal telefono sulla stessa Wi-Fi.")
    ap.add_argument("--tab", action="store_true", help="Apri come scheda Chrome invece che finestra --app.")
    ap.add_argument("--no-open", action="store_true", help="Non aprire Chrome automaticamente.")
    ap.add_argument("--no-watch", action="store_true", help="Disattiva live reload.")
    ap.add_argument("--audit", metavar="DIR", help="Esegue solo l'audit statico mobile-readiness.")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    if args.audit:
        res = project_auditor.audit_project(Path(args.audit))
        for f in res.get("findings", []):
            print(f"[{f['level'].upper()}] {f['msg']}")
        return 0 if res.get("ok") else 1
    return serve(args)


if __name__ == "__main__":
    raise SystemExit(main())
