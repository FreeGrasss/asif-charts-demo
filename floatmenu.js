// A menu that floats over a full screen: a bar that opens and closes with a click and can be dragged anywhere (Freegrass, 24 Dec 2026).
// Full screen always starts with the small bar, so that the whole map is seen and everybody finds out that the menu opens (Freegrass, 25 Dec 2026).
// Used by moving.js and hycom.js. busy: () => true when something in the menu has to stay in view. floatMenu({ full: the element that goes full screen, panel, grip: the bar, body: what opens, foot: () => pixels to keep free at the bottom, key: for localStorage })
// "Slide away" (Freegrass, 25 Dec 2026), a switch in the menu, off at first: the menu slides off the screen when the mouse has left it, and comes back, open, when the mouse goes to that side.
window.floatMenu = o => {
  const { full, panel, grip, body, key } = o, GAP = 12; let hand = null, menu = { x: 1, y: 0, open: false, auto: false }, away = false, timer = null;
  try { menu = { ...menu, ...JSON.parse(localStorage.getItem(key) || "{}") }; menu.open = false; menu.auto = localStorage.getItem("asif-menu-away") === "1"; } catch (e) { }      // one switch for all the maps
  const on = () => document.fullscreenElement === full, keep = () => { try { localStorage.setItem(key, JSON.stringify(menu)); } catch (e) { } };
  const row = document.createElement("label"); row.className = "fm-auto"; row.innerHTML = `<input type="checkbox" role="switch"><span>The menu slides away by itself</span>`; body.prepend(row); const box = row.firstChild; box.checked = menu.auto;
  const tab = document.createElement("button"); tab.type = "button"; tab.className = "fm-tab"; tab.hidden = true; tab.setAttribute("aria-label", "Bring the menu back"); full.append(tab);
  const left = () => menu.x < .5, slide = yes => { away = yes && on(); panel.classList.toggle("fm-away", away); tab.hidden = !away; tab.classList.toggle("left", left()); panel.style.setProperty("--fm", left() ? "calc(-100% - 40px)" : "calc(100% + 40px)"); };
  // not while something is held, a list is open, or a box in the menu has to stay in view
  let edge = false; const held = () => hand || edge || document.activeElement?.tagName === "SELECT" && panel.contains(document.activeElement) || o.busy && o.busy(), later = ms => { clearTimeout(timer); if (menu.auto && on()) timer = setTimeout(() => { if (!menu.auto || !on() || away) return; if (held()) return later(700); slide(true); setTimeout(() => { if (away) { menu.open = false; dock(); } }, 320); }, ms); }, back = () => { clearTimeout(timer); if (!away) return; menu.open = true; dock(); slide(false); };
  panel.addEventListener("pointerenter", () => { clearTimeout(timer); }); panel.addEventListener("pointerleave", () => later(700)); tab.addEventListener("click", () => { back(); later(6000); }); tab.addEventListener("pointerenter", e => { if (e.pointerType === "mouse") back(); });
  full.addEventListener("pointermove", e => { edge = e.pointerType === "mouse" && (left() ? e.clientX < 16 : e.clientX > innerWidth - 16); if (away && edge && !e.buttons) { back(); later(1500); } });
  full.addEventListener("pointerdown", e => { if (e.pointerType !== "mouse" && !panel.contains(e.target) && e.target !== tab) later(200); }); panel.addEventListener("focusin", () => { if (away) back(); }); panel.addEventListener("change", e => { if (e.target.tagName === "SELECT") e.target.blur(); });
  box.addEventListener("change", () => { menu.auto = box.checked; try { localStorage.setItem("asif-menu-away", menu.auto ? "1" : "0"); } catch (e) { } if (!menu.auto) { clearTimeout(timer); slide(false); } });
  const dock = () => { const f = on(); full.classList.toggle("shut", f && !menu.open); grip.setAttribute("aria-expanded", menu.open); if (!f) { panel.style.left = panel.style.top = panel.style.maxHeight = ""; return; }
    const foot = o.foot() + 2 * GAP, w = panel.offsetWidth, h = grip.offsetHeight, X = Math.max(GAP, GAP + menu.x * (innerWidth - w - 2 * GAP)), Y = GAP + menu.y * (innerHeight - h - 2 * GAP), tall = Math.min(body.scrollHeight + h + 20, innerHeight - GAP - foot), top = menu.open ? Math.min(Y, Math.max(GAP, innerHeight - tall - foot)) : Y;
    panel.style.left = X + "px"; panel.style.top = top + "px"; panel.style.maxHeight = innerHeight - top - (menu.open ? foot : GAP) + "px"; };
  grip.addEventListener("pointerdown", e => { if (!on()) return; grip.setPointerCapture(e.pointerId); const b = panel.getBoundingClientRect(); hand = { dx: e.clientX - b.left, dy: e.clientY - b.top, x: e.clientX, y: e.clientY, far: false }; });
  grip.addEventListener("pointermove", e => { if (!hand || !hand.far && Math.hypot(e.clientX - hand.x, e.clientY - hand.y) < 5) return; hand.far = true; const part = (v, room) => Math.max(0, Math.min(1, (v - GAP) / Math.max(1, room - 2 * GAP))); menu.x = part(e.clientX - hand.dx, innerWidth - panel.offsetWidth); menu.y = part(e.clientY - hand.dy, innerHeight - grip.offsetHeight); dock(); });
  const set = open => { if (open) slide(false); menu.open = open; dock(); keep(); };
  grip.addEventListener("pointerup", () => { if (!hand) return; const far = hand.far; hand = null; if (far) keep(); else set(!menu.open); }); grip.addEventListener("pointercancel", () => { hand = null; });
  grip.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); set(!menu.open); } });
  document.addEventListener("fullscreenchange", () => { clearTimeout(timer); slide(false); menu.open = !!(on() && o.busy && o.busy()); dock(); setTimeout(dock, 150); later(3000); }); addEventListener("resize", dock);
  return { set, dock, isOpen: () => menu.open };
};
