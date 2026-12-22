(function () {
  // Click any chart or map to see it large. Click the image again to zoom to full size,
  // drag or scroll to look around. Arrows (buttons, keyboard or swipe) move to the previous/next image.
  // A page can define its own sequence: window.galleries[name] = [{src, caption}], with data-gallery="name" on the images.
  const box = document.createElement("div");
  box.className = "zoom";
  box.innerHTML = '<div class="zoom-bar"><span class="zoom-hint"></span>' +
    '<a class="zoom-open" target="_blank" rel="noopener">Open original ↗</a>' +
    '<button class="zoom-close" aria-label="Close">✕</button></div>' +
    '<div class="zoom-stage"><img alt=""></div>' +
    '<button class="zoom-nav prev" aria-label="Previous image">‹</button><button class="zoom-nav next" aria-label="Next image">›</button>';
  document.body.appendChild(box);
  const img = box.querySelector("img"), stage = box.querySelector(".zoom-stage"), open = box.querySelector(".zoom-open");
  const hint = box.querySelector(".zoom-hint"), prev = box.querySelector(".prev"), next = box.querySelector(".next");
  let list = [], pos = 0;

  function sequence(t) {
    const g = t.dataset.gallery && window.galleries && window.galleries[t.dataset.gallery];
    if (g && g.length) return g;
    return [...document.querySelectorAll("main .card img")].filter(i => i.offsetParent !== null || i === t)
      .map(i => ({ src: i.dataset.full || i.currentSrc || i.src,
                   caption: (i.closest("figure") && i.closest("figure").querySelector("figcaption") || {}).textContent || i.alt }));
  }
  function render() {
    const it = list[pos];
    img.src = it.src; open.href = it.src;
    hint.textContent = (list.length > 1 ? `${pos + 1} / ${list.length} · ` : "") + (it.caption || "").trim();
    box.classList.remove("full");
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
  function hide() { box.classList.remove("open", "full"); img.src = ""; document.body.style.overflow = ""; }

  document.addEventListener("click", e => {
    const t = e.target;
    if (t.tagName === "IMG" && t.closest("main") && t.closest(".card") && !t.closest("a")) { e.preventDefault(); show(t); }
  });
  prev.onclick = e => { e.stopPropagation(); step(-1); };
  next.onclick = e => { e.stopPropagation(); step(1); };
  img.addEventListener("click", e => {
    e.stopPropagation();
    const r = img.getBoundingClientRect(), fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
    box.classList.toggle("full");
    if (box.classList.contains("full")) requestAnimationFrame(() => {
      stage.scrollLeft = fx * img.offsetWidth - stage.clientWidth / 2;
      stage.scrollTop = fy * img.offsetHeight - stage.clientHeight / 2;
    });
  });
  stage.addEventListener("click", e => { if (e.target === stage) hide(); });
  box.querySelector(".zoom-close").onclick = hide;
  document.addEventListener("keydown", e => {
    if (!box.classList.contains("open")) return;
    if (e.key === "Escape") hide();
    if (e.key === "ArrowLeft") step(-1);
    if (e.key === "ArrowRight") step(1);
  });
  let tx = null;
  stage.addEventListener("touchstart", e => { if (!box.classList.contains("full")) tx = e.touches[0].clientX; }, { passive: true });
  stage.addEventListener("touchend", e => {
    if (tx === null) return;
    const dx = e.changedTouches[0].clientX - tx; tx = null;
    if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1);
  });

  let drag = null;
  stage.addEventListener("mousedown", e => { if (box.classList.contains("full")) { drag = { x: e.clientX, y: e.clientY, l: stage.scrollLeft, t: stage.scrollTop, moved: false }; e.preventDefault(); } });
  window.addEventListener("mousemove", e => { if (!drag) return; stage.scrollLeft = drag.l - (e.clientX - drag.x); stage.scrollTop = drag.t - (e.clientY - drag.y); drag.moved = true; });
  window.addEventListener("mouseup", () => { if (drag && drag.moved) img.addEventListener("click", ev => ev.stopImmediatePropagation(), { capture: true, once: true }); drag = null; });
})();

// Drop-down menus: only one open at a time, close when clicking elsewhere.
(function () {
  const groups = document.querySelectorAll(".nav-group");
  groups.forEach(g => g.addEventListener("toggle", () => {
    if (g.open) groups.forEach(o => { if (o !== g) o.open = false; });
  }));
  document.addEventListener("click", e => {
    if (!e.target.closest(".nav-group")) groups.forEach(g => g.open = false);
    if (!e.target.closest(".topbar")) menu(false);
  });
  // on a phone the whole menu sits behind one button
  const bar = document.querySelector(".topbar"), button = bar && bar.querySelector(".nav-open");
  const menu = on => { if (bar) { bar.classList.toggle("open", on); button.setAttribute("aria-expanded", on); button.textContent = on ? "Close" : "Menu"; } };
  if (button) button.onclick = () => menu(!bar.classList.contains("open"));
  document.addEventListener("keydown", e => { if (e.key === "Escape") { groups.forEach(g => g.open = false); menu(false); } });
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
