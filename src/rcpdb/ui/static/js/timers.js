// timers.js — persistent multi-timer dock with localStorage backing
(() => {
  const STORAGE_KEY = "rcpdb_timers";

  function load() {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"); }
    catch { return []; }
  }
  function save(t) { localStorage.setItem(STORAGE_KEY, JSON.stringify(t)); }

  function ensureDock() {
    let dock = document.getElementById("timer-dock");
    if (!dock) {
      dock = document.createElement("div");
      dock.id = "timer-dock";
      dock.className = "timer-dock";
      document.body.appendChild(dock);
    }
    return dock;
  }

  function render() {
    const dock = ensureDock();
    const timers = load();
    if (!timers.length) { dock.innerHTML = ""; return; }
    const now = Date.now();
    dock.innerHTML = timers.map((t) => {
      const remaining = Math.max(0, t.endsAt - now);
      const min = Math.floor(remaining / 60000);
      const sec = Math.floor((remaining % 60000) / 1000);
      const done = remaining === 0;
      const label = done ? `${escapeHtml(t.label)}: DONE` :
        `${escapeHtml(t.label)}: ${min}:${String(sec).padStart(2, "0")}`;
      return `<div class="timer ${done ? "done" : ""}">${label}` +
             ` <a href="#" data-id="${t.id}" style="margin-left:6px">[x]</a></div>`;
    }).join("");
    dock.querySelectorAll("a[data-id]").forEach((a) => {
      a.addEventListener("click", (e) => {
        e.preventDefault();
        save(load().filter((t) => t.id !== a.dataset.id));
        render();
      });
    });
  }

  function addTimer(minutes, label) {
    const list = load();
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    list.push({
      id, label,
      endsAt: Date.now() + minutes * 60000,
      notified: false,
    });
    save(list);
    render();
  }

  function tick() {
    const list = load();
    let changed = false;
    const now = Date.now();
    for (const t of list) {
      if (!t.notified && t.endsAt <= now) {
        t.notified = true;
        changed = true;
        notify(t.label);
      }
    }
    if (changed) save(list);
    render();
  }

  function notify(label) {
    try {
      if (typeof Notification !== "undefined" && Notification.permission === "granted") {
        new Notification(`Timer done: ${label}`, { body: "🍳 done!" });
      }
    } catch {}
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const o = ctx.createOscillator(); const g = ctx.createGain();
      o.connect(g); g.connect(ctx.destination);
      o.frequency.value = 880; g.gain.value = 0.1;
      o.start();
      o.stop(ctx.currentTime + 0.4);
    } catch {}
  }

  function escapeHtml(s) {
    return (s || "").replace(/[&<>"]/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]
    ));
  }

  function init() {
    if (typeof Notification !== "undefined" && Notification.permission === "default") {
      Notification.requestPermission().catch(() => {});
    }
    document.querySelectorAll(".timer-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const m = parseInt(btn.dataset.minutes || "0", 10);
        const l = btn.dataset.label || "timer";
        if (m > 0) addTimer(m, l);
      });
    });
    render();
    setInterval(tick, 1000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
