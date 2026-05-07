// command-bar.js — bottom-of-screen power-user input
// Commands: add <url>, find <q>, search <q>, cook <slug>, theme [name], ?, help, sudo, coffee, kofi, mitch
(() => {
  const input = document.getElementById("cmd-input");
  if (!input) return;

  const HELP =
    "commands:\n" +
    "  add <url>      — ingest a recipe by URL\n" +
    "  find <query>   — search recipes\n" +
    "  cook <slug>    — mark a recipe as cooked\n" +
    "  theme <name>   — switch theme (crt|cookbook|synthwave|jessie|newsprint)\n" +
    "  theme          — cycle to the next theme\n" +
    "  ?              — this help";

  function go(cmd) {
    const trimmed = cmd.trim();
    if (!trimmed) return;
    const lc = trimmed.toLowerCase();

    if (lc === "?" || lc === "help") { alert(HELP); return; }

    // Theme switcher
    if (lc === "theme") {
      if (window.RCPDB && window.RCPDB.cycleTheme) window.RCPDB.cycleTheme();
      return;
    }
    if (lc.startsWith("theme ")) {
      const name = trimmed.slice(6).trim().toLowerCase();
      if (name === "?" || name === "list") {
        alert("themes: " + ((window.RCPDB && window.RCPDB.THEMES) || []).join(", "));
        return;
      }
      if (window.RCPDB && window.RCPDB.setTheme) {
        const ok = window.RCPDB.setTheme(name);
        if (!ok) alert("unknown theme: " + name + "\nthemes: " + ((window.RCPDB && window.RCPDB.THEMES) || []).join(", "));
      }
      return;
    }

    if (lc === "sudo") { alert("nice try, kyle."); return; }
    if (lc === "coffee") {
      alert(
        "    _\n" +
        "   ( )\n" +
        "  __o__   ☕\n" +
        " |     |\n" +
        " |_____|\n" +
        " you've earned it."
      );
      return;
    }
    if (lc === "kofi" || lc === "mitch") {
      flashCorner(lc);
      return;
    }

    if (lc.startsWith("add ")) {
      const url = trimmed.slice(4).trim();
      ingest(url);
      return;
    }
    if (lc.startsWith("find ") || lc.startsWith("search ")) {
      const q = trimmed.replace(/^(find|search)\s+/i, "").trim();
      location.href = `/search?q=${encodeURIComponent(q)}`;
      return;
    }
    if (lc.startsWith("cook ")) {
      const slug = trimmed.slice(5).trim();
      fetch(`/api/recipes/${encodeURIComponent(slug)}/cooked`, { method: "POST" })
        .then(r => r.ok ? alert(`🍳 marked '${slug}' cooked`) : alert("not found"))
        .catch(() => alert("not found"));
      return;
    }

    // bare word → search
    location.href = `/search?q=${encodeURIComponent(trimmed)}`;
  }

  async function ingest(url) {
    if (!url) return;
    try {
      const r = await fetch("/api/ingest", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ url, source: "web" }),
      });
      if (!r.ok) {
        const err = await r.json().catch(() => ({}));
        alert("ingest failed: " + (err.detail || r.statusText));
        return;
      }
      const d = await r.json();
      if (d.url) location.href = d.url;
    } catch (e) { alert("ingest failed: " + e.message); }
  }

  function flashCorner(name) {
    const wrap = document.createElement("div");
    wrap.style.cssText =
      "position:fixed;bottom:60px;right:20px;z-index:1001;font-family:'VT323',monospace;" +
      "color:var(--accent);font-size:1.4rem;text-shadow:0 0 8px var(--accent);" +
      "animation:rcpdb-pop 5s forwards";
    wrap.textContent = name === "kofi" ? "🐕 kofi says woof" : "🐕 mitch says woof";
    document.body.appendChild(wrap);
    const style = document.createElement("style");
    style.textContent =
      "@keyframes rcpdb-pop {" +
      " 0% { transform: scale(0.5); opacity: 0; }" +
      " 10%, 80% { transform: scale(1); opacity: 1; }" +
      " 100% { transform: scale(1); opacity: 0; }" +
      "}";
    document.head.appendChild(style);
    setTimeout(() => { wrap.remove(); style.remove(); }, 5000);
  }

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const v = input.value;
      input.value = "";
      go(v);
    }
  });

  // Global '/' focuses the command bar
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement === document.body) {
      e.preventDefault();
      input.focus();
    }
  });
})();
