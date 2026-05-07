// theme-switcher.js — applies a named theme: data-theme attr + theme link href + localStorage
// Exposes window.RCPDB.setTheme(name) and window.RCPDB.cycleTheme().
// Dispatches `rcpdb:theme-changed` event with detail.theme so other code (the
// settings picker) can update its UI.
(() => {
  const KEY = "rcpdb_theme";
  const THEMES = ["crt", "cookbook", "synthwave", "jessie", "newsprint"];

  function setTheme(name) {
    if (!THEMES.includes(name)) return false;
    document.documentElement.dataset.theme = name;
    const link = document.getElementById("theme-link");
    if (link) {
      const href = `/static/css/themes/${name}.css`;
      if (link.getAttribute("href") !== href) link.setAttribute("href", href);
    }
    if (name === "crt") localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, name);
    window.dispatchEvent(new CustomEvent("rcpdb:theme-changed", { detail: { theme: name } }));
    return true;
  }

  function currentTheme() {
    return document.documentElement.dataset.theme || "crt";
  }

  function cycleTheme() {
    const cur = currentTheme();
    const idx = THEMES.indexOf(cur);
    const next = THEMES[(idx + 1) % THEMES.length];
    setTheme(next);
  }

  window.RCPDB = window.RCPDB || {};
  window.RCPDB.setTheme = setTheme;
  window.RCPDB.cycleTheme = cycleTheme;
  window.RCPDB.currentTheme = currentTheme;
  window.RCPDB.THEMES = THEMES.slice();
})();
