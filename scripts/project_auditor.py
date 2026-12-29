"""Static mobile-readiness & project audit engine (zero external dependencies).

Inspects HTML, CSS, PWA manifest, AndroidManifest.xml, and Info.plist for common
mobile layout pitfalls, accessibility gaps, and production configuration issues.
"""

from __future__ import annotations

import json
import os
import plistlib
import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    "node_modules",
    "build",
    "dist",
    ".gradle",
    "__pycache__",
    ".venv",
    "venv",
    "Pods",
    "DerivedData",
    ".next",
    ".nuxt",
}

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def walk_project_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fname in filenames:
            if fname.startswith("."):
                continue
            yield Path(dirpath) / fname


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _check_html(path: Path, rel: str, add) -> None:
    src = _read_text(path)
    if not re.search(r'<meta[^>]+name=["\']viewport["\']', src, re.I):
        add("error", rel, "Manca <meta name=\"viewport\"> (layout mobile non scalato).")
    else:
        if re.search(r"user-scalable\s*=\s*(no|0)", src, re.I) or re.search(r"maximum-scale\s*=\s*1(?:\.0)?\b", src, re.I):
            add("warn", rel, "Viewport blocca lo zoom utente (problema accessibilità WCAG).")
        if "viewport-fit=cover" not in src.lower():
            add("info", rel, "Aggiungi viewport-fit=cover se vuoi gestire le safe area su iOS.")

    if not re.search(r"<html[^>]+lang=", src, re.I):
        add("warn", rel, "Manca attributo lang su <html> (accessibilità screen reader).")

    imgs_no_alt = len(re.findall(r"<img\b(?![^>]*\balt=)[^>]*>", src, re.I))
    if imgs_no_alt:
        add("warn", rel, f"{imgs_no_alt} tag <img> senza attributo alt.")

    if re.search(r'http://(?!localhost|127\.0\.0\.1)', src, re.I):
        add("warn", rel, "Risorse esterne caricate via HTTP in chiaro (mixed content).")


def _check_css(path: Path, rel: str, add) -> None:
    src = _read_text(path)
    if re.search(r"\b100vh\b", src) and not re.search(r"\b100(?:d|s|l)vh\b", src):
        add("info", rel, "Usa 100dvh/100svh oltre a 100vh: la barra indirizzi mobile taglia 100vh.")
    if re.search(r"\b100vw\b", src):
        add("warn", rel, "Trovato 100vw: causa spesso scroll orizzontale su desktop/mobile.")
    fixed_wide = re.findall(r"(?:min-width|width)\s*:\s*(\d{4,})px", src)
    if fixed_wide:
        add("warn", rel, f"Larghezza fissa elevata rilevata ({fixed_wide[0]}px): rischio overflow mobile.")
    if "@media" not in src and "clamp(" not in src and "minmax(" not in src and len(src) > 1200:
        add("info", rel, "Nessuna media query o clamp() trovata in un foglio CSS > 1.2 KB.")


def _check_pwa_manifest(path: Path, rel: str, add) -> None:
    try:
        data = json.loads(_read_text(path))
    except json.JSONDecodeError as exc:
        add("error", rel, f"JSON manifest non valido: {exc}")
        return
    for key in ("name", "start_url", "display", "icons"):
        if not data.get(key):
            add("warn", rel, f"PWA manifest privo di '{key}'.")
    icons = data.get("icons") or []
    sizes = {str(i.get("sizes", "")) for i in icons if isinstance(i, dict)}
    if icons and not any("192" in s for s in sizes):
        add("info", rel, "Consigliata un'icona PWA 192x192.")
    if icons and not any("512" in s for s in sizes):
        add("info", rel, "Consigliata un'icona PWA 512x512.")


def _check_android_manifest(path: Path, rel: str, add) -> None:
    root = ET.parse(path).getroot()
    app = root.find("application")
    if app is not None:
        checks = (
            ("debuggable", "error", "android:debuggable=\"true\" non va lasciato in release."),
            ("usesCleartextTraffic", "warn", "usesCleartextTraffic=\"true\" consente traffico HTTP in chiaro."),
            ("allowBackup", "info", "allowBackup=\"true\": verifica che non includa dati sensibili."),
        )
        for attr, level, msg in checks:
            if app.get(ANDROID_NS + attr) == "true":
                add(level, rel, msg)
        for comp in app:
            if comp.find("intent-filter") is not None and comp.get(ANDROID_NS + "exported") is None:
                add("error", rel, f"{comp.get(ANDROID_NS + 'name')}: manca android:exported (richiesto da Android 12+).")

    perms = [p.get(ANDROID_NS + "name", "").split(".")[-1] for p in root.findall("uses-permission")]
    if perms:
        add("info", rel, "Permessi Android dichiarati: " + ", ".join(perms))


def _check_ios_plist(path: Path, rel: str, swift_code: str, add) -> None:
    plist = plistlib.loads(path.read_bytes())
    if plist.get("NSAppTransportSecurity", {}).get("NSAllowsArbitraryLoads"):
        add("warn", rel, "App Transport Security disattivata (NSAllowsArbitraryLoads=true).")
    for key, val in plist.items():
        if key.endswith("UsageDescription") and not str(val).strip():
            add("error", rel, f"{key} è vuota.")
    for api, key in (
        ("AVCaptureDevice", "NSCameraUsageDescription"),
        ("CLLocationManager", "NSLocationWhenInUseUsageDescription"),
        ("CNContactStore", "NSContactsUsageDescription"),
    ):
        if api in swift_code and key not in plist:
            add("warn", rel, f"Codice Swift usa {api} ma manca {key}.")


def audit_project(root_dir: Path) -> dict[str, Any]:
    root = root_dir.expanduser().resolve()
    if not root.is_dir():
        return {"ok": False, "error": f"Cartella non trovata: {root}", "findings": []}

    findings: list[dict[str, str]] = []

    def add(level: str, file_rel: str, message: str) -> None:
        findings.append({"level": level, "file": file_rel, "msg": f"{file_rel}: {message}"})

    files = list(walk_project_files(root))
    swift_code = "".join(_read_text(f) for f in files if f.suffix.lower() == ".swift")
    checked_count = 0

    for fpath in files:
        rel = str(fpath.relative_to(root))
        try:
            name_low = fpath.name.lower()
            if fpath.suffix.lower() in (".html", ".htm"):
                checked_count += 1
                _check_html(fpath, rel, add)
            elif fpath.suffix.lower() == ".css":
                checked_count += 1
                _check_css(fpath, rel, add)
            elif name_low in ("manifest.json", "manifest.webmanifest", "site.webmanifest"):
                checked_count += 1
                _check_pwa_manifest(fpath, rel, add)
            elif fpath.name == "AndroidManifest.xml":
                checked_count += 1
                _check_android_manifest(fpath, rel, add)
            elif fpath.name == "Info.plist":
                checked_count += 1
                _check_ios_plist(fpath, rel, swift_code, add)
            elif fpath.suffix.lower() == ".png" and fpath.parent.name == "AppIcon.appiconset":
                checked_count += 1
                hdr = fpath.read_bytes()[:26]
                if len(hdr) >= 26:
                    w, _, _, color_type = struct.unpack(">IIBB", hdr[16:26])
                    if w == 1024 and color_type in (4, 6):
                        add("warn", rel, "Icona iOS 1024px contiene canale alpha (rifiutata da App Store).")
        except Exception as exc:
            add("warn", rel, f"Impossibile analizzare il file ({exc}).")

    summary = {
        "error": sum(1 for x in findings if x["level"] == "error"),
        "warn": sum(1 for x in findings if x["level"] == "warn"),
        "info": sum(1 for x in findings if x["level"] == "info"),
    }
    if not findings:
        findings.append({"level": "ok", "file": ".", "msg": f"Nessun problema rilevato su {checked_count} file controllati."})

    return {
        "ok": True,
        "root": str(root),
        "checked_files": checked_count,
        "summary": summary,
        "findings": findings,
    }
