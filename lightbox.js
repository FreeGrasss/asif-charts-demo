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
            n.textContent = `${s.name} has not published new data since ${s.last}. This chart shows the latest available data and will update by itself when the source resumes.`;
            el.prepend(n);
          }
        } else {
          el.hidden = !!s.stale;
        }
      });
      apply();
      new MutationObserver(apply).observe(document.querySelector("main"), { childList: true, subtree: true });
      const box = document.getElementById("source-status");
      if (box) box.innerHTML = Object.values(src).map(s => `<li><span class="dot ${s.stale ? "bad" : s.last ? "good" : "unknown"}"></span>
        <strong>${s.name}</strong> <span>${s.stale ? "paused since " + (s.stale_since || s.last) : s.last ? "last update " + s.last : (s.note || "")}${s.resumed ? " · updating again since " + s.resumed : ""}</span></li>`).join("");
    }).catch(() => {});
})();

// Floating "back to top" button, appears after scrolling down.
(function () {
  const b = document.createElement("button");
  b.className = "to-top"; b.setAttribute("aria-label", "Back to the top"); b.textContent = "↑ Top";
  b.onclick = () => window.scrollTo({ top: 0, behavior: "smooth" });
  document.body.appendChild(b);
  const toggle = () => b.classList.toggle("show", window.scrollY > 600);
  window.addEventListener("scroll", toggle, { passive: true }); toggle();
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
