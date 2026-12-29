---
name: phone-preview
description: ADB-free Developer Mobile Studio integrated inside Antigravity (side pane & sidebar MCP App) with side-by-side device comparison, synced scrolling, DOM box-model inspector, automated WCAG/contrast/overflow/tap-target audits, console + JS REPL, fetch/XHR network monitor & throttling, safe-area/keyboard/thumb-reach overlays, and vision-deficiency simulators. Use whenever developing or testing mobile web apps, responsive layouts, or interactive UI mockups.
---

# Phone Preview Studio v3.0 (Zero ADB · Developer Edition)

All integrated tools live on MCP server `phone-preview_phone-preview`.

## MCP Tools
1. **`open_phone_preview(dir?, entry?, html?, device?, compare_device?, title?)`**
   - Opens/updates the integrated **Phone Preview** side pane inside Antigravity.
   - Automatically inlines relative CSS, JS (preserving `defer`), small local images (`<=120 KB`), and injects `dev_probe.js`.
   - Devices: `androidbase` (360×800), `androidcompact` (360×640), `redminote13` (393×873), `galaxya55` (384×832), `iphone16pro` (393×852), `iphone16promax` (440×956), `pixel9` (412×915), `galaxys25` (360×780), `iphonese` (375×667), `ipadmini` (744×1133).
   - Pass `compare_device` (e.g., `device: "androidbase"`, `compare_device: "iphone16pro"`) for instant side-by-side comparison with synced scroll.

2. **`audit_project(dir?)`**
   - Runs a static mobile-readiness audit on HTML (`viewport`, `lang`, `alt`, mixed content), CSS (`100vh` vs `100dvh`, `100vw`, wide fixed widths), PWA `manifest.json`, `AndroidManifest.xml`, and `Info.plist`.

## Built-in Developer Features in the Panel
- **Side-by-Side + Scroll Sync + Custom `W×H` + Portrait/Landscape**
- **DOM / Box-Model Inspector (`Ispeziona`)**: hover/click any element to inspect selector, dimensions, font, color, padding, margin, `z-index`, and bind `$0`.
- **Automated Mobile & A11y Audit (`Audit Schermata`)**: checks horizontal overflow & offending elements, tap-target size (`44px` iOS / `48px` Android), `<16px` input zoom on iOS, `<12px` small text, WCAG AA contrast ratio, missing `alt`/`aria-label`.
- **Console + Live JS REPL**: captures `console.*`, runtime errors, unhandled promises, and runs live JS expressions inside the phone.
- **Network Monitor + Throttling**: logs `fetch` and `XMLHttpRequest` calls and simulates `3G Lento` (+1.2s) or `Offline`.
- **Ergonomics & Stress Overlays**: `Safe Area`, `Tastiera`, `Pollice` (thumb reachability heatmap), `Bordi` (CSS outlines), `Stress` (content chaos + inline edit), `RTL`, `No-Anim` (`prefers-reduced-motion`), `Tema` (`light`/`dark`), `Testo` (`85%`–`200%`), and Vision Simulators (Protanopia, Deuteranopia, Tritanopia, Grayscale, Blur, Sunlight glare).

## Optional Standalone Chrome / Wi-Fi LAN Mode
When testing apps that require `localStorage`, ES modules, large assets, or a live dev server (`Vite`, `Next`, `React`):
```powershell
$script = Join-Path $env:USERPROFILE ".gemini\config\plugins\phone-preview\scripts\phone_preview.py"
python $script --dir "<PROJECT_DIR>" --lan
# Or wrap a running dev server:
python $script --url "http://localhost:5173"
```
(Uses Google Chrome exclusively — never Microsoft Edge.)
