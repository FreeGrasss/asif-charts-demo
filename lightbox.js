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
  });
})();
