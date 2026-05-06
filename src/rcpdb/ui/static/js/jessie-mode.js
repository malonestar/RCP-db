// jessie-mode.js — palette flip with a CRT-static-style flash, persistent
(() => {
  const KEY = "rcpdb_theme";

  function flip() {
    const cur = document.documentElement.dataset.theme || "";
    const next = cur === "jessie" ? "" : "jessie";
    document.documentElement.dataset.theme = next;
    if (next) localStorage.setItem(KEY, next);
    else localStorage.removeItem(KEY);
    flash();
  }

  function flash() {
    const overlay = document.createElement("div");
    overlay.style.cssText =
      "position:fixed;inset:0;background:#fff;opacity:0.9;z-index:99999;" +
      "pointer-events:none;animation:rcpdb-flash 600ms forwards";
    const style = document.createElement("style");
    style.textContent =
      "@keyframes rcpdb-flash { from { opacity: 0.9 } to { opacity: 0 } }";
    document.head.appendChild(style);
    document.body.appendChild(overlay);
    setTimeout(() => { overlay.remove(); style.remove(); }, 700);
  }

  window.addEventListener("rcpdb:jessie-toggle", flip);
})();
