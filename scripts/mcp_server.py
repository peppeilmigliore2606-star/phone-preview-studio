"""Phone Preview v3.0 — ADB-free MCP App stdio server (Python 3 stdlib only).

Exposes:
- Resource: ui://phone-preview/app.html (text/html;profile=mcp-app)
- Tool: open_phone_preview (opens/updates integrated side-pane / sidebar dev studio)
- Tool: audit_project (static mobile-readiness & config audit)
- Tool: app_reload_preview (app-only reload from disk)
"""

from __future__ import annotations

import base64
import json
import mimetypes
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import project_auditor  # noqa: E402

PLUGIN_ROOT = SCRIPT_DIR.parent
ASSETS_DIR = PLUGIN_ROOT / "assets"
APP_HTML_PATH = ASSETS_DIR / "app.html"
PROBE_JS_PATH = ASSETS_DIR / "dev_probe.js"
APP_URI = "ui://phone-preview/app.html"

MAX_HTML_BYTES = 820_000
MAX_INLINE_IMG_BYTES = 120_000

VALID_DEVICES = (
    "androidbase",
    "androidcompact",
    "redminote13",
    "galaxya55",
    "iphone16pro",
    "iphone16promax",
    "pixel9",
    "galaxys25",
    "iphonese",
    "ipadmini",
)

STATE: dict[str, Any] = {
    "dir": None,
    "entry": "index.html",
    "html": "",
    "device": "androidbase",
    "compare_device": "",
    "title": "Phone Preview",
}


def safe_inside(root: Path, rel: str) -> Path | None:
    """Resolve a path strictly inside root, blocking dotfiles/dotdirs."""
    clean = rel.split("?")[0].split("#")[0].lstrip("/\\")
    target = (root / clean).resolve()
    try:
        rel_parts = target.relative_to(root.resolve()).parts
    except ValueError:
        return None
    if any(p.startswith(".") for p in rel_parts):
        return None
    return target


def inject_probe(html: str) -> str:
    probe_js = PROBE_JS_PATH.read_text(encoding="utf-8")
    tag = f"<script>{probe_js.replace('</script', '<\\/script')}</script>"
    head_match = re.search(r"<head(\s[^>]*)?>", html, re.I)
    if head_match:
        return html[: head_match.end()] + tag + html[head_match.end() :]
    return tag + html


def inline_project_html(root: Path, entry: str) -> tuple[str, list[str]]:
    page = safe_inside(root, entry)
    if not page or not page.is_file():
        raise ValueError(f"File HTML non trovato: {entry}")

    warnings: list[str] = []
    deferred_scripts: list[str] = []

    def resolve_local(ref: str) -> Path | None:
        ref_clean = ref.strip()
        if not ref_clean or re.match(r"^(https?:|data:|blob:|mailto:|tel:|#|//)", ref_clean, re.I):
            return None
        candidate = (page.parent / ref_clean.split("?")[0].split("#")[0]).resolve()
        try:
            rel_parts = candidate.relative_to(root.resolve()).parts
        except ValueError:
            return None
        if any(p.startswith(".") for p in rel_parts):
            return None
        if candidate.is_file():
            return candidate
        warnings.append(f"Asset locale non trovato: {ref_clean}")
        return None

    def replace_css(match: re.Match[str]) -> str:
        tag = match.group(0)
        if "stylesheet" not in tag.lower():
            return tag
        href_m = re.search(r'href=["\']([^"\']+)["\']', tag, re.I)
        if not href_m:
            return tag
        fpath = resolve_local(href_m.group(1))
        if not fpath:
            return tag
        css = fpath.read_text(encoding="utf-8", errors="replace")
        return f"<style>\n/* inlined: {href_m.group(1)} */\n{css}\n</style>"

    def replace_js(match: re.Match[str]) -> str:
        attrs_before, src, attrs_after = match.group(1), match.group(2), match.group(3)
        fpath = resolve_local(src)
        if not fpath:
            return match.group(0)
        js = fpath.read_text(encoding="utf-8", errors="replace").replace("</script", "<\\/script")
        attrs = attrs_before + attrs_after
        tag = f"<script{attrs}>\n{js}\n</script>"
        if re.search(r"\bdefer\b", attrs, re.I):
            deferred_scripts.append(tag)
            return ""
        return tag

    def replace_img(match: re.Match[str]) -> str:
        prefix, src, suffix = match.group(1), match.group(2), match.group(3)
        fpath = resolve_local(src)
        if not fpath:
            return match.group(0)
        raw = fpath.read_bytes()
        if len(raw) > MAX_INLINE_IMG_BYTES:
            warnings.append(f"Immagine > 120 KB non incorporata in srcdoc: {src}")
            return match.group(0)
        mime = mimetypes.guess_type(fpath.name)[0] or "image/png"
        b64 = base64.b64encode(raw).decode("ascii")
        return f'{prefix}data:{mime};base64,{b64}{suffix}'

    html = page.read_text(encoding="utf-8", errors="replace")
    html = re.sub(r"<link\b[^>]*>", replace_css, html, flags=re.I)
    html = re.sub(
        r'<script\b([^>]*?)\ssrc=["\']([^"\']+)["\']([^>]*)>\s*</script>',
        replace_js,
        html,
        flags=re.I,
    )
    html = re.sub(r'(<img\b[^>]*?\ssrc=["\'])([^"\']+)(["\'][^>]*>)', replace_img, html, flags=re.I)

    if deferred_scripts:
        body, sep, tail = html.rpartition("</body>")
        bundle = "\n".join(deferred_scripts)
        html = f"{body}\n{bundle}\n{sep}{tail}" if sep else f"{html}\n{bundle}"

    return html, warnings


UI_META = {
    "ui": {"resourceUri": APP_URI},
    "com.google.antigravity/ui": {
        "entrypoints": [
            {"type": "aux_pane", "title": "Phone Preview", "hideFloatingComposer": True},
            {"type": "global", "title": "Phone Preview"},
        ]
    },
}

TOOLS = [
    {
        "name": "open_phone_preview",
        "title": "Phone Preview Studio",
        "description": (
            "Opens or updates the integrated ADB-free Phone Preview Developer Studio inside Antigravity "
            "with side-by-side device comparison, DOM inspector, WCAG/overflow/tap-target audit, console+REPL, "
            "network throttling, safe-area/keyboard/reachability overlays, and vision simulators."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "dir": {"type": "string", "description": "Absolute path to a local web app folder."},
                "entry": {"type": "string", "description": "HTML entry file inside dir (default: index.html)."},
                "html": {"type": "string", "description": "Raw self-contained HTML string to preview."},
                "device": {"type": "string", "enum": list(VALID_DEVICES), "description": "Primary device preset."},
                "compare_device": {"type": "string", "description": "Optional second device ID for side-by-side comparison."},
                "title": {"type": "string", "description": "App display title."},
            },
        },
        "_meta": UI_META,
    },
    {
        "name": "audit_project",
        "title": "Audit Project Mobile Readiness",
        "description": (
            "Runs a static mobile-readiness & config audit on HTML, CSS (100vh/100vw/widths), PWA manifest, "
            "AndroidManifest.xml, and Info.plist without requiring ADB or an emulator."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "dir": {"type": "string", "description": "Project folder path (defaults to last previewed folder)."},
            },
        },
        "_meta": {"ui": {"resourceUri": APP_URI}},
    },
    {
        "name": "app_reload_preview",
        "title": "Reload Preview",
        "description": "App-only reload helper invoked by the UI panel.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "dir": {"type": "string"},
                "entry": {"type": "string"},
                "device": {"type": "string"},
            },
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
]


def _reply_ok(msg_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _handle_tool_call(msg_id: Any, name: str, args: dict[str, Any]) -> dict[str, Any]:
    try:
        if name == "audit_project":
            target_dir = args.get("dir") or STATE.get("dir")
            if not target_dir:
                raise ValueError("Specifica 'dir' o apri prima un progetto con open_phone_preview.")
            audit = project_auditor.audit_project(Path(str(target_dir)))
            if not audit["ok"]:
                raise ValueError(audit["error"])
            s = audit["summary"]
            text = (
                f"Audit completato su {audit['checked_files']} file: "
                f"{s['error']} errori, {s['warn']} avvisi, {s['info']} note.\n"
                + "\n".join(f"[{f['level'].upper()}] {f['msg']}" for f in audit["findings"][:30])
            )
            return _reply_ok(msg_id, {
                "content": [{"type": "text", "text": text}],
                "structuredContent": {"tool": "audit_project", "audit": audit},
            })

        if name in ("open_phone_preview", "app_reload_preview"):
            warnings: list[str] = []
            if args.get("html"):
                STATE.update(
                    dir=None,
                    html=str(args["html"]),
                    title=str(args.get("title") or "App Preview"),
                )
            else:
                d = args.get("dir") or STATE.get("dir")
                if d:
                    root = Path(str(d)).expanduser().resolve()
                    if not root.is_dir():
                        raise ValueError(f"Cartella non trovata: {root}")
                    entry = str(args.get("entry") or STATE.get("entry") or "index.html")
                    html, warnings = inline_project_html(root, entry)
                    STATE.update(
                        dir=str(root),
                        entry=entry,
                        html=html,
                        title=str(args.get("title") or root.name),
                    )

            if args.get("device") in VALID_DEVICES:
                STATE["device"] = args["device"]
            if "compare_device" in args:
                cmp_dev = str(args.get("compare_device") or "")
                STATE["compare_device"] = cmp_dev if cmp_dev in VALID_DEVICES else ""

            final_html = inject_probe(STATE["html"]) if STATE["html"] else ""
            if len(final_html.encode("utf-8")) > MAX_HTML_BYTES:
                raise ValueError("HTML oltre 820 KB per MCP inline: usa scripts/phone_preview.py --dir.")

            payload = {
                "tool": "open_phone_preview",
                "title": STATE["title"],
                "device": STATE["device"],
                "compare_device": STATE["compare_device"],
                "dir": STATE.get("dir") or "",
                "entry": STATE.get("entry") or "index.html",
                "html": final_html,
                "warnings": warnings,
            }
            summary = f"Phone Preview Studio pronto ({STATE['title']} · {STATE['device']})."
            if warnings:
                summary += " Avvisi: " + "; ".join(warnings)
            return _reply_ok(msg_id, {
                "content": [{"type": "text", "text": summary}],
                "structuredContent": payload,
            })

        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": -32601, "message": f"Unknown tool: {name}"},
        }
    except Exception as exc:
        return _reply_ok(msg_id, {
            "content": [{"type": "text", "text": f"Errore: {exc}"}],
            "isError": True,
        })


def handle_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method", "")
    msg_id = msg.get("id")
    params = msg.get("params") or {}
    if msg_id is None:
        return None

    if method == "initialize":
        return _reply_ok(msg_id, {
            "protocolVersion": params.get("protocolVersion") or "2024-11-05",
            "capabilities": {"tools": {"listChanged": False}, "resources": {"listChanged": False}},
            "serverInfo": {"name": "phone-preview", "version": "3.0.0"},
        })
    if method == "ping":
        return _reply_ok(msg_id, {})
    if method == "tools/list":
        return _reply_ok(msg_id, {"tools": TOOLS})
    if method == "resources/list":
        return _reply_ok(msg_id, {
            "resources": [{
                "uri": APP_URI,
                "name": "Phone Preview Studio UI",
                "description": "ADB-free mobile developer preview studio inside Antigravity.",
                "mimeType": "text/html;profile=mcp-app",
            }]
        })
    if method == "resources/read":
        if params.get("uri") != APP_URI:
            return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32002, "message": "Resource not found"}}
        return _reply_ok(msg_id, {
            "contents": [{
                "uri": APP_URI,
                "mimeType": "text/html;profile=mcp-app",
                "text": APP_HTML_PATH.read_text(encoding="utf-8"),
                "_meta": {"ui": {"prefersBorder": False}},
            }]
        })
    if method == "tools/call":
        return _handle_tool_call(msg_id, str(params.get("name") or ""), params.get("arguments") or {})
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Unknown method: {method}"}}


def main() -> int:
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        reply = handle_request(msg)
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
