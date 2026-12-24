// Animation player, used on weather.html and maps.html.
// Click the picture (or the button) to play or pause. At the end it waits a moment before starting again.
// The slider moves through the animation; the frame buttons step one picture at a time.
// Double-click the picture (or the button at the right) for full screen; again, or Esc, to go back.
// With data-start (the moment of the first picture, UTC) and data-hours (between two pictures) the slider goes picture by
// picture and says which moment is shown; fig.goTo(n) jumps to a picture, fig.shown() tells which one it is.
// Zoom: the buttons at the left, or the wheel in full screen; zoomed in, the mouse drags the picture, also while it plays, and the
// first double click goes back to the whole picture.
// In full screen the picture fills the screen and the controls slide away until the mouse moves.
window.animPlayer = function (fig) {
  const vid = fig.querySelector("video");
  if (!vid || fig.dataset.player) return;
  fig.dataset.player = "1";
  vid.removeAttribute("controls");
  vid.loop = false;
  const bar = document.createElement("div");
  bar.className = "anim-bar";
  bar.innerHTML = '<button class="anim-play" aria-label="Play or pause">▶</button><input type="range" min="0" max="1000" value="0" aria-label="Position in the animation"><button class="anim-full" aria-label="Full screen" title="Full screen (or double-click the picture)"><svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 8V3h5M12 3h5v5M17 12v5h-5M8 17H3v-5"/></svg></button>';
  const view = document.createElement("div"); view.className = "anim-view"; vid.before(view); view.append(vid);
  view.insertAdjacentHTML("beforeend", '<div class="hy-zoom"><button data-z="1.5" aria-label="Zoom in">+</button><button data-z="0.667" aria-label="Zoom out">−</button><button data-z="0" aria-label="The whole picture" title="The whole picture">⌂</button></div>');
  view.after(bar);
  const btn = bar.firstChild, slider = bar.querySelector("input");
  let timer = null;
  const start = fig.dataset.start ? Date.parse(fig.dataset.start) : 0, count = +fig.dataset.frames;
  let when = null, held = null;                             // held: the picture asked for while the video is still loading
  fig.shown = () => held != null ? held : Math.max(0, Math.min(count - 1, Math.floor(vid.currentTime * +fig.dataset.fps + 0.01)));
  const tell = () => {
    if (!when) return;
    const n = fig.shown(), h = +fig.dataset.first + n * +fig.dataset.hours, t = new Date(start + n * +fig.dataset.hours * 36e5);
    when.innerHTML = `<b>${t.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" })}, ${String(t.getUTCHours()).padStart(2, "0")}:00 UTC</b> <span>${h ? "+" + h + " hours" : "start of the forecast"}</span>`;
    slider.value = n;
  };
  fig.goTo = n => { clearTimeout(timer); vid.pause(); held = Math.max(0, Math.min(count - 1, n)); tell();
    whenReady(() => { vid.currentTime = (held + 0.5) / fig.dataset.fps; }); };
  if (start) {
    when = document.createElement("div"); when.className = "anim-when"; view.before(when);
    slider.max = count - 1; slider.step = 1;
    vid.addEventListener("seeked", () => { held = null; tell(); });
    vid.addEventListener("play", () => { held = null; const go = () => { if (!vid.paused) { tell(); requestAnimationFrame(go); } }; go(); });
    tell();
  }
  // length of one frame: from the page (data-fps) or worked out from the number of frames
  const frame = () => {
    const n = +fig.dataset.frames, d = vid.duration;
    return fig.dataset.fps ? 1 / fig.dataset.fps : (n > 1 && d ? Math.max(d - 1.1, 0.1) / (n - 1) : 0.1);
  };
  const whenReady = fn => {
    if (vid.duration) return fn();
    vid.addEventListener("loadedmetadata", fn, { once: true });
    vid.preload = "auto"; vid.load();
  };
  // a part of the film: fig.only(a, b) in seconds; it plays only that, and the slider runs from its begin to its end
  let from = 0, till = 0, seen = true, away = false;
  const lo = () => from, hi = () => Math.min(till || 1e9, vid.duration || 0);
  const again = () => { clearTimeout(timer); timer = setTimeout(() => { vid.currentTime = lo(); if (seen) vid.play().catch(() => {}); else away = true; }, 1800); };
  fig.only = (a, b) => { from = a; till = b; const on = !vid.paused; clearTimeout(timer); whenReady(() => { vid.currentTime = lo(); slider.value = 0; if (on) vid.play().catch(() => {}); }); };
  const stop = () => { if (vid.paused || !till || vid.currentTime < till) return false; vid.pause(); again(); return true; };
  vid.addEventListener("play", () => { const look = () => { if (!vid.paused && !stop()) requestAnimationFrame(look); }; look(); });      // to the picture
  vid.addEventListener("timeupdate", stop);                                          // and in a hidden tab, where the line above stands still
  // off the screen it stops, and it goes on when you come back (Freegrass, 24 December 2026)
  if (window.IntersectionObserver) new IntersectionObserver(l => { seen = l[l.length - 1].intersectionRatio > .15 || document.fullscreenElement === fig; if (!seen && !vid.paused) { away = true; vid.pause(); } else if (seen && away) { away = false; vid.play().catch(() => {}); } }, { threshold: [0, .15, .3] }).observe(view);
  const toggle = () => {
    away = false;
    clearTimeout(timer);
    if (vid.ended || vid.currentTime >= hi() - .03 || vid.currentTime < lo() - .03) vid.currentTime = lo();
    if (vid.paused) vid.play().catch(() => {}); else vid.pause();
  };
  // zoom: z times larger, moved by x and y pixels
  let z = 1, x = 0, y = 0, drag = null, moved = false;
  const place = () => {
    const w = vid.clientWidth * (z - 1) / 2, h = vid.clientHeight * (z - 1) / 2;
    x = Math.max(-w, Math.min(w, x)); y = Math.max(-h, Math.min(h, y));
    vid.style.transform = z > 1 ? `translate(${x}px, ${y}px) scale(${z})` : ""; view.classList.toggle("zoomed", z > 1);
  };
  const zoom = (f, e) => {                                    // the point under the mouse stays where it is
    const q = view.getBoundingClientRect(), mx = e ? e.clientX - q.left - q.width / 2 : 0, my = e ? e.clientY - q.top - q.height / 2 : 0, old = z;
    z = Math.max(1, Math.min(8, z * f)); x = mx - (mx - x) * z / old; y = my - (my - y) * z / old; place();
  };
  view.querySelector(".hy-zoom").addEventListener("click", e => { if (e.target.dataset.z) zoom(+e.target.dataset.z); });
  view.addEventListener("wheel", e => { if (z === 1 && !document.fullscreenElement && !e.ctrlKey || z === 1 && e.deltaY > 0) return; e.preventDefault(); zoom(Math.exp(-e.deltaY * .0015), e); }, { passive: false });
  vid.addEventListener("pointerdown", e => { moved = false; if (z > 1) { drag = { px: e.clientX - x, py: e.clientY - y, sx: e.clientX, sy: e.clientY }; vid.setPointerCapture(e.pointerId); } });
  vid.addEventListener("pointermove", e => { if (!drag) return; if (Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) > 4) moved = true; x = e.clientX - drag.px; y = e.clientY - drag.py; place(); });
  ["pointerup", "pointercancel"].forEach(n => vid.addEventListener(n, () => { drag = null; }));
  addEventListener("resize", place);
  const full = () => {
    if (document.fullscreenElement) return document.exitFullscreen();
    if (fig.requestFullscreen) fig.requestFullscreen().catch(() => {});
    else if (vid.webkitEnterFullscreen) vid.webkitEnterFullscreen();      // iPhone: only the video itself can go full screen
  };
  // full screen: hide the controls after a few seconds without the mouse moving
  let idle = null;
  const wake = () => {
    fig.classList.remove("idle");
    clearTimeout(idle);
    if (document.fullscreenElement === fig) idle = setTimeout(() => fig.classList.add("idle"), 2500);
  };
  ["mousemove", "mousedown", "touchstart", "keydown"].forEach(ev => fig.addEventListener(ev, wake, { passive: true }));
  document.addEventListener("fullscreenchange", () => { wake(); setTimeout(place, 60); });
  vid.addEventListener("dblclick", () => { if (z > 1) zoom(0); else full(); });
  bar.querySelector(".anim-full").addEventListener("click", full);
  vid.addEventListener("click", () => { if (!moved) toggle(); });
  btn.addEventListener("click", toggle);
  vid.addEventListener("play", () => { btn.textContent = "❚❚"; });
  vid.addEventListener("pause", () => { btn.textContent = "▶"; });
  vid.addEventListener("timeupdate", () => { if (vid.duration && !start) slider.value = 1000 * (vid.currentTime - lo()) / (hi() - lo()); });
  vid.addEventListener("ended", again);
  slider.addEventListener("input", () => { if (start) return fig.goTo(+slider.value); clearTimeout(timer); vid.pause(); whenReady(() => { vid.currentTime = lo() + slider.value / 1000 * (hi() - lo()) - (slider.value > 999 ? .02 : 0); }); });
  fig.addEventListener("click", e => {
    const t = e.target;
    if (t.dataset.step && start) fig.goTo(fig.shown() + +t.dataset.step);
    else if (t.dataset.step) {
      clearTimeout(timer); vid.pause();
      whenReady(() => { vid.currentTime = Math.max(lo(), Math.min(hi() - 0.01, vid.currentTime + frame() * t.dataset.step)); });
    } else if (t.hasAttribute("data-speed")) {
      const s = [1, 0.5, 0.25, 2];
      vid.playbackRate = s[(s.indexOf(vid.playbackRate) + 1) % s.length];
      t.textContent = "speed " + vid.playbackRate + "×";
    }
  });
};
