<div align="center">

<img src="assets/logo.svg" width="84" alt="Phone Preview Studio logo" />

# Phone Preview Studio

**Lightweight, zero-ADB mobile developer studio plugin (MCP App) for Google Antigravity.**

Preview, compare, inspect, and audit mobile web apps directly inside Antigravity's side pane — with **zero external dependencies** (Python 3 stdlib + offline HTML/CSS/JS), built to stay snappy even on **8 GB RAM** laptops.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencies-Zero-22c55e.svg)](#quick-start)
[![MCP App](https://img.shields.io/badge/MCP-App-7c3aed.svg)](https://github.com/modelcontextprotocol/ext-apps)
[![Release v3.0.0](https://img.shields.io/badge/Release-v3.0.0-f59e0b.svg)](https://github.com/peppeilmigliore2606-star/phone-preview-studio/releases)

**[🇬🇧 English](#-english-guide)** · **[🇮🇹 Italiano](#-guida-in-italiano)**

</div>

---

## 🇬🇧 English Guide

### Why I built it
Running a full Android Emulator takes 2–4 GB of RAM and slows down lightweight laptops. **Phone Preview Studio** gives you a fast, zero-ADB mobile preview and debugging studio directly inside **Google Antigravity** (plus an optional standalone Chrome + Wi-Fi LAN server for testing on your real phone over the same network).

### Key Developer Features
- **Side-by-Side Devices + Sync Scroll + Custom `W×H`** — compare two phones side by side (e.g., `Android Base 360×800` + `iPhone 16 Pro 393×852`) with synced scrolling, orientation toggle, and custom viewport dimensions.
- **10 Built-in Device Presets** — Android Base 20:9, Android Compact 16:9, Redmi Note 13, Galaxy A55, Galaxy S25, Pixel 9, iPhone 16 Pro, iPhone 16 Pro Max, iPhone SE, iPad Mini.
- **DOM & Box-Model Inspector (`Ispeziona`)** — hover/click any element inside the phone frame to inspect selector, size, font, colors, padding/margin, `z-index`, and bind it to `$0`.
- **Automated Mobile & WCAG Audit (`Audit Schermata`)** — flags horizontal overflow (and offending nodes), tap targets (`<44px` iOS / `<48px` Android), `<16px` inputs (iOS auto-zoom), `<12px` text, **WCAG AA contrast**, missing `alt`, and unlabeled controls.
- **Static Project Audit (`audit_project`)** — checks HTML (`viewport`, `lang`, `alt`, mixed HTTP), CSS (`100vh` vs `100dvh`, `100vw`, wide fixed widths), PWA `manifest.json`, `AndroidManifest.xml`, and `Info.plist`.
- **Live Console + Mini JS REPL** — captures `console.*`, runtime errors, unhandled Promise rejections, and evaluates JS live inside the phone (`document.title`, `$0`, etc.).
- **Network Monitor (`fetch` + `XHR`) & Throttling** — logs method, status, duration, and simulates **Slow 3G (+1.2s)** or **Offline**.
- **Ergonomics & Stress Overlays** — `Safe Area`, `Virtual Keyboard`, **Thumb Reachability Heatmap**, CSS outlines, Content Stress/Chaos mode, `RTL`, `prefers-reduced-motion`, `Light/Dark` theme, and `85%–200%` text scaling.
- **Vision-Deficiency & Screen Simulators** — Protanopia, Deuteranopia, Tritanopia, Grayscale, Blur, and Sunlight glare.
- **Live Telemetry & Storage** — real-time **FPS**, DOM node count, **Overflow X** badge, and `localStorage`/`sessionStorage`/`cookies` inspector.

### Quick Start (Antigravity)

1. **Requirement:** Python 3.10+ on `PATH` (no `pip install`, no Node.js).
2. **Clone into your Antigravity plugins directory:**
   ```powershell
   # Windows (PowerShell)
   git clone https://github.com/peppeilmigliore2606-star/phone-preview-studio.git "$env:USERPROFILE\.gemini\config\plugins\phone-preview"
   ```
   ```bash
   # macOS / Linux
   git clone https://github.com/peppeilmigliore2606-star/phone-preview-studio.git ~/.gemini/config/plugins/phone-preview
   ```
   *(Windows tip: if Antigravity can't find `python`, change `"python"` to `"py"` in `mcp_config.json`.)*
3. **Enable & Reload:** Open **Plugins / Customizations** → enable **Phone Preview Studio**, then reload **MCP Servers** if Antigravity was already open.
4. **Use in Chat:** Open **Phone Preview** from the side pane `+` menu or ask the agent:
   - *"Open this project in Phone Preview Studio comparing Android Base and iPhone 16 Pro"*
   - *"Run the mobile readiness audit on this project"*

### Optional Standalone Server (Chrome + Wi-Fi LAN)
```powershell
# Static folder with live reload + Wi-Fi URL for real phones (zero ADB)
python "$env:USERPROFILE\.gemini\config\plugins\phone-preview\scripts\phone_preview.py" --dir "C:\path\to\app" --lan

# Existing dev server (Vite, Next.js, React, FastAPI, Flask)
python "$env:USERPROFILE\.gemini\config\plugins\phone-preview\scripts\phone_preview.py" --url "http://localhost:5173"

# CLI static audit only
python "$env:USERPROFILE\.gemini\config\plugins\phone-preview\scripts\phone_preview.py" --audit "C:\path\to\app"
```
When using `--url`, optionally include `<script src="http://127.0.0.1:8765/probe.js"></script>` in development to enable console, inspector, audit, and throttling.

---

## 🇮🇹 Guida in Italiano

**Plugin MCP App per Google Antigravity** (zero ADB, zero emulatori pesanti, zero dipendenze esterne) che integra uno **studio mobile completo per sviluppatori** direttamente nel pannello laterale di Antigravity — con supporto opzionale per server locale su Google Chrome e test via Wi-Fi LAN.

### Come installarlo e usarlo in Antigravity
1. **Requisiti:** Python 3.10+ nel `PATH` (nessun `pip install`, nessun Node.js).
2. **Clona il plugin:**
   ```powershell
   git clone https://github.com/peppeilmigliore2606-star/phone-preview-studio.git "$env:USERPROFILE\.gemini\config\plugins\phone-preview"
   ```
3. **Attivazione:** apri **Plugins / Customizations** → verifica che **Phone Preview Studio** sia attivo → ricarica **MCP Servers**.
4. **Utilizzo:** aprilo dal menu **`+` del pannello laterale** / **sidebar**, oppure scrivi in chat:
   - *"Apri questo progetto in Phone Preview Studio su Android Base e iPhone 16 Pro"*
   - *"Esegui l'audit mobile del progetto con audit_project"*

### Tool MCP esposti
- `open_phone_preview(dir?, entry?, html?, device?, compare_device?, title?)`
- `audit_project(dir?)`
- `app_reload_preview(dir?, entry?, device?)` *(interno alla UI)*

---

## 📁 Project Structure

```text
phone-preview/
├── plugin.json                 # Antigravity plugin manifest
├── mcp_config.json             # stdio MCP server configuration
├── README.md                   # Documentation (EN / IT)
├── LICENSE                     # MIT License
├── assets/
│   ├── app.html                # Studio UI (integrated + standalone)
│   ├── dev_probe.js            # Injected probe (console, net, audit, inspector, FPS)
│   └── logo.svg                # Plugin icon
├── scripts/
│   ├── mcp_server.py           # JSON-RPC 2.0 MCP server (Python stdlib)
│   ├── project_auditor.py      # Static mobile-readiness auditor
│   └── phone_preview.py        # Local HTTP server + live reload + LAN + Chrome
└── skills/
    └── phone-preview/
        └── SKILL.md            # Agent skill instructions
```

## ⚠️ Known Limitations
- Does not execute native Android (`.apk`) or iOS (`.ipa`) binaries (for native apps, use `audit_project` static checks or an interactive HTML prototype).
- Inside Antigravity's isolated `srcdoc` iframe, `localStorage` and remote ES modules are restricted — use `--dir` standalone mode when needed.
- Only use `--lan` on trusted Wi-Fi networks.

## License
Released under the **MIT License**.
