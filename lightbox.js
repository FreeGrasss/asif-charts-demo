// Click any chart or map to see it large. Click the image again to zoom to full size,
// drag or scroll to look around. Escape, the X or a click outside closes it.
(function () {
  const box = document.createElement("div");
  box.className = "zoom";
  box.innerHTML = '<div class="zoom-bar"><span class="zoom-hint">Click the image to zoom in or out</span>' +
    '<a class="zoom-open" target="_blank" rel="noopener">Open original ↗</a>' +
    '<button class="zoom-close" aria-label="Close">✕</button></div><div class="zoom-stage"><img alt=""></div>';
  document.body.appendChild(box);
  const img = box.querySelector("img"), stage = box.querySelector(".zoom-stage"), open = box.querySelector(".zoom-open");

  function show(src) {
    img.src = src; open.href = src;
    box.classList.remove("full"); box.classList.add("open");
    document.body.style.overflow = "hidden";
  }
  function hide() { box.classList.remove("open", "full"); img.src = ""; document.body.style.overflow = ""; }

  document.addEventListener("click", e => {
    const t = e.target;
    if (t.tagName === "IMG" && t.closest("main") && t.closest(".card")) { e.preventDefault(); show(t.dataset.full || t.currentSrc || t.src); }
  });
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
  document.addEventListener("keydown", e => { if (e.key === "Escape") hide(); });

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
