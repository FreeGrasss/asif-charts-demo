// The real currents on the map of the Arctic (map.html): the US Navy's ocean model (ESPC-D V02, HYCOM), the average of the 15th of every month of 2026, at four depths.
// data/currents/mean_<depth>.webp are pictures of numbers, 1600 by 1600 cells of 5 km on the same kind of map as assets/atlas.webp: red is the speed to the
// right, green upwards, as 128 + 127 * sign * sqrt(metres a second), 0 is land or too shallow. Made by tools/atlas/currents.py (run it in the test lane).
// atlas.js calls seaFlow(stage, view) once and then .depth(d) and .show(yes); the lines are drawn again in every picture, so zooming and dragging just works.
window.seaFlow = (stage, view, picture) => {
  const S = 1600, KM = 5, HALF = 3956.6, N = 5200, TAIL = 14, cv = document.createElement("canvas"), c = cv.getContext("2d"), kept = {};
  cv.className = "at-water"; cv.hidden = true; stage.prepend(cv); const ground = new Image(); ground.src = picture;
  let U = null, V = null, shade = null, on = false, asked = null, seen = true, last = 0;
  const px = new Float32Array(N * TAIL), py = new Float32Array(N * TAIL), age = new Int16Array(N), life = new Int16Array(N), quick = new Float32Array(N);
  const cell = m => ((m / 500 - 1) * HALF + S * KM / 2) / KM, map = q => ((q * KM - S * KM / 2) / HALF + 1) * 500;      // from the map (0 to 1000) to the cells, and back
  const read = d => kept[d] = kept[d] || fetch(`data/currents/mean_${d}.webp`).then(r => { if (!r.ok) throw new Error("currents"); return r.blob(); }).then(b => createImageBitmap(b, { premultiplyAlpha: "none", colorSpaceConversion: "none" })).then(m => {
    const a = document.createElement("canvas"); a.width = a.height = S; const x = a.getContext("2d", { willReadFrequently: true }); x.drawImage(m, 0, 0); const im = x.getImageData(0, 0, S, S), p = im.data, u = new Float32Array(S * S), v = new Float32Array(S * S);
    const un = q => { const a = (q - 128) / 127; return Math.sign(a) * a * a; };
    for (let i = 0, k = 0; i < S * S; i++, k += 4) { if (!p[k]) { u[i] = NaN; p[k + 3] = 0; continue; } u[i] = un(p[k]); v[i] = un(p[k + 1]); const s = Math.min(1, Math.sqrt(Math.hypot(u[i], v[i]) / .3)); p[k] = 20 + 235 * s ** 2.2; p[k + 1] = 60 + 170 * s; p[k + 2] = 130 + 60 * s; p[k + 3] = 255 * Math.min(.85, s * 1.05); }
    x.putImageData(im, 0, 0); return { u, v, shade: a }; });
  const born = (k, old) => { for (let n = 0; n < 30; n++) { const x = cell(view.x + Math.random() * view.w), y = cell(view.y + Math.random() * view.w), i = (y | 0) * S + (x | 0); if (x < 1 || y < 1 || x >= S - 1 || y >= S - 1 || Number.isNaN(U[i])) continue; if (Math.hypot(U[i], V[i]) < .012 && n < 20) continue; for (let j = 0; j < TAIL; j++) { px[k * TAIL + j] = x; py[k * TAIL + j] = y; } life[k] = 70 + Math.random() * 110; age[k] = old ? Math.random() * life[k] : 0; quick[k] = 0; return; } age[k] = life[k] = 0; };
  const step = () => { const rate = 1.9 * Math.pow(view.w / 1000, .75) / .1;                    // cells per picture for water of one metre a second, slower when you come closer
    for (let k = 0; k < N; k++) { if (++age[k] > life[k]) { born(k); continue; } const o = k * TAIL; for (let j = TAIL - 1; j > 0; j--) { px[o + j] = px[o + j - 1]; py[o + j] = py[o + j - 1]; } const x = px[o], y = py[o], X = x | 0, Y = y | 0, a = x - X, b = y - Y, i = Y * S + X; if (X < 1 || Y < 1 || X >= S - 2 || Y >= S - 2) { life[k] = 0; continue; }
      const mix = F => (F[i] * (1 - a) + F[i + 1] * a) * (1 - b) + (F[i + S] * (1 - a) + F[i + S + 1] * a) * b; let u = mix(U), v = mix(V); if (Number.isNaN(u)) { u = U[i]; v = V[i]; } if (Number.isNaN(u)) { life[k] = Math.min(life[k], age[k] + 6); continue; } const s = Math.hypot(u, v), f = rate * Math.pow(Math.max(s, .004), -.35) * .42; quick[k] = s; px[o] = x + u * f; py[o] = y - v * f; } };
  const draw = t => { if (!on) { asked = null; return; } asked = requestAnimationFrame(draw); if (!seen || !U || t - last < 30) return; last = t; step();
    const dpr = Math.min(2, devicePixelRatio || 1), W = Math.round(stage.clientWidth * dpr), H = W; if (cv.width !== W) { cv.width = W; cv.height = H; } const k = W / view.w, X = q => (map(q) - view.x) * k, Y = q => (map(q) - view.y) * k;
    c.clearRect(0, 0, W, H); c.imageSmoothingEnabled = true; if (ground.complete && ground.naturalWidth) { const g = ground.naturalWidth / 1000; c.drawImage(ground, view.x * g, view.y * g, view.w * g, view.w * g, 0, 0, W, H); } c.drawImage(shade, X(0), Y(0), X(S) - X(0), Y(S) - Y(0)); c.lineCap = "round";
    for (let g = 0; g < 3; g++) { c.beginPath(); c.strokeStyle = ["rgba(255,255,255,.42)", "rgba(255,255,255,.72)", "rgba(255,250,225,.98)"][g]; c.lineWidth = [1, 1.35, 1.9][g] * dpr;
      for (let q = 0; q < N; q++) { if (age[q] >= life[q] || age[q] < 3) continue; const s = quick[q]; if ((s < .04 ? 0 : s < .12 ? 1 : 2) !== g) continue; const o = q * TAIL, x = X(px[o]), y = Y(py[o]); if (x < -20 || y < -20 || x > W + 20 || y > H + 20) continue; c.moveTo(x, y); for (let j = 2; j < TAIL; j += 2) c.lineTo(X(px[o + j]), Y(py[o + j])); }
      c.stroke(); } };
  new IntersectionObserver(e => { seen = e[0].isIntersecting; }).observe(stage);
  return {
    show(yes) { on = yes; cv.hidden = !yes; if (yes && !asked) asked = requestAnimationFrame(draw); },
    depth(d) { return read(d).then(q => { U = q.u; V = q.v; shade = q.shade; for (let k = 0; k < N; k++) born(k, true); }); },
    speed(x, y) { if (!U) return null; const i = (cell(y) | 0) * S + (cell(x) | 0), s = Math.hypot(U[i], V[i]); return Number.isNaN(s) ? null : s; }
  };
};
