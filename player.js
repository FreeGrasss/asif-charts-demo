// Animation player, used on weather.html and maps.html.
// Click the picture (or the button) to play or pause. At the end it waits a moment before starting again.
// The slider moves through the animation; the frame buttons step one picture at a time.
// Double-click the picture (or the button at the right) for full screen; again, or Esc, to go back.
// With data-start (the moment of the first picture, UTC) and data-hours (between two pictures) the slider goes picture by
// picture and says which moment is shown; fig.goTo(n) jumps to a picture, fig.shown() tells which one it is.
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
  vid.after(bar);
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
    when = document.createElement("div"); when.className = "anim-when"; vid.before(when);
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
  const toggle = () => {
    clearTimeout(timer);
    if (vid.ended) vid.currentTime = 0;
    if (vid.paused) vid.play().catch(() => {}); else vid.pause();
  };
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
  document.addEventListener("fullscreenchange", wake);
  vid.addEventListener("dblclick", full);
  bar.querySelector(".anim-full").addEventListener("click", full);
  vid.addEventListener("click", toggle);
  btn.addEventListener("click", toggle);
  vid.addEventListener("play", () => { btn.textContent = "❚❚"; });
  vid.addEventListener("pause", () => { btn.textContent = "▶"; });
  vid.addEventListener("timeupdate", () => { if (vid.duration && !start) slider.value = 1000 * vid.currentTime / vid.duration; });
  vid.addEventListener("ended", () => { timer = setTimeout(() => { vid.currentTime = 0; vid.play().catch(() => {}); }, 1800); });
  slider.addEventListener("input", () => { if (start) return fig.goTo(+slider.value); clearTimeout(timer); vid.pause(); whenReady(() => { vid.currentTime = slider.value / 1000 * vid.duration; }); });
  fig.addEventListener("click", e => {
    const t = e.target;
    if (t.dataset.step && start) fig.goTo(fig.shown() + +t.dataset.step);
    else if (t.dataset.step) {
      clearTimeout(timer); vid.pause();
      whenReady(() => { vid.currentTime = Math.max(0, Math.min(vid.duration - 0.01, vid.currentTime + frame() * t.dataset.step)); });
    } else if (t.hasAttribute("data-speed")) {
      const s = [1, 0.5, 0.25, 2];
      vid.playbackRate = s[(s.indexOf(vid.playbackRate) + 1) % s.length];
      t.textContent = "speed " + vid.playbackRate + "×";
    }
  });
};
