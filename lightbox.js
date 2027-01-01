// 2026-12-23 23:09 UTC becomes 23 Dec 2026, 23:09 UTC, the same everywhere on the site
// British dates say "Sept", our charts and this site say Sep, like every other month of three letters
{ const say = Date.prototype.toLocaleDateString; Date.prototype.toLocaleDateString = function (...a) { return say.apply(this, a).replace(/\bSept\b/, "Sep"); }; }
(function () {
  // Click any chart or map to see it large, as large as fits the screen. The same controls as the animations (player.js): the wheel
  // or the buttons zoom, dragging moves the picture, a double click leaves the zoom and then goes full screen. Arrows (buttons, keyboard or swipe) move to the previous/next image.
  // A page can define its own sequence: window.galleries[name] = [{src, caption}], with data-gallery="name" on the images.
  const box = document.createElement("div");
  box.className = "zoom";
  box.innerHTML = '<div class="zoom-bar"><span class="zoom-hint"></span>' +
    '<a class="zoom-open" target="_blank" rel="noopener">Open original ↗</a>' +
    '<button class="zoom-close" aria-label="Close">✕</button></div>' +
    '<div class="zoom-stage"><img alt="" draggable="false"></div>' +
    '<div class="hy-zoom"><button data-z="1.5" aria-label="Zoom in">+</button><button data-z="0.667" aria-label="Zoom out">−</button><button data-z="0" aria-label="The whole picture" title="The whole picture">⌂</button><button data-z="full" aria-label="Full screen" title="Full screen">⛶</button></div>' +
    '<button class="zoom-nav prev" aria-label="Previous image">‹</button><button class="zoom-nav next" aria-label="Next image">›</button>';
  document.body.appendChild(box);
  const img = box.querySelector("img"), stage = box.querySelector(".zoom-stage"), open = box.querySelector(".zoom-open");
  const hint = box.querySelector(".zoom-hint"), prev = box.querySelector(".prev"), next = box.querySelector(".next");
  let list = [], pos = 0;

  const words = el => { if (!el) return ""; const c = el.cloneNode(true); c.querySelectorAll("button, a, .report-actions").forEach(x => x.remove()); return c.textContent.trim(); };      // the caption without its buttons
  function sequence(t) {
    const g = t.dataset.gallery && window.galleries && window.galleries[t.dataset.gallery];
    if (g && g.length) return g;
    return [...document.querySelectorAll("main .card img")].filter(i => i.offsetParent !== null || i === t)
      .map(i => ({ src: i.dataset.full || i.currentSrc || i.src, small: i.currentSrc || i.src,
                   caption: words(i.closest("figure") && i.closest("figure").querySelector("figcaption")) || i.alt }));
  }
  function render() {
    const it = list[pos];
    img.onerror = () => { if (it.small && img.src !== it.small) { img.onerror = null; img.src = open.href = it.small; } };      // no large version yet: the small one
    img.src = it.src; open.href = it.src;
    hint.textContent = (list.length > 1 ? `${pos + 1} / ${list.length} · ` : "") + (it.caption || "").trim();
    zoom(0);
    prev.hidden = next.hidden = list.length < 2;
  }
  // for pictures that are not a file, but drawn in the page (masks.js): asifLarge([{ src, caption }], which one)
  window.asifLarge = (items, n = 0) => { list = items; pos = n; box.classList.add("open"); document.body.style.overflow = "hidden"; render(); };
  function show(t) {
    list = sequence(t);
    const src = t.dataset.full || t.currentSrc || t.src;
    pos = Math.max(0, list.findIndex(x => x.src === src || decodeURI(x.src) === decodeURI(src) || src.endsWith(x.src)));
    render();
    box.classList.add("open");
    document.body.style.overflow = "hidden";
  }
  function step(d) { if (list.length > 1) { pos = (pos + d + list.length) % list.length; render(); } }
  function hide() { if (document.fullscreenElement === box) document.exitFullscreen(); box.classList.remove("open", "zoomed"); img.src = ""; document.body.style.overflow = ""; }

  document.addEventListener("click", e => {
    const t = e.target;
    if (t.tagName === "IMG" && t.closest("main") && t.closest(".card") && !t.closest("a")) { e.preventDefault(); show(t); }
  });
  prev.onclick = e => { e.stopPropagation(); step(-1); };
  next.onclick = e => { e.stopPropagation(); step(1); };
  // the picture at the size that fits, z times larger, moved by x and y pixels
  let z = 1, x = 0, y = 0, moved = false; const fingers = new Map();
  function place() {
    if (!img.naturalWidth) return;
    // never larger than the file itself, on whole pixels and without a transform: that keeps the letters crisp (Freegrass)
    const w = stage.clientWidth, h = stage.clientHeight, edge = document.fullscreenElement === box ? 0 : w > 600 ? 144 : 16, f = Math.min((w - edge) / img.naturalWidth, (h - 16) / img.naturalHeight, /\.svg(\?|$)/.test(img.src) ? 99 : 1);      // a drawing made of shapes (svg) has no size of its own: always as large as fits
    const iw = Math.round(img.naturalWidth * f * z), ih = Math.round(img.naturalHeight * f * z), mx = Math.max(0, (iw - w) / 2), my = Math.max(0, (ih - h) / 2);
    x = Math.max(-mx, Math.min(mx, x)); y = Math.max(-my, Math.min(my, y));
    img.style.width = iw + "px"; img.style.height = ih + "px"; img.style.left = Math.round((w - iw) / 2 + x) + "px"; img.style.top = Math.round((h - ih) / 2 + y) + "px"; box.classList.toggle("zoomed", z > 1);
  }
  function zoom(f, cx, cy) {                                  // the point under the mouse stays where it is
    const q = stage.getBoundingClientRect(), mx = cx === undefined ? 0 : cx - q.left - q.width / 2, my = cy === undefined ? 0 : cy - q.top - q.height / 2, old = z;
    z = Math.max(1, Math.min(10, z * f)); x = mx - (mx - x) * z / old; y = my - (my - y) * z / old; place();
  }
  const full = () => { if (document.fullscreenElement) document.exitFullscreen(); else if (box.requestFullscreen) box.requestFullscreen(); };
  img.addEventListener("load", place); addEventListener("resize", place); document.addEventListener("fullscreenchange", () => setTimeout(place, 60));
  box.querySelector(".hy-zoom").addEventListener("click", e => { const v = e.target.dataset.z; if (v === "full") full(); else if (v) zoom(+v); });
  stage.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(-e.deltaY * .0015), e.clientX, e.clientY); }, { passive: false });
  stage.addEventListener("dblclick", () => { if (z > 1) zoom(0); else full(); });
  stage.addEventListener("pointerdown", e => { if (!fingers.size) moved = false; fingers.set(e.pointerId, [e.clientX, e.clientY]); if (e.target === img) stage.setPointerCapture(e.pointerId); });
  stage.addEventListener("pointermove", e => {
    const was = fingers.get(e.pointerId); if (!was) return; const now = [e.clientX, e.clientY];
    if (fingers.size === 2) { const o = [...fingers].find(f => f[0] !== e.pointerId)[1], d = p => Math.hypot(p[0] - o[0], p[1] - o[1]); zoom(d(now) / Math.max(1, d(was)), (now[0] + o[0]) / 2, (now[1] + o[1]) / 2); moved = true; }
    else if (z > 1) { x += now[0] - was[0]; y += now[1] - was[1]; place(); moved = true; }
    fingers.set(e.pointerId, now);
  });
  const up = e => fingers.delete(e.pointerId); stage.addEventListener("pointerup", up); stage.addEventListener("pointercancel", up);
  stage.addEventListener("click", e => { if (e.target === stage && !moved && z === 1 && !document.elementsFromPoint(e.clientX, e.clientY).includes(img)) hide(); });
  box.querySelector(".zoom-close").onclick = hide;
  document.addEventListener("keydown", e => {
    if (!box.classList.contains("open")) return;
    if (e.key === "Escape" && !document.fullscreenElement) hide();
    if (e.key === "ArrowLeft") step(-1);
    if (e.key === "ArrowRight") step(1);
  });
  let tx = null;
  stage.addEventListener("touchstart", e => { tx = z === 1 && e.touches.length === 1 ? e.touches[0].clientX : null; }, { passive: true });
  stage.addEventListener("touchend", e => {
    if (tx === null) return;
    const dx = e.changedTouches[0].clientX - tx; tx = null;
    if (Math.abs(dx) > 50 && !moved) step(dx < 0 ? 1 : -1);
  });
})();

// Drop-down menus: only one open at a time, close when clicking elsewhere.
(function () {
  const groups = document.querySelectorAll(".nav-group");
  groups.forEach(g => g.addEventListener("toggle", () => {
    if (g.open) groups.forEach(o => { if (o !== g) o.open = false; });
  }));
  document.addEventListener("click", e => {
    if (!e.target.closest(".nav-group")) groups.forEach(g => g.open = false);
  });
})();

// Source monitor: hide live images whose source has stopped updating, show them again when it resumes.
// data-watch="key" on a figure (keys in data/sources.json). data-watch-mode="note" shows a notice instead of hiding.
(function () {
  const els = () => document.querySelectorAll("[data-watch]");
  if (!els().length && !document.getElementById("source-status")) return;
  fetch((document.querySelector('link[href^="style.css"]') ? "" : "") + "data/sources.json", { cache: "no-store" })
    .then(r => r.json()).then(src => {
      const apply = () => els().forEach(el => {
        const s = src[el.dataset.watch]; if (!s) return;
        if (el.dataset.watchMode === "note") {
          if (s.stale && !el.querySelector(".paused")) {
            const n = document.createElement("p"); n.className = "paused";
            n.textContent = `${s.name} has not published new data since ${window.niceTime ? niceTime(s.last) : s.last}. This chart shows the latest available data and will update by itself when the source resumes.`;
            el.prepend(n);
          }
        } else {
          el.hidden = !!s.stale;
        }
      });
      apply();
      new MutationObserver(apply).observe(document.querySelector("main"), { childList: true, subtree: true });
      const box = document.getElementById("source-status");
      const niceDay = d => /^\d{4}-\d\d-\d\d$/.test(d) ? new Date(d + "T12:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : d;
      if (box) box.innerHTML = Object.values(src).map(s => `<li><span class="dot ${s.stale ? "bad" : s.last ? "good" : "unknown"}"></span>
        <strong>${s.name}</strong> <span>${s.stale ? "paused since " + niceDay(s.stale_since || s.last) : s.last ? "last update " + niceDay(s.last) : (s.note || "")}${s.resumed ? " · updating again since " + niceDay(s.resumed) : ""}</span></li>`).join("");
    }).catch(() => {});
})();

// Floating "back to top" button.
(function () {
  const b = document.createElement("button");
  b.className = "to-top"; b.setAttribute("aria-label", "Back to the top"); b.textContent = "↑ Top";
  b.onclick = () => window.scrollTo({ top: 0, behavior: "smooth" });
  document.body.appendChild(b);
  // it comes and goes with the menu, at the end of this file (Freegrass, 28 December 2026)
})();

// A link to a part of a page (weather.html#map, charts.html#sheets): what stands above it fills in later and pushes it down, so keep it in place until the visitor does something, six seconds at most
(function () {
  const view = /^#[\w-]+\//.test(location.hash) && document.getElementById("map");      // a view of the weather map (#temp/-45,90,1.2/72/air): go to the map
  if (!view && !/^#[\w-]+$/.test(location.hash)) return;
  const id = view ? "map" : location.hash.slice(1), go = () => { const el = document.getElementById(id); if (!el) return; for (let d = el.closest("details"); d; d = d.parentElement.closest("details")) d.open = true; el.scrollIntoView({ behavior: "instant" }); };
  const stay = new ResizeObserver(go), stop = () => stay.disconnect(); go(); stay.observe(document.body);
  for (const e of ["wheel", "touchstart", "pointerdown", "keydown"]) addEventListener(e, stop, { once: true, passive: true });
  setTimeout(stop, 6000);
})();

// "Double click for full screen": every kind of map says it once to a new visitor, a few seconds long, and never again; who has been in full screen once doesn't see it on the other maps either (Freegrass, 26 December 2026).
// Only with a mouse: a phone has no double click. Never in the film of El Niño (filmClock)
(function () {
  if (window.filmClock || !matchMedia("(hover: hover) and (pointer: fine)").matches) return;
  const KEY = "asif-full-hint", KINDS = [".gl-stage", ".hy-stage", ".at-stage", ".us-map", ".rd-stage", ".en-stage", ".anim-view"]; let known; try { known = JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return; }
  const keep = v => { known = v; try { localStorage.setItem(KEY, JSON.stringify(v)); } catch (e) { } }; if (known === "done") return;
  let pill = null, met = new Set(); const away = () => { if (!pill) return; const p = pill; p.classList.remove("show"); setTimeout(() => { p.remove(); if (pill === p) pill = null; }, 700); };
  document.addEventListener("fullscreenchange", () => { if (document.fullscreenElement) { keep("done"); away(); clearInterval(look); eye.disconnect(); } });
  const eye = new IntersectionObserver(list => list.forEach(q => { const el = q.target, kind = el.dataset.fullHint; clearTimeout(el.hintAt); if (q.intersectionRatio < .5 || known === "done" || known.includes(kind)) return;
    el.hintAt = setTimeout(() => { if (pill || known === "done" || known.includes(kind) || document.fullscreenElement) return; keep([...known, kind]); pill = document.createElement("div"); pill.className = "full-hint"; pill.setAttribute("aria-hidden", "true"); pill.textContent = "Double click for full screen"; el.append(pill); const p = pill; requestAnimationFrame(() => requestAnimationFrame(() => p.classList.add("show"))); setTimeout(() => { if (pill === p) away(); }, 6000); }, 2500); }), { threshold: [0, .5, .9] });
  const find = () => KINDS.forEach(k => { if (!known.includes(k)) document.querySelectorAll(k).forEach(el => { if (!met.has(el)) { met.add(el); el.dataset.fullHint = k; eye.observe(el); } }); }), look = setInterval(find, 1000); setTimeout(() => clearInterval(look), 30000); find();      // the maps are put on the page by their own scripts, a little later
})();

// The space bar plays and pauses, as in every film: in full screen always, and otherwise for the map or film you clicked last, or the El Niño story when it is on the screen (Freegrass, 27 December 2026).
// A button that was clicked with the mouse keeps the attention of the browser, and then the space bar clicked it again (it left full screen); only who walks through the buttons with the Tab key still presses them with it
(function () {
  const PLAY = ".en-play:not(.en-full), [data-do=play], [data-rd=play], #hy-play, .anim-play", ZONE = ".en-stage, #radar, #moving, #hycom, figure.anim, .card"; let last = null, held = false, tabbed = false;
  const onScreen = el => { const b = el.getBoundingClientRect(), h = Math.min(b.bottom, innerHeight) - Math.max(b.top, 0); return h > .5 * Math.min(b.height, innerHeight); };
  addEventListener("keydown", e => { if (e.key === "Tab") tabbed = true; }, true);      // not :focus-visible: that turns on by itself at the first key, and then the space bar pressed the button of the chapter again
  addEventListener("pointerdown", e => { tabbed = false; const z = e.target.closest?.(ZONE); last = z?.querySelector(PLAY) ? z : null; }, { capture: true, passive: true });
  addEventListener("keydown", e => { if (e.key !== " " || e.ctrlKey || e.altKey || e.metaKey || document.querySelector(".zoom.open")) return; const t = e.target; if (t.matches?.("input:not([type=range]):not([type=checkbox]), textarea, select, summary, [contenteditable]") || t.matches?.("button, a, [tabindex]") && tabbed) return;
    const full = document.fullscreenElement || document.querySelector(".en-big"), story = document.querySelector("#en-cut .en-stage"), z = full || [last, story].find(q => q?.isConnected && onScreen(q)), b = z?.querySelector(PLAY); if (!b) return; e.preventDefault(); e.stopPropagation(); held = true; if (!e.repeat) b.click(); }, true);
  addEventListener("keyup", e => { if (e.key === " " && held) { held = false; e.preventDefault(); } }, true);
})();
// "Full screen" in words beside the title of a map (Freegrass, 27 December 2026: "Don't forget the full screen button on all your awesome maps!"): it presses the small button on the map itself. data-only: this map has no full screen on an iPhone, so no button there
document.querySelectorAll("[data-large]").forEach(b => { if (b.hasAttribute("data-only") && !document.documentElement.requestFullscreen) b.remove(); else b.onclick = () => { b.blur(); document.querySelector(b.dataset.large)?.click(); }; });

/* The menu comes along (Freegrass, 28 December 2026): gone while you scroll down, and it slides in at the top as soon as you scroll up again. It is the same menu, lifted out of the header for a moment;
   where the header is in view it goes back to its own place. A click beside it, or scrolling down, sends it away */
(() => {
  const nav = document.querySelector("header .site-nav"); if (!nav) return;
  const home = nav.parentElement, head = nav.closest("header"), top = document.querySelector(".to-top"), bar = document.createElement("div"); bar.className = "nav-pop"; document.body.append(bar);
  let last = scrollY, turn = scrollY, up = false, out = false, timer = 0;
  const shut = () => nav.querySelectorAll("details[open]").forEach(d => { d.open = false; });
  const back = () => { if (!out) return; clearTimeout(timer); shut(); home.append(nav); head.style.height = head.style.boxSizing = ""; bar.classList.remove("on"); top?.classList.remove("show"); out = up = false; };
  const show = () => { if (up) return; clearTimeout(timer); if (!out) { shut(); head.style.boxSizing = "border-box"; head.style.height = `${head.getBoundingClientRect().height}px`; bar.append(nav); out = true; bar.offsetHeight; } bar.classList.add("on"); top?.classList.add("show"); up = true; };
  const hide = () => { if (!up) return; up = false; shut(); bar.classList.remove("on"); top?.classList.remove("show"); timer = setTimeout(back, 350); };
  addEventListener("scroll", () => {
    const y = Math.max(0, scrollY), d = y - last; last = y; if (!d) return;
    if (window.asifStill > performance.now()) { turn = y; return; }      // the globe brought the page to itself (a story that opens): nobody scrolled up
    if (document.fullscreenElement || head.getBoundingClientRect().bottom > 0) { back(); turn = y; return; }
    if (d > 0) { if (y < turn) turn = y; if (y - turn > (nav.querySelector("details[open]") ? 150 : 6)) { hide(); turn = y; } }
    else { if (y > turn) turn = y; if (turn - y > 24) { show(); turn = y; } }
  }, { passive: true });
  document.addEventListener("pointerdown", e => { if (up && !bar.contains(e.target) && e.target !== top) hide(); });
  document.addEventListener("fullscreenchange", back);
})();
// the photo behind the title: a click on its name opens the whole photo (Freegrass, 30 Dec 2026: "there's no way to click somewhere to open the image")
(() => {
  const line = document.querySelector("header .credit"), head = line?.closest("header"); if (!line || !window.asifLarge) return;
  const find = () => [...getComputedStyle(head).backgroundImage.matchAll(/url\("?([^")]+)"?\)/g)].map(m => m[1]).pop(); if (!find()) return;
  const name = line.textContent.trim(), b = document.createElement("button"); b.type = "button"; b.title = "See the whole photo"; b.innerHTML = `<span></span><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7"/></svg>`; b.firstChild.textContent = name;
  line.replaceChildren(b); b.addEventListener("click", () => asifLarge([{ src: find(), caption: name }]));
})();
