// A menu that floats over a full screen: a bar that opens and closes with a click and can be dragged anywhere (Freegrass, 24 Dec 2026).
// Full screen always starts with the small bar, so that the whole map is seen and everybody finds out that the menu opens (Freegrass, 25 Dec 2026).
// Used by moving.js and hycom.js. busy: () => true when something in the menu has to stay in view. floatMenu({ full: the element that goes full screen, panel, grip: the bar, body: what opens, foot: () => pixels to keep free at the bottom, key: for localStorage })
window.floatMenu = o => {
  const { full, panel, grip, body, key } = o, GAP = 12; let hand = null, menu = { x: 1, y: 0, open: false };
  try { menu = { ...menu, ...JSON.parse(localStorage.getItem(key) || "{}") }; menu.open = false; } catch (e) { }
  const on = () => document.fullscreenElement === full, keep = () => { try { localStorage.setItem(key, JSON.stringify(menu)); } catch (e) { } };
  const dock = () => { const f = on(); full.classList.toggle("shut", f && !menu.open); grip.setAttribute("aria-expanded", menu.open); if (!f) { panel.style.left = panel.style.top = panel.style.maxHeight = ""; return; }
    const foot = o.foot() + 2 * GAP, w = panel.offsetWidth, h = grip.offsetHeight, X = Math.max(GAP, GAP + menu.x * (innerWidth - w - 2 * GAP)), Y = GAP + menu.y * (innerHeight - h - 2 * GAP), tall = Math.min(body.scrollHeight + h + 20, innerHeight - GAP - foot), top = menu.open ? Math.min(Y, Math.max(GAP, innerHeight - tall - foot)) : Y;
    panel.style.left = X + "px"; panel.style.top = top + "px"; panel.style.maxHeight = innerHeight - top - (menu.open ? foot : GAP) + "px"; };
  grip.addEventListener("pointerdown", e => { if (!on()) return; grip.setPointerCapture(e.pointerId); const b = panel.getBoundingClientRect(); hand = { dx: e.clientX - b.left, dy: e.clientY - b.top, x: e.clientX, y: e.clientY, far: false }; });
  grip.addEventListener("pointermove", e => { if (!hand || !hand.far && Math.hypot(e.clientX - hand.x, e.clientY - hand.y) < 5) return; hand.far = true; const part = (v, room) => Math.max(0, Math.min(1, (v - GAP) / Math.max(1, room - 2 * GAP))); menu.x = part(e.clientX - hand.dx, innerWidth - panel.offsetWidth); menu.y = part(e.clientY - hand.dy, innerHeight - grip.offsetHeight); dock(); });
  const set = open => { menu.open = open; dock(); keep(); };
  grip.addEventListener("pointerup", () => { if (!hand) return; const far = hand.far; hand = null; if (far) keep(); else set(!menu.open); }); grip.addEventListener("pointercancel", () => { hand = null; });
  grip.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); set(!menu.open); } });
  document.addEventListener("fullscreenchange", () => { menu.open = !!(on() && o.busy && o.busy()); dock(); setTimeout(dock, 150); }); addEventListener("resize", dock);
  return { set, dock, isOpen: () => menu.open };
};
