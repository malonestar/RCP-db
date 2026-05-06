// triggers.js — render easter-egg events as marquee + play optional audio
(() => {
  const COOLDOWN_KEY = (id) => `rcpdb_cd_${id}`;
  const MUTE_KEY = "rcpdb_muted";
  let audioUnlocked = false;

  document.addEventListener("click", () => { audioUnlocked = true; }, { once: true });
  document.addEventListener("keydown", () => { audioUnlocked = true; }, { once: true });

  async function fetchTriggers(ctx) {
    const params = new URLSearchParams();
    params.set("event", ctx.event || "recipe_view");
    if (ctx.recipe_id) params.set("recipe_id", ctx.recipe_id);
    if (ctx.q) params.set("q", ctx.q);
    try {
      const resp = await fetch(`/api/triggers?${params}`);
      if (!resp.ok) return;
      const data = await resp.json();
      const fired = data.events || [];
      // Stagger multiple events so they don't pile up at the top
      for (let i = 0; i < fired.length; i++) {
        const ev = fired[i];
        const last = parseInt(localStorage.getItem(COOLDOWN_KEY(ev.id)) || "0", 10);
        const now = Date.now() / 1000;
        if (now - last < (ev.cooldown_seconds || 600)) continue;
        setTimeout(() => renderEvent(ev), i * 350);
        localStorage.setItem(COOLDOWN_KEY(ev.id), String(Math.floor(now)));
      }
    } catch (e) { console.warn("trigger fetch failed", e); }
  }

  function isMuted() { return localStorage.getItem(MUTE_KEY) === "1"; }

  function renderEvent(ev) {
    const host = document.getElementById("marquee-host") || document.body;
    const el = document.createElement("div");
    el.className = "marquee";
    el.textContent = ev.message;
    host.appendChild(el);
    setTimeout(() => el.remove(), 6000);

    if (ev.audio && !isMuted() && audioUnlocked) playAudio(ev.audio);
  }

  function playAudio(filename) {
    const audio = new Audio(`/data/audio/${filename}`);
    audio.volume = 0.7;
    audio.play().catch(() => {});  // silent failure if audio file missing or browser blocks
  }

  function init() {
    document.querySelectorAll("[data-trigger-context]").forEach((el) => {
      try {
        const ctx = JSON.parse(el.dataset.triggerContext);
        fetchTriggers(ctx);
      } catch {}
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
