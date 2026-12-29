(() => {
  if (window.__PP_PROBE_LOADED__ || window.parent === window) return;
  window.__PP_PROBE_LOADED__ = true;

  const send = (pp, d) => {
    try { window.parent.postMessage({ pp, d }, "*"); } catch {}
  };

  const fmt = (x) => {
    try {
      if (typeof x === "string") return x;
      if (x instanceof Error) return `${x.name}: ${x.message}`;
      return JSON.stringify(x);
    } catch {
      return String(x);
    }
  };

  // 1. Console & Runtime Error Capture
  for (const level of ["log", "info", "warn", "error"]) {
    const orig = console[level];
    console[level] = (...args) => {
      send("log", { k: level, m: args.map(fmt).join(" ").slice(0, 400), t: Date.now() });
      if (orig) orig.apply(console, args);
    };
  }
  window.addEventListener("error", (e) => {
    const msg = e.message
      ? `${e.message} (${e.filename ? e.filename.split("/").pop() : "script"}:${e.lineno || 0})`
      : `Risorsa non caricata: ${e.target?.src || e.target?.href || "unknown"}`;
    send("log", { k: "error", m: msg, t: Date.now() });
  }, true);
  window.addEventListener("unhandledrejection", (e) => {
    send("log", { k: "error", m: "Unhandled Promise: " + fmt(e.reason), t: Date.now() });
  });

  // 2. Network Monitor + Throttling (fetch & XMLHttpRequest)
  let netMode = "ok"; // "ok" | "slow" | "off"
  const logNet = (method, url, status, ms, err) => {
    send("net", { method, url: String(url).slice(0, 220), status, ms: Math.round(ms), err: err || "" });
  };

  if (typeof window.fetch === "function") {
    const realFetch = window.fetch.bind(window);
    window.fetch = async (input, init) => {
      const url = typeof input === "string" ? input : (input?.url || String(input));
      const method = (init?.method || input?.method || "GET").toUpperCase();
      const t0 = performance.now();
      if (netMode === "off") {
        logNet(method, url, 0, 0, "Offline (simulato)");
        throw new TypeError("Failed to fetch (Offline simulato)");
      }
      if (netMode === "slow") await new Promise((r) => setTimeout(r, 1200));
      try {
        const res = await realFetch(input, init);
        logNet(method, url, res.status, performance.now() - t0);
        return res;
      } catch (e) {
        logNet(method, url, 0, performance.now() - t0, e?.message || "Errore rete");
        throw e;
      }
    };
  }

  if (typeof XMLHttpRequest !== "undefined") {
    const origOpen = XMLHttpRequest.prototype.open;
    const origSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (method, url, ...rest) {
      this.__ppNet = { method: String(method || "GET").toUpperCase(), url: String(url || "") };
      return origOpen.call(this, method, url, ...rest);
    };
    XMLHttpRequest.prototype.send = function (...args) {
      const info = this.__ppNet || { method: "GET", url: "" };
      const t0 = performance.now();
      if (netMode === "off") {
        logNet(info.method, info.url, 0, 0, "Offline (simulato)");
        setTimeout(() => this.dispatchEvent(new ProgressEvent("error")), 10);
        return;
      }
      this.addEventListener("loadend", () => {
        logNet(info.method, info.url, this.status || 0, performance.now() - t0);
      });
      if (netMode === "slow") {
        setTimeout(() => origSend.apply(this, args), 1200);
        return;
      }
      return origSend.apply(this, args);
    };
  }

  try {
    Object.defineProperty(navigator, "onLine", { configurable: true, get: () => netMode !== "off" });
  } catch {}

  // 3. Preference Emulation (Theme, Reduced Motion, RTL, Font Scale)
  const savedMedia = new Map();
  function rewriteMedia(feature, value) {
    const visit = (rules) => {
      for (const r of rules) {
        if (r.media && r.conditionText !== undefined) {
          const orig = savedMedia.get(r) || r.media.mediaText;
          const re = new RegExp(`prefers-${feature}:\\s*([a-z-]+)`, "i");
          const m = orig.match(re);
          if (m) {
            savedMedia.set(r, orig);
            r.media.mediaText = value === "auto" ? orig : (m[1].toLowerCase() === value ? "all" : "not all");
          }
        }
        if (r.cssRules) visit(r.cssRules);
      }
    };
    for (const sheet of document.styleSheets) {
      try { if (sheet.cssRules) visit(sheet.cssRules); } catch {}
    }
  }

  function applyTheme(t) {
    rewriteMedia("color-scheme", t);
    document.documentElement.style.colorScheme = t === "auto" ? "" : t;
  }

  let motionStyle = null;
  function applyMotion(reduce) {
    rewriteMedia("reduced-motion", reduce ? "reduce" : "auto");
    if (reduce) {
      if (!motionStyle) {
        motionStyle = document.createElement("style");
        motionStyle.id = "__pp_reduced_motion";
        motionStyle.textContent = "*,*::before,*::after{animation-duration:0.001ms !important;animation-iteration-count:1 !important;transition-duration:0.001ms !important;scroll-behavior:auto !important;}";
        (document.head || document.documentElement).appendChild(motionStyle);
      }
    } else if (motionStyle) {
      motionStyle.remove();
      motionStyle = null;
    }
  }

  // 4. Layout Outlines & Grid Overlay
  let outlineStyle = null;
  function setOutlines(enabled) {
    if (enabled) {
      if (!outlineStyle) {
        outlineStyle = document.createElement("style");
        outlineStyle.id = "__pp_outlines";
        outlineStyle.textContent = "*{outline:1px solid rgba(56,189,248,0.45) !important;outline-offset:-1px !important;}";
        (document.head || document.documentElement).appendChild(outlineStyle);
      }
    } else if (outlineStyle) {
      outlineStyle.remove();
      outlineStyle = null;
    }
  }

  // 5. Interactive Element & Box-Model Inspector
  let inspectOn = false;
  let inspectBox = null;
  let inspectTip = null;
  window.$0 = null;

  function ensureInspectorEls() {
    if (!inspectBox) {
      inspectBox = document.createElement("div");
      inspectBox.id = "__pp_inspect_box";
      inspectBox.style.cssText = "position:fixed;pointer-events:none;z-index:2147483646;border:2px solid #38bdf8;background:rgba(56,189,248,0.16);display:none;";
      document.documentElement.appendChild(inspectBox);
    }
    if (!inspectTip) {
      inspectTip = document.createElement("div");
      inspectTip.id = "__pp_inspect_tip";
      inspectTip.style.cssText = "position:fixed;pointer-events:none;z-index:2147483647;background:#0f172a;color:#f8fafc;border:1px solid #38bdf8;border-radius:6px;padding:4px 7px;font:11px/1.35 ui-monospace,Consolas,monospace;max-width:260px;box-shadow:0 6px 18px rgba(0,0,0,0.45);display:none;";
      document.documentElement.appendChild(inspectTip);
    }
  }

  function selectorOf(el) {
    if (!el || !el.tagName) return "";
    let s = el.tagName.toLowerCase();
    if (el.id) s += "#" + el.id;
    const cls = typeof el.className === "string" ? el.className.trim().split(/\s+/).filter(Boolean).slice(0, 2) : [];
    if (cls.length) s += "." + cls.join(".");
    return s;
  }

  function describeEl(el) {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {
      sel: selectorOf(el),
      w: Math.round(r.width),
      h: Math.round(r.height),
      font: `${cs.fontSize} ${cs.fontFamily.split(",")[0].replace(/["']/g, "")}`,
      color: cs.color,
      bg: cs.backgroundColor,
      pad: `${cs.paddingTop} ${cs.paddingRight} ${cs.paddingBottom} ${cs.paddingLeft}`,
      mar: `${cs.marginTop} ${cs.marginRight} ${cs.marginBottom} ${cs.marginLeft}`,
      z: cs.zIndex,
      role: el.getAttribute("role") || el.tagName.toLowerCase(),
    };
  }

  function onInspectMove(e) {
    if (!inspectOn) return;
    const el = document.elementFromPoint(e.clientX, e.clientY);
    if (!el || el === inspectBox || el === inspectTip) return;
    ensureInspectorEls();
    const r = el.getBoundingClientRect();
    const d = describeEl(el);
    Object.assign(inspectBox.style, {
      display: "block",
      left: r.left + "px",
      top: r.top + "px",
      width: r.width + "px",
      height: r.height + "px",
    });
    inspectTip.textContent = `${d.sel} · ${d.w}×${d.h}px · ${d.font} · z:${d.z}`;
    const tipTop = r.top > 34 ? r.top - 28 : Math.min(window.innerHeight - 30, r.bottom + 6);
    Object.assign(inspectTip.style, {
      display: "block",
      left: Math.max(4, Math.min(window.innerWidth - 264, r.left)) + "px",
      top: Math.max(4, tipTop) + "px",
    });
  }

  function onInspectClick(e) {
    if (!inspectOn) return;
    e.preventDefault();
    e.stopPropagation();
    const el = document.elementFromPoint(e.clientX, e.clientY);
    if (!el) return;
    window.$0 = el;
    send("inspect", describeEl(el));
  }

  function setInspect(on) {
    inspectOn = Boolean(on);
    if (inspectOn) {
      ensureInspectorEls();
      document.addEventListener("mousemove", onInspectMove, true);
      document.addEventListener("click", onInspectClick, true);
    } else {
      document.removeEventListener("mousemove", onInspectMove, true);
      document.removeEventListener("click", onInspectClick, true);
      if (inspectBox) inspectBox.style.display = "none";
      if (inspectTip) inspectTip.style.display = "none";
    }
  }

  // 6. WCAG Contrast Helper + Mobile/A11y/Overflow Audit
  function parseRgb(str) {
    const m = String(str).match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/);
    if (!m) return null;
    return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] === undefined ? 1 : Number(m[4])];
  }

  function effectiveBg(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const rgb = parseRgb(getComputedStyle(cur).backgroundColor);
      if (rgb && rgb[3] > 0.05) return rgb;
      cur = cur.parentElement;
    }
    return [255, 255, 255, 1];
  }

  function relLum([r, g, b]) {
    const ch = [r, g, b].map((v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  }

  function contrastRatio(fg, bg) {
    const l1 = relLum(fg), l2 = relLum(bg);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }

  function clearAuditMarks() {
    document.querySelectorAll("[data-pp-audit]").forEach((el) => {
      el.style.outline = el.dataset.ppOrigOutline || "";
      delete el.dataset.ppAudit;
      delete el.dataset.ppOrigOutline;
    });
  }

  function runAudit(minTap = 44) {
    clearAuditMarks();
    const issues = [];
    const flag = (el, level, category, msg) => {
      if (el && el.nodeType === 1 && !el.dataset.ppAudit) {
        el.dataset.ppOrigOutline = el.style.outline || "";
        el.dataset.ppAudit = level;
        el.style.outline = level === "error" ? "2px solid #ef4444" : "2px dashed #f59e0b";
      }
      issues.push({ level, category, msg, sel: el ? selectorOf(el) : "document" });
    };

    if (!document.querySelector("meta[name=viewport]")) {
      flag(null, "error", "Viewport", "Manca <meta name=\"viewport\">");
    }

    // Horizontal overflow check
    const vw = window.innerWidth;
    if (document.documentElement.scrollWidth > vw + 1) {
      flag(null, "error", "Overflow", `Scroll orizzontale rilevato: ${document.documentElement.scrollWidth}px su ${vw}px`);
      let overflowNodes = 0;
      document.querySelectorAll("body *").forEach((el) => {
        if (overflowNodes >= 6) return;
        const r = el.getBoundingClientRect();
        if (r.width > 0 && (r.right > vw + 2 || r.left < -2)) {
          overflowNodes++;
          flag(el, "error", "Overflow", `Esce dal viewport (${Math.round(r.left)}..${Math.round(r.right)}px vs ${vw}px)`);
        }
      });
    }

    // Interactive tap targets, iOS input zoom, accessible names
    document.querySelectorAll("a[href],button,input:not([type=hidden]),select,textarea,[role=button],[onclick]").forEach((el) => {
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      if (r.width < minTap || r.height < minTap) {
        flag(el, "warn", "Tap Target", `Area tocco ${Math.round(r.width)}×${Math.round(r.height)}px (consigliato ≥${minTap}px)`);
      }
      const cs = getComputedStyle(el);
      if (el.matches("input:not([type=checkbox]):not([type=radio]),select,textarea") && parseFloat(cs.fontSize) < 16) {
        flag(el, "warn", "iOS Zoom", `Input font-size ${cs.fontSize} (<16px attiva auto-zoom su iOS)`);
      }
      const hasName = Boolean(
        (el.innerText || "").trim() ||
        el.getAttribute("aria-label") ||
        el.getAttribute("aria-labelledby") ||
        el.getAttribute("title") ||
        el.getAttribute("placeholder") ||
        (el.value && String(el.value).trim()) ||
        (el.labels && el.labels.length) ||
        el.querySelector("img[alt]:not([alt=''])")
      );
      if (!hasName) {
        flag(el, "error", "A11y", "Controllo interattivo senza nome accessibile / aria-label");
      }
    });

    // Images missing alt
    document.querySelectorAll("img:not([alt])").forEach((img) => {
      flag(img, "error", "A11y", "Immagine <img> senza attributo alt");
    });

    // Small text & WCAG AA contrast check (sampled up to 80 text elements for speed)
    let checkedText = 0;
    document.querySelectorAll("p,span,a,button,label,h1,h2,h3,h4,li,div").forEach((el) => {
      if (checkedText >= 80) return;
      const directText = Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim().length > 0);
      if (!directText) return;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      checkedText++;
      const cs = getComputedStyle(el);
      const fs = parseFloat(cs.fontSize);
      if (fs > 0 && fs < 12) {
        flag(el, "warn", "Leggibilità", `Testo troppo piccolo (${cs.fontSize} < 12px)`);
      }
      const fg = parseRgb(cs.color);
      const bg = effectiveBg(el);
      if (fg && bg) {
        const ratio = contrastRatio(fg, bg);
        const minRatio = fs >= 18 || (fs >= 14 && parseInt(cs.fontWeight, 10) >= 700) ? 3.0 : 4.5;
        if (ratio < minRatio) {
          flag(el, "warn", "Contrasto", `Contrasto WCAG ${ratio.toFixed(2)}:1 (minimo AA ${minRatio}:1)`);
        }
      }
    });

    send("audit", { issues, vw, scrollW: document.documentElement.scrollWidth });
  }

  // 7. Content Stress / Chaos Mode
  const origTexts = new Map();
  function setChaos(on) {
    if (on) {
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = walker.nextNode())) {
        const t = n.textContent.trim();
        if (t.length >= 3 && t.length <= 80 && !origTexts.has(n)) {
          origTexts.set(n, n.textContent);
          n.textContent = `${t} · ${t}`;
        }
      }
      document.body.contentEditable = "true";
    } else {
      origTexts.forEach((orig, node) => { try { node.textContent = orig; } catch {} });
      origTexts.clear();
      document.body.contentEditable = "false";
    }
  }

  // 8. Storage & Environment Snapshot
  function readStorage() {
    const safeMap = (store) => {
      try {
        const out = {};
        for (let i = 0; i < store.length; i++) {
          const k = store.key(i);
          out[k] = String(store.getItem(k)).slice(0, 120);
        }
        return { ok: true, items: out };
      } catch (e) {
        return { ok: false, error: "Non disponibile in iframe isolato (usa --dir per testare localStorage)" };
      }
    };
    let cookies = "";
    try { cookies = document.cookie || "(nessuno)"; } catch { cookies = "(isolato)"; }
    send("storage", {
      localStorage: safeMap(window.localStorage),
      sessionStorage: safeMap(window.sessionStorage),
      cookies,
      viewport: `${window.innerWidth}×${window.innerHeight}`,
      dpr: window.devicePixelRatio || 1,
      domNodes: document.getElementsByTagName("*").length,
      lang: document.documentElement.lang || "(non impostato)",
      dir: document.documentElement.dir || "ltr",
    });
  }

  // 9. Lightweight FPS + Overflow Telemetry + Scroll Sync
  let frames = 0, lastFpsTs = performance.now();
  function tickFps(now) {
    frames++;
    if (now - lastFpsTs >= 1200) {
      const fps = Math.round((frames * 1000) / (now - lastFpsTs));
      const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
      send("perf", { fps, domNodes: document.getElementsByTagName("*").length, overflow });
      frames = 0;
      lastFpsTs = now;
    }
    requestAnimationFrame(tickFps);
  }
  requestAnimationFrame(tickFps);

  let ignoreScroll = false;
  window.addEventListener("scroll", () => {
    if (ignoreScroll) return;
    const maxY = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    send("scroll", { ratio: window.scrollY / maxY });
  }, { passive: true });

  // Message handler from Phone Preview host
  window.addEventListener("message", (e) => {
    if (e.source !== window.parent || !e.data || !e.data.pp) return;
    const { pp, d } = e.data;
    if (pp === "audit") runAudit(Number(d) || 44);
    else if (pp === "clearAudit") clearAuditMarks();
    else if (pp === "font") document.documentElement.style.fontSize = d + "%";
    else if (pp === "theme") applyTheme(d);
    else if (pp === "motion") applyMotion(Boolean(d));
    else if (pp === "rtl") document.documentElement.dir = d ? "rtl" : "ltr";
    else if (pp === "outlines") setOutlines(Boolean(d));
    else if (pp === "inspect") setInspect(Boolean(d));
    else if (pp === "chaos") setChaos(Boolean(d));
    else if (pp === "net") {
      netMode = d;
      window.dispatchEvent(new Event(d === "off" ? "offline" : "online"));
    } else if (pp === "storage") readStorage();
    else if (pp === "syncScroll" && typeof d?.ratio === "number") {
      ignoreScroll = true;
      const maxY = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
      window.scrollTo(0, Math.round(d.ratio * maxY));
      setTimeout(() => { ignoreScroll = false; }, 60);
    } else if (pp === "eval") {
      try {
        // eslint-disable-next-line no-eval
        const res = (0, eval)(String(d));
        send("log", { k: "info", m: "← " + fmt(res), t: Date.now() });
      } catch (err) {
        send("log", { k: "error", m: "← " + fmt(err), t: Date.now() });
      }
    }
  });

  window.addEventListener("load", () => {
    send("ready", { title: document.title || "" });
    readStorage();
  });
})();
