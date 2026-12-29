# 📱 Phone Preview Studio

**Plugin MCP App per Google Antigravity** (zero ADB, zero emulatori pesanti, zero dipendenze esterne) che integra uno **studio mobile completo per sviluppatori** direttamente nel pannello laterale di Antigravity — con supporto opzionale per server locale su Google Chrome e test via Wi-Fi LAN.

Progettato per essere **ultra-leggero** (solo libreria standard Python 3 + HTML/CSS/JS offline, ideale anche su portatili con 8 GB di RAM).

---

## ✨ Funzionalità per sviluppatori

- **Multi-dispositivo Side-by-Side + Scroll Sync** — confronta due telefoni affiancati (es. `Android Base 360×800` + `iPhone 16 Pro 393×852`) con scroll sincronizzato, rotazione Portrait/Landscape e dimensioni **Custom `W×H`**.
- **10 preset dispositivi pronti** — Android Base 20:9, Android Compact 16:9, Redmi Note 13, Galaxy A55, Galaxy S25, Pixel 9, iPhone 16 Pro, iPhone 16 Pro Max, iPhone SE, iPad Mini.
- **Ispettore DOM & Box-Model (`Ispeziona`)** — passa/clicca su qualsiasi elemento dentro il telefono per leggere selettore CSS, `W×H`, font, colori, padding/margin, `z-index` e salvarlo in `$0`.
- **Audit Mobile & Accessibilità WCAG (`Audit Schermata`)** — rileva automaticamente:
  - overflow orizzontale e i nodi DOM che escono dal viewport
  - tap target troppo piccoli (`<44px` su iOS, `<48px` su Android)
  - input `<16px` (che attivano l'auto-zoom indesiderato su iOS)
  - testi `<12px` e **contrasto colore WCAG AA** insufficiente
  - immagini senza `alt` e controlli interattivi senza nome accessibile
- **Audit Statico del Progetto (`Audit Progetto`)** — analizza HTML (`viewport`, `lang`, `alt`, HTTP misto), CSS (`100vh` vs `100dvh`, `100vw`, larghezze fisse), PWA `manifest.json`, `AndroidManifest.xml` e `Info.plist`.
- **Console Live + Mini JS REPL** — cattura `console.log/info/warn/error`, errori runtime, Promise non gestite ed esegue espressioni JS dal vivo dentro il telefono (es. `document.title`, `$0`).
- **Monitor Rete (`fetch` + `XHR`) & Throttling** — traccia metodo, stato HTTP, latenza e simula **3G Lento (+1,2s)** o **Offline**.
- **Overlay Ergonomia & Stress Test** — `Safe Area`, `Tastiera virtuale`, **Heatmap Pollice** (`Pollice`), `Bordi` CSS, `Stress` (raddoppia testi + `contentEditable`), `RTL`, `No-Anim` (`prefers-reduced-motion`), `Tema` (`Chiaro`/`Scuro`), `Testo 85%–200%`.
- **Simulatori Vista & Schermo** — Protanopia, Deuteranopia, Tritanopia, Scala di grigi, Vista sfocata e Luce solare.
- **Telemetria live** — badge **FPS**, conteggio nodi DOM, stato **Overflow X** e tab **Storage** (`localStorage`, `sessionStorage`, `cookies`, DPR).

---

## 🚀 Come installarlo e usarlo dentro Antigravity

### 1. Requisiti
- **Python 3.10+** nel `PATH` (nessun `pip install`, nessun Node.js richiesto).
  - *Suggerimento Windows:* se il comando `python` non viene trovato da Antigravity, in `mcp_config.json` sostituisci `"python"` con `"py"`.

### 2. Installazione del plugin
Copia la cartella `phone-preview` nella directory globale dei plugin di Antigravity:

- **Windows (PowerShell):**
  ```powershell
  git clone https://github.com/peppeilmigliore2606-star/phone-preview-studio.git "$env:USERPROFILE\.gemini\config\plugins\phone-preview"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/peppeilmigliore2606-star/phone-preview-studio.git ~/.gemini/config/plugins/phone-preview
  ```

### 3. Attivazione
1. Apri Antigravity → **Plugins / Customizations** e verifica che **Phone Preview Studio** sia abilitato.
2. Vai su **MCP Servers** e ricarica i server (se era già aperto) per montare `phone-preview_phone-preview`.

### 4. Come usarlo in chat (integrato nel pannello laterale)
Puoi aprirlo in due modi:
- Dal menu **`+` del pannello laterale** o dalla **sidebar** → **Phone Preview**.
- Oppure chiedendo direttamente in chat all'agente:
  - *"Apri questo progetto in Phone Preview Studio su Android Base e iPhone 16 Pro"*
  - *"Esegui l'audit mobile del progetto con audit_project"*
  - *"Mostra questa pagina HTML dentro Phone Preview"*

Tool MCP esposti dal server:
- `open_phone_preview(dir?, entry?, html?, device?, compare_device?, title?)`
- `audit_project(dir?)`
- `app_reload_preview(dir?, entry?, device?)` *(interno alla UI)*

---

## 🌐 Modalità standalone (Google Chrome + Wi-Fi LAN)

Per progetti con `localStorage`, moduli ES, asset pesanti o server di sviluppo già avviati (`Vite`, `Next.js`, `React`, `Flask`, `FastAPI`):

```powershell
# Cartella statica con live reload automatico + URL Wi-Fi per aprirla dal telefono reale
python "$env:USERPROFILE\.gemini\config\plugins\phone-preview\scripts\phone_preview.py" --dir "C:\percorso\progetto" --lan

# Server di sviluppo già attivo
python "$env:USERPROFILE\.gemini\config\plugins\phone-preview\scripts\phone_preview.py" --url "http://localhost:5173"

# Solo audit statico da terminale
python "$env:USERPROFILE\.gemini\config\plugins\phone-preview\scripts\phone_preview.py" --audit "C:\percorso\progetto"
```

Quando usi `--url`, puoi includere temporaneamente in sviluppo lo script probe per avere console, ispettore, audit e throttling anche su server esterni:
```html
<script src="http://127.0.0.1:8765/probe.js"></script>
```

---

## 📁 Struttura del progetto

```text
phone-preview/
├── plugin.json                 # Manifest plugin Antigravity
├── mcp_config.json             # Configurazione server MCP stdio
├── README.md                   # Documentazione completa
├── LICENSE                     # Licenza MIT
├── assets/
│   ├── app.html                # Studio UI (integrato + standalone)
│   ├── dev_probe.js            # Probe iniettata (console, rete, audit, ispettore, FPS)
│   └── logo.svg                # Icona plugin
├── scripts/
│   ├── mcp_server.py           # Server MCP JSON-RPC 2.0 (Python stdlib)
│   ├── project_auditor.py      # Motore audit statico mobile-readiness
│   └── phone_preview.py        # Server HTTP locale + live reload + LAN + Chrome
└── skills/
    └── phone-preview/
        └── SKILL.md            # Istruzioni skill per l'agente
```

---

## ⚠️ Limiti noti
- Non esegue binari nativi Android (`.apk`) né iOS (`.ipa`): per progetti nativi funziona l'audit statico (`AndroidManifest.xml`, `Info.plist`, icone App Store) oppure una replica HTML interattiva.
- Nell'iframe isolato di Antigravity (`srcdoc`) `localStorage` e moduli ES remoti sono limitati: usa `--dir` quando servono.
- Usa `--lan` solo su reti Wi-Fi fidate.

## Licenza
Rilasciato sotto licenza **MIT**.
