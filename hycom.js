// The HYCOM block, on hycom.html and on the front page: <div id="hycom"></div> (with data-front on the front page: it starts
// only when it is almost in view, and leaves the address of the page alone). One large map that the page colours itself. The maps are pictures of numbers, made by hycom.py
// (the repository asif-hycom): byte 0 = land, 1 = nothing here, 2 to 255 = lo to hi; drift and currents have two numbers, right (red) and up (green).
(() => {
  const $ = id => document.getElementById(id), home = "https://freegrasss.github.io/asif-hycom/";
  const root = $("hycom"), front = "front" in root.dataset;
  root.innerHTML = `
  <div class="hy-pair">
  <section class="card hy-box" id="hy-box">
    <div class="hy-head"><h2 id="hy-title">HYCOM</h2><div class="hy-tools"><button id="hy-arrows" aria-pressed="true" hidden>Arrows</button><button id="hy-save">Save the picture</button></div></div>
    <div class="hy-stage" id="hy-stage">
      <canvas id="hy-map" role="img" aria-label="Map in the HYCOM model"></canvas>
      <div class="hy-date" id="hy-date"></div>
      <div class="hy-zoom"><button id="hy-in" aria-label="Zoom in">+</button><button id="hy-out" aria-label="Zoom out">−</button><button id="hy-all" aria-label="The whole map" title="The whole map">⌂</button><button id="hy-full" aria-label="Full screen" title="Full screen">⛶</button></div>
      <div class="hy-read" id="hy-read"></div>
      <div class="hy-under" id="hy-under">
        <div class="hy-time" id="hy-time" hidden><button class="anim-play" id="hy-play" aria-label="Play or pause">▶</button><button class="hy-speed" id="hy-speed" title="Speed" aria-label="Speed of the animation">1×</button><div class="hy-track"><input type="range" id="hy-day" min="0" max="0" value="0" aria-label="Day"><span class="hy-mark" id="hy-mark" hidden></span></div></div>
        <div class="hy-legend"><div id="hy-scale"></div><b id="hy-unit"></b></div>
      </div>
    </div>
    <div class="hy-below"><div class="hy-seas" id="hy-modes"></div></div>
    <p class="intro" id="hy-text"></p><p class="feed-src"><span id="hy-note">Loading…</span> <span id="hy-updated"></span></p>
  </section>
  <aside class="hy-side"><nav class="tabs" id="hy-poles" hidden><button class="tab" data-pole="N" aria-selected="true">Arctic</button><button class="tab" data-pole="S">Antarctica</button></nav>
    <div id="hy-kinds" class="hy-kinds"></div></aside>
  <div class="hy-colours"><h3>Colours</h3><div class="hy-pals" id="hy-pals"></div>
      <div class="hy-tune" id="hy-steps" hidden><b>Every</b><span class="hy-seas"></span></div>
      <div class="hy-tune" id="hy-contrast"><b>Contrast</b><label>from <input type="range" id="hy-lo" min="0" max="100" value="0"></label><label>to <input type="range" id="hy-hi" min="0" max="100" value="100"></label></div>
      <div class="hy-tune"><b>Colour</b><label class="hy-wide"><input type="range" id="hy-hue" min="0" max="360" value="0" aria-label="Turn the colours"></label></div>
      <div class="hy-tune"><b>Strength</b><label class="hy-wide"><input type="range" id="hy-sat" min="0" max="200" value="100" aria-label="How strong the colours are"></label></div>
      <div class="hy-tune" id="hy-opts"><label><input type="checkbox" data-o="dark"> Dark land</label><button class="linkbtn" id="hy-reset">Reset</button><button class="linkbtn" id="hy-keep" title="Kept in this browser, on this computer">Save my colours</button></div></div>
  </div>`;
  const canvas = $("hy-map"), ctx = canvas.getContext("2d"), box = $("hy-box"), stage = $("hy-stage"), R = 6371;
  const LANDS = [[186, 179, 164], [44, 47, 52]], SEA = [16, 36, 56], DEEP = [38, 56, 74];
  // colours, from low to high
  const PAL = {
    red: ["Thick is red", ["#173a86", "#2f73c4", "#74b9e8", "#cdeef6", "#fff4b8", "#fdc85c", "#f67f33", "#da2b20", "#930a1f", "#4a0012"]],
    ice: ["Ice blue", ["#0a2a5e", "#1c4f8f", "#3577b5", "#5d9dcd", "#8fc0df", "#bcdcec", "#dcedf5", "#ffffff"]],
    warm: ["Cold to warm", ["#1b2f7d", "#2f6fc4", "#79bbe8", "#d4eef4", "#fff2b5", "#fdb84f", "#ee6a2c", "#c21b1f", "#6b0016"]],
    salt: ["Fresh to salt", ["#2a186c", "#14439c", "#206e8b", "#3c9387", "#5ab978", "#aad85c", "#fdef9a"]],
    speed: ["Slow to fast", ["#0d1b3d", "#1f4e8c", "#2b8fb5", "#6fd0b0", "#f4f0a2", "#fda33b", "#e2361f", "#7a0016"]],
    two: ["Blue and red", ["#053061", "#2166ac", "#67a9cf", "#d1e5f0", "#f7f7f7", "#fddbc7", "#ef8a62", "#b2182b", "#67001f"]],
    lead: ["Leads light up", ["#3b0f70", "#5a2a86", "#40406a", "#1c2c40", "#101f30", "#4a4a20", "#c08a1c", "#ffd23c", "#ffffff"]],
    rainbow: ["Rainbow", ["#30123b", "#4145ab", "#4675ed", "#39a2fc", "#1bcfd4", "#24eca6", "#61fc6c", "#a4fc3b", "#d1e834", "#f3c63a", "#fe9b2d", "#f36315", "#d93806", "#b11901", "#7a0402"]],
    strong: ["Strong contrast", ["#000000", "#0018a8", "#00a2ff", "#c8fbff", "#ffffff", "#ffee00", "#ff7a00", "#e00000", "#5a0000"]],
    stripes: ["Stripes", ["#06123a", "#8fd0ff", "#0b4fa8", "#d6f5ff", "#0c7a5b", "#d9f7a1", "#b88a00", "#fff3a0", "#c23a00", "#ffc4a0", "#8a0014", "#ffb3c8", "#3a0010"]],
    fire: ["Fire", ["#050000", "#5a0a00", "#b32000", "#f06000", "#ffb000", "#fff6c0"]],
    neon: ["Neon", ["#000000", "#3a00ff", "#00c8ff", "#00ff77", "#f6ff00", "#ff7b00", "#ff0099", "#ffffff"]],
    steps: ["Steps", ["#3a3fc4", "#36a9f0", "#12b58a", "#b4e04a", "#ffe53b", "#ff9a1f", "#e6301c", "#ef45b4", "#8a2fd0", "#6b3d1e", "#ffffff", "#8f8f8f",
      "#9a9cf0", "#0b5c94", "#0a5f49", "#5f7f12", "#a08a00", "#a85400", "#7c0f08", "#8c1464", "#d7b0f2", "#c59a78", "#cfd6db", "#3d3d3d"]] };      // a totally different colour for every step of the scale, every half metre for example (Freegrass)
  const K = {   // the maps: group, short name, the values on the scale (they sit at equal distances), colours to choose from, text
    thick: ["Ice", "Thickness", [0, .25, .5, .75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5], ["red"], "How thick the ice is. The model gives the mean thickness of all the ice in a square, ridges included. The old thick ice lies against Greenland and the Canadian islands."],
    open: ["Ice", "Opening: leads", [-10, -5, -2, 0, 2, 5, 10], ["two", "lead"], "Where the ice is pulled apart (red: leads open) and where it is pushed together (blue: ridges form). Worked out from the drift of the ice: how many percent the surface grows or shrinks in a day."],
    drift: ["Ice", "Drift", [0, 5, 10, 15, 20, 30, 40, 60], ["speed"], "How fast the ice moves, and where to. Winds do most of the work. The ice that goes out through Fram Strait, between Greenland and Svalbard, melts in the Atlantic."],
    conc: ["Ice", "Concentration", [15, 30, 45, 60, 70, 80, 90, 95, 100], ["ice", "red"], "How much of the surface is covered with ice. Below 15% it doesn't count as ice."],
    sss: ["The sea surface", "Salinity", [10, 20, 25, 28, 30, 31, 32, 33, 34, 35], ["salt"], "How salty the water at the surface is. The Siberian rivers make the shelves almost fresh; the Atlantic water that comes in is salt. Fresh water freezes more easily, and it keeps the warm salt water below."],
    sst: ["The sea surface", "Temperature", [-1.8, -1, 0, 1, 2, 4, 6, 8, 10, 12], ["warm"], "The temperature of the water at the surface. Under the ice it is at the freezing point, about -1.8 °C."],
    current: ["The sea surface", "Currents", [0, 5, 10, 15, 20, 30, 45, 60, 90], ["speed"], "How fast the water at the surface flows, and where to. Look for the warm current along Norway and the cold one along East Greenland. This is the mean of a day, so the tides are out of it."],
    ssh: ["The sea surface", "Sea level", [-1.2, -.8, -.6, -.4, -.2, 0, .2, .5, 1], ["two"], "How high the sea stands. The Beaufort Gyre is a low dome: the turning current gathers fresh water in the middle. This is the mean of a day; a storm still pushes the water up."],
    t100: ["Under water", "Temperature, 100 m", [-1.8, -1.5, -1, 0, 1, 2, 4, 6, 8], ["warm"], "Just below the cold layer under the ice. In most of the Arctic it is still close to freezing here."],
    t300: ["Under water", "Temperature, 300 m", [-1, -.5, 0, .5, 1, 1.5, 2, 3, 5, 7], ["warm"], "The Atlantic water: it comes in between Svalbard and Norway, sinks under the fresh cold water and flows around the whole Arctic Ocean. There is enough heat in it to melt all the ice, if it could reach it."],
    t700: ["Under water", "Temperature, 700 m", [-1, -.5, 0, .25, .5, 1, 2, 4, 6], ["warm"], "The lower side of the Atlantic water."],
    s100: ["Under water", "Salinity, 100 m", [31, 31.5, 32, 32.5, 33, 33.5, 34, 34.5, 35], ["salt"], "The fresh water of the Beaufort Gyre reaches deep; on the side of the Atlantic it is salt all the way up."] };
  for (const k of ["thick", "open", "drift", "conc"]) K["S_" + k] = [K[k][0], K[k][1], K[k][2], K[k][3], K[k][4]];
  K.S_thick[4] = "How thick the ice is. The model gives the mean thickness of all the ice in a square, ridges included. The thickest ice lies in the west of the Weddell Sea, against the Antarctic Peninsula.";
  K.S_drift[4] = "How fast the ice moves, and where to. Along the coast it drifts to the west; further out, in the belt of the west winds, to the east.";
  K.S_thick[2] = [0, .25, .5, .75, 1, 1.25, 1.5, 2, 2.5, 3, 4];
  let D, south = false, mode = "1m", list = [], key = "thick", day = 0, pic = null, view = { x: .5, y: .5, z: 1 }, arrows = true, colours = {}, look = { range: {} }, painted = null, timer = null, fresh = true;      // fresh: the page opens on today, but the first play starts at the first day (Freegrass)
  try { colours = JSON.parse(localStorage.getItem("hycom-colours") || "{}"); look = { range: {}, ...JSON.parse(localStorage.getItem("hycom-look") || "{}") }; } catch (e) { }
  const cache = new Map(), rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const vector = k => /drift|current/.test(k);
  // the periods. Not longer than a month (Freegrass): a year of maps is 140 MB for every visitor. The year is there, in asif-hycom, for videos on the forum
  const PERIODS = { "2w": ["2 weeks", 14], "1m": ["1 month", 31] };
  const back = d => Math.round((Date.parse(D.now) - Date.parse(d)) / 864e5), period = (k, m) => D.fields[k].days.filter(d => back(d) < PERIODS[m][1]);
  const daysOf = k => period(k, mode);
  const saved = p => (look.mine || []).find(m => m.id === p), base = p => (saved(p) || { p }).p;      // "My colours": sets that the visitor saved, up to four
  const ramp = (p, x) => { p = base(p); const c = PAL[p][1]; if (p === "steps") return rgb(c[Math.max(0, Math.min(9, Math.floor(x * 10)))]);      // only for the little button
    const f = Math.max(0, Math.min(1, x)) * (c.length - 1), i = Math.min(c.length - 2, Math.floor(f)), a = rgb(c[i]), b = rgb(c[i + 1]); return a.map((v, n) => v + (b[n] - v) * (f - i)); };
  const place = (s, v) => { if (v <= s[0]) return 0; for (let i = 1; i < s.length; i++) if (v <= s[i]) return (i - 1 + (v - s[i - 1]) / (s[i] - s[i - 1])) / (s.length - 1); return 1; };
  const value = (s, x) => { const q = Math.max(0, Math.min(1, x)) * (s.length - 1), i = Math.min(s.length - 2, Math.floor(q)); return s[i] + (q - i) * (s[i + 1] - s[i]); };      // the way back: from the place on the scale to the number
  // the steps: where they begin and the three sizes to choose from
  const STEPS = { thick: [0, .25, .5, 1], open: [-10, 1, 2, 5], drift: [0, 5, 10, 20], conc: [0, 5, 10, 20], sss: [26, .5, 1, 2], sst: [-2, .5, 1, 2], current: [0, 5, 10, 20], ssh: [-1.2, .1, .2, .4], t100: [-2, .5, 1, 2], t300: [-1, .5, 1, 2], t700: [-1, .25, .5, 1], s100: [31, .25, .5, 1] };
  const stepsOf = k => STEPS[k.replace("S_", "")], sizes = k => stepsOf(k).slice(1);
  const sizeOf = k => (look.size || {})[k] || sizes(k)[1];
  const stepped = k => base(palette(k)) === "steps";
  // four ready to use (its own colours first), and four patterns to colour with the sliders (Freegrass: that is what the sliders are for)
  const ready = k => [...new Set([...K[k][3], "strong", "rainbow", "neon"])].slice(0, 4), patterns = k => ["stripes", "ice", "two", "steps", "fire"].filter(p => !ready(k).includes(p)).slice(0, 4);
  const choices = k => [...ready(k), ...patterns(k)];
  const own = (k, p = palette(k)) => (patterns(k).includes(p) ? "~" : "") + p;   // the name under which the sliders are remembered: a pattern never changes a ready set
  const palette = k => choices(k).includes(colours[k]) || saved(colours[k]) ? colours[k] : K[k][3][0];
  // the place on the scale (0 to 1) to a colour; the visitor can put all the colours on a part of the scale, for more contrast
  // the standard look: thick ice red with the colours on 0 to 70% of the scale, and dark land (Freegrass, 23 Dec 2026)
  const rangeOf = k => look.range[k] || (k === "thick" ? [0, .7] : [0, 1]), darkLand = () => look.dark ?? true;
  const tone = (k, x) => { if (stepped(k)) { const s = K[k][2], z = sizeOf(k), c = PAL.steps[1]; return tint(own(k), rgb(c[Math.max(0, Math.floor((value(s, x) - stepsOf(k)[0]) / z + 1e-6)) % c.length])); }
    const [a, b] = rangeOf(k); return tint(own(k), ramp(palette(k), Math.max(0, Math.min(1, (x - a) / (b - a))))); };
  // the colour sliders, remembered for each set of colours: every colour turned round the colour wheel (0 to 360 degrees), and stronger or weaker (100 = as it is); dark stays dark
  const tint = (p, c) => { const h = ((look.hue || {})[p] || 0) * Math.PI / 180, s = ((look.sat || {})[p] ?? 100) / 100; if (!h && s === 1) return c; const [R0, G, B] = c, y = .299 * R0 + .587 * G + .114 * B, u = R0 - y, v = B - y, co = Math.cos(h) * s, si = Math.sin(h) * s;
    const u2 = u * co - v * si, v2 = u * si + v * co; return [y + u2, y - (.299 * u2 + .114 * v2) / .587, y + v2].map(q => Math.max(0, Math.min(255, q))); };
  const load = (d, k, small) => { const id = `${d}/${k}${small ? "_s" : ""}`; if (cache.has(id)) return cache.get(id);
    const p = new Promise((ok, no) => { const im = new Image(); im.crossOrigin = "anonymous"; im.onerror = no; im.onload = () => { const c = document.createElement("canvas"); c.width = im.naturalWidth; c.height = im.naturalHeight; const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0); const px = x.getImageData(0, 0, c.width, c.height).data; if (vector(k)) return ok({ n: c.width, px, step: 4 }); const one = new Uint8Array(px.length / 4); for (let i = 0; i < one.length; i++) one[i] = px[i * 4]; ok({ n: c.width, px: one, step: 1 }); }; im.src = `${home}${id}.webp?v=${encodeURIComponent(D.updated)}`; });
    p.catch(() => cache.delete(id)); cache.set(id, p); const big = [...cache.keys()].filter(q => !q.endsWith("_s")); if (big.length > (vector(k) ? 20 : 60)) cache.delete(big[0]); return p; };
  // numbers to colours
  const paint = (k, p) => { const F = D.fields[k], S = K[k][2], out = document.createElement("canvas"); out.width = out.height = p.n; const c = out.getContext("2d"), im = c.createImageData(p.n, p.n), o = im.data, a = p.px, step = (F.hi - F.lo) / 253;
    const land = LANDS[darkLand() ? 1 : 0], none = K[k][0] === "Under water" ? DEEP : SEA;
    if (!vector(k)) { const lut = new Uint8ClampedArray(768); for (let b = 0; b < 256; b++) lut.set(b === 0 ? land : b === 1 ? none : tone(k, place(S, F.lo + (b - 2) * step)), b * 3); for (let j = 0, i = 0; j < a.length; j++, i += 4) { const b = a[j] * 3; o[i] = lut[b]; o[i + 1] = lut[b + 1]; o[i + 2] = lut[b + 2]; o[i + 3] = 255; } }
    else { const top = S[S.length - 1], lut = new Uint8ClampedArray(1024 * 3); for (let b = 0; b < 1024; b++) lut.set(tone(k, place(S, b / 1023 * top)), b * 3);
      for (let i = 0; i < a.length; i += 4) { let q; if (a[i + 2] < 128) { q = a[i + 2] < 1 ? land : none; o[i] = q[0]; o[i + 1] = q[1]; o[i + 2] = q[2]; } else { const u = F.lo + (a[i] - 2) * step, v = F.lo + (a[i + 1] - 2) * step, b = Math.min(1023, Math.round(Math.sqrt(u * u + v * v) / top * 1023)) * 3; o[i] = lut[b]; o[i + 1] = lut[b + 1]; o[i + 2] = lut[b + 2]; } o[i + 3] = 255; } }
    c.putImageData(im, 0, 0); return out; };
  // places on the map, 0 to 1 from the left and from the top
  const at = (lat, lon) => { const q = 2 * R * Math.tan((90 - Math.abs(lat)) / 2 * Math.PI / 180), a = (lon + (south ? 0 : 45)) * Math.PI / 180; return [.5 + q * Math.sin(a) / (2 * D.lim), .5 + (south ? -1 : 1) * q * Math.cos(a) / (2 * D.lim)]; };
  const where = (x, y) => { const X = (x - .5) * 2 * D.lim, Y = (y - .5) * 2 * D.lim * (south ? -1 : 1); let lon = Math.atan2(X, Y) * 180 / Math.PI - (south ? 0 : 45); if (lon < -180) lon += 360; return [90 - 2 * Math.atan(Math.hypot(X, Y) / (2 * R)) * 180 / Math.PI, lon]; };
  const frame = () => { const W = canvas.width, H = canvas.height, s = Math.max(W, H) * (document.fullscreenElement ? Math.min(W, H) / Math.max(W, H) : 1) * view.z, w = W / s, h = H / s; const keep = (c, half) => half >= .5 ? .5 : Math.max(half, Math.min(1 - half, c)); view.x = keep(view.x, w / 2); view.y = keep(view.y, h / 2); return { W, H, s, x0: view.x - w / 2, y0: view.y - h / 2 }; };
  const draw = () => { if (!painted) return; const f = frame(), dpr = f.W / canvas.clientWidth; ctx.fillStyle = "#0b1b2b"; ctx.fillRect(0, 0, f.W, f.H); ctx.imageSmoothingEnabled = f.s / painted.width < 2.5; ctx.imageSmoothingQuality = "high";
    ctx.drawImage(painted, -f.x0 * f.s, -f.y0 * f.s, f.s, f.s); const sx = x => (x - f.x0) * f.s, sy = y => (y - f.y0) * f.s;
    ctx.save(); ctx.strokeStyle = "rgba(255,255,255,.28)"; ctx.lineWidth = dpr * .8; ctx.setLineDash([4 * dpr, 5 * dpr]); ctx.font = `600 ${11 * dpr}px system-ui, sans-serif`; ctx.fillStyle = "rgba(255,255,255,.75)";
    for (const la of [60, 70, 80]) { const y = at(la, south ? 180 : -45)[1]; ctx.beginPath(); ctx.arc(sx(.5), sy(.5), (y - .5) * f.s, 0, 7); ctx.stroke(); const [tx, ty] = at(la, south ? -140 : 178); ctx.fillText(la + (south ? "° S" : "° N"), sx(tx) + 4 * dpr, sy(ty) - 4 * dpr); }
    for (let lo = -180; lo < 180; lo += 30) { const a = at(88, lo), b = at(50, lo); ctx.beginPath(); ctx.moveTo(sx(a[0]), sy(a[1])); ctx.lineTo(sx(b[0]), sy(b[1])); ctx.stroke(); } ctx.restore();
    if (vector(key) && arrows && pic) { const F = D.fields[key], st = (F.hi - F.lo) / 253, gap = 26 * dpr, most = /drift/.test(key) ? 45 : 60; ctx.lineCap = "round";
      for (const [w, c] of [[2.6 * dpr, "rgba(0,0,0,.45)"], [1.25 * dpr, "#fff"]]) { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath();
        for (let y = gap / 2; y < f.H; y += gap) for (let x = gap / 2; x < f.W; x += gap) { const mx = Math.floor((x / f.s + f.x0) * pic.n), my = Math.floor((y / f.s + f.y0) * pic.n); if (mx < 0 || my < 0 || mx >= pic.n || my >= pic.n) continue; const i = (my * pic.n + mx) * 4; if (pic.px[i + 2] < 128) continue;
          const u = F.lo + (pic.px[i] - 2) * st, v = -(F.lo + (pic.px[i + 1] - 2) * st), q = Math.hypot(u, v); if (q < most * .03) continue; const L = gap * .85 * Math.min(1, .3 + .7 * q / most), dx = u / q * L / 2, dy = v / q * L / 2, hx = x + dx, hy = y + dy, a = Math.atan2(dy, dx), n = L * .34;
          ctx.moveTo(x - dx, y - dy); ctx.lineTo(hx, hy); ctx.moveTo(hx - n * Math.cos(a - .5), hy - n * Math.sin(a - .5)); ctx.lineTo(hx, hy); ctx.lineTo(hx - n * Math.cos(a + .5), hy - n * Math.sin(a + .5)); } ctx.stroke(); } } };
  const size = () => { const full = document.fullscreenElement === stage, dpr = Math.min(2, devicePixelRatio || 1), w = canvas.parentNode.clientWidth, h = full ? innerHeight : Math.min(w, Math.max(420, innerHeight * .94)); canvas.style.height = h + "px"; canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); draw(); };
  const long = d => new Date(d).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const num = v => { const a = Math.abs(v), s = a >= 20 ? v.toFixed(0) : a >= 10 ? v.toFixed(1) : v.toFixed(2); return s.replace("-", "−"); };
  const scale = () => { const S = K[key][2], F = D.fields[key], g = []; for (let i = 0; i < 200; i++) g.push(`rgb(${tone(key, (i + .5) / 200).map(Math.round)}) ${i / 2}% ${(i + 1) / 2}%`);
    $("hy-scale").innerHTML = `<div class="hy-bar" style="background:linear-gradient(90deg,${g.join(",")})"></div><div class="hy-ticks">${S.map(v => `<span>${String(v).replace("-", "−")}</span>`).join("")}</div>`; $("hy-unit").textContent = F.unit; };
  const tell = () => { const d = list[day], late = D.now && d > (D.run || D.now); $("hy-title").innerHTML = `${D.fields[key].name}<span${late ? ' class="ahead"' : ""}>${long(d)}${late ? " · forecast" : ""}</span>`; $("hy-day").max = list.length - 1; mark(); $("hy-time").hidden = list.length < 2; $("hy-modes").innerHTML = Object.keys(PERIODS).map(m => `<button data-m="${m}" aria-pressed="${m === mode}">${PERIODS[m][0]}</button>`).join(""); $("hy-date").innerHTML = `<b>${long(d)}</b>${late ? ` <i>forecast</i>` : ""}<span>${D.fields[key].name}</span>`; $("hy-text").textContent = K[key][4]; $("hy-day").value = day; $("hy-arrows").hidden = !vector(key); $("hy-arrows").setAttribute("aria-pressed", arrows);
    const button = p => { const g = [], free = patterns(key).includes(p); for (let i = 0; i < 40; i++) g.push(`rgb(${tint(own(key, p), ramp(p, (i + .5) / 40)).map(Math.round)}) ${i * 2.5}% ${i * 2.5 + 2.5}%`);
      return `<button data-p="${p}" aria-pressed="${p === palette(key)}"><i style="background:linear-gradient(90deg,${g.join(",")})"></i>${free && p === "ice" ? "One colour" : free && p === "two" ? "Two colours" : p === "fire" ? "Dark to light" : p === "red" && !key.endsWith("thick") ? "Blue to red" : saved(p) ? "" : PAL[p][0]}</button>`; };
    $("hy-pals").innerHTML = ready(key).map(button).join("") + "<b>Patterns, to colour yourself</b>" + patterns(key).map(button).join("") + ((look.mine || []).length ? "<b>My colours</b>" + look.mine.map((m, i) => button(m.id).replace("</button>", `Mine ${i + 1}<u data-del="${m.id}" title="Remove">×</u></button>`)).join("") : "");
    $("hy-steps").hidden = !stepped(key); $("hy-contrast").hidden = stepped(key); if (stepped(key)) $("hy-steps").querySelector("span").innerHTML = sizes(key).map(z => `<button data-z="${z}" aria-pressed="${z === sizeOf(key)}">${key.endsWith("thick") ? (z < 1 ? z * 100 + " cm" : z + " m") : `${z} ${D.fields[key].unit}`}</button>`).join("");
    $("hy-keep").hidden = (look.mine || []).length > 3; $("hy-opts").querySelector("input").checked = darkLand(); const [lo, hi] = rangeOf(key); $("hy-lo").value = lo * 100; $("hy-hi").value = hi * 100; $("hy-hue").value = (look.hue || {})[own(key)] || 0; $("hy-sat").value = (look.sat || {})[own(key)] ?? 100; document.querySelectorAll("#hy-kinds [data-k]").forEach(b => b.setAttribute("aria-pressed", b.dataset.k === key)); scale(); };
  const lastReal = () => list.some(d => d > (D.run || D.now)) ? list.filter(d => d <= (D.run || D.now)).pop() : "";   // empty without a forecast
  // the mark on the slider where the forecast begins
  const mark = () => { const n = list.indexOf(lastReal()), el = $("hy-mark"); el.hidden = n < 0; if (n < 0) return; const x = (n + 1) / (list.length - 1); el.style.left = `calc(${x * 100}% + ${8 - x * 16}px)`; el.classList.toggle("left", x > .55);
    el.innerHTML = `<b>forecast from ${new Date(list[n + 1]).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" })}</b>`; };
  let turn = 0;
  const show = async () => { const t = ++turn; tell(); box.classList.add("busy"); try { const p = await load(list[day], key); if (t !== turn) return; pic = p; painted = paint(key, p); draw(); $("hy-note").textContent = ""; } catch (e) { if (t === turn) $("hy-note").textContent = "This map could not be loaded."; } if (t === turn) box.classList.remove("busy"); };
  const thumbs = async () => { for (const c of document.querySelectorAll("#hy-kinds canvas, #hy-poles canvas")) { const k = c.dataset.c; try { const p = await load(D.now || D.days[D.days.length - 1], k, true), q = paint(k, p); c.width = c.height = q.width; c.getContext("2d").drawImage(q, 0, 0); } catch (e) { } } };
  const stop = () => { clearTimeout(timer); timer = null; $("hy-play").textContent = "▶"; };
  const go = z => { const q = view.z * z; view.z = Math.max(1, Math.min(16, q)); if (view.z === 1) view.x = view.y = .5; canvas.style.cursor = view.z > 1 ? "grab" : "crosshair"; draw(); };
  const full = () => { if (document.fullscreenElement) document.exitFullscreen(); else if (stage.requestFullscreen) stage.requestFullscreen().catch(() => { }); };
  // another map, pole or period: stay as close as possible to the same day
  const choose = (k, m) => { const was = list[day]; if (k) key = k; if (m) mode = m; list = daysOf(key); const goal = Date.parse(was || D.run || D.now || list[list.length - 1]); day = list.reduce((b, d, i) => Math.abs(Date.parse(d) - goal) < Math.abs(Date.parse(list[b]) - goal) ? i : b, 0);  };
  const kinds = () => { const have = Object.keys(K).filter(k => D.fields[k] && k.startsWith("S_") === south), groups = [...new Set(have.map(k => K[k][0]))];
    $("hy-kinds").innerHTML = groups.map(g => `<div><h3>${g}</h3><div class="hy-small">${have.filter(k => K[k][0] === g).map(k => `<button data-k="${k}"><canvas data-c="${k}" width="10" height="10"></canvas><span>${K[k][1]}</span></button>`).join("")}</div></div>`).join("");
    $("hy-poles").querySelectorAll("button").forEach(b => b.setAttribute("aria-selected", (b.dataset.pole === "S") === south)); };
  const remember = () => { if (!front) history.replaceState(null, "", "#" + key); };
  const pole = s => { stop(); south = s; view = { x: .5, y: .5, z: 1 }; const other = (s ? "S_" : "") + key.replace("S_", ""); choose(D.fields[other] ? other : s ? "S_thick" : "thick"); kinds(); show(); thumbs(); remember(); };
  const start = d => { D = d; const want = front ? "" : location.hash.slice(1); if (K[want]) key = want;
    if (!D.fields[key]) key = "thick"; south = key.startsWith("S_"); $("hy-poles").hidden = !D.fields.S_thick; choose(); kinds();
    $("hy-updated").textContent = "Updated " + D.updated; size(); show(); thumbs(); };
  $("hy-kinds").onclick = e => { const b = e.target.closest("[data-k]"); if (!b) return; choose(b.dataset.k); remember(); show(); const q = box.getBoundingClientRect(); if (q.top < 0 || q.top > innerHeight * .6) box.scrollIntoView({ behavior: "smooth" }); };
  $("hy-poles").onclick = e => { const b = e.target.closest("[data-pole]"); if (b) pole(b.dataset.pole === "S"); };
  $("hy-modes").onclick = e => { const b = e.target.closest("[data-m]"); if (b) { const on = timer; stop(); choose(null, b.dataset.m); day = 0; fresh = false; show(); if (on) $("hy-play").click(); } };      // a period starts at its beginning
  $("hy-keep").onclick = () => { const p = palette(key), m = { id: "mine" + Date.now(), p: base(p), h: (look.hue || {})[own(key)] || 0, s: (look.sat || {})[own(key)] ?? 100, r: look.range[key] || null, z: stepped(key) ? sizeOf(key) : 0 }; look.mine = [...(look.mine || []), m].slice(0, 4); use(m); recolour(); thumbs(); };
  const use = m => { colours[key] = m.id; (look.hue = look.hue || {})[m.id] = m.h; (look.sat = look.sat || {})[m.id] = m.s; if (m.r) look.range[key] = m.r; else delete look.range[key]; if (m.z && sizes(key).includes(m.z)) (look.size = look.size || {})[key] = m.z; };
  $("hy-steps").onclick = e => { const b = e.target.closest("[data-z]"); if (b) { (look.size = look.size || {})[key] = +b.dataset.z; recolour(); thumbs(); } };
  $("hy-pals").onclick = e => { const del = e.target.closest("[data-del]"); if (del) { const id = del.dataset.del; look.mine = look.mine.filter(m => m.id !== id); for (const k in colours) if (colours[k] === id) delete colours[k]; recolour(); return thumbs(); }
    const b = e.target.closest("[data-p]"); if (!b) return; if (saved(b.dataset.p)) { use(saved(b.dataset.p)); recolour(); return thumbs(); } colours[key] = b.dataset.p; recolour(); thumbs(); };
  const recolour = () => { try { localStorage.setItem("hycom-colours", JSON.stringify(colours)); localStorage.setItem("hycom-look", JSON.stringify(look)); } catch (x) { } tell(); if (pic) { painted = paint(key, pic); draw(); } };
  $("hy-opts").querySelector("input").onchange = e => { look.dark = e.target.checked; recolour(); thumbs(); };
  const reach = e => { let a = +$("hy-lo").value, b = +$("hy-hi").value; if (b - a < 5) { if (e.target.id === "hy-lo") a = b - 5; else b = a + 5; } a = Math.max(0, Math.min(95, a)); b = Math.max(a + 5, b); look.range[key] = [a / 100, b / 100]; recolour(); };
  $("hy-lo").oninput = $("hy-hi").oninput = reach; $("hy-lo").onchange = $("hy-hi").onchange = () => thumbs();
  for (const [id, n] of [["hy-hue", "hue"], ["hy-sat", "sat"]]) { $(id).oninput = e => { (look[n] = look[n] || {})[own(key)] = +e.target.value; recolour(); }; $(id).onchange = () => thumbs(); }
  $("hy-reset").onclick = () => { if (saved(palette(key))) { use(saved(palette(key))); recolour(); return thumbs(); } for (const n of ["hue", "sat"]) if (look[n]) delete look[n][own(key)]; delete look.range[key]; delete look.dark; recolour(); thumbs(); };
  $("hy-day").oninput = () => { stop(); fresh = false; day = +$("hy-day").value; show(); };
  const SPEEDS = [1, 2, 4, .5]; let speed = SPEEDS.includes(look.speed) ? look.speed : 1; const tempo = () => { $("hy-speed").textContent = (speed === .5 ? "½" : speed) + "×"; }; tempo();
  $("hy-speed").onclick = () => { speed = look.speed = SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length]; tempo(); try { localStorage.setItem("hycom-look", JSON.stringify(look)); } catch (x) { } };
  // playing, with a stop at the end (none where the forecast begins: the mark on the slider is enough, Freegrass)
  $("hy-play").onclick = () => { if (timer) return stop(); if (fresh) { fresh = false; day = -1; } $("hy-play").textContent = "❚❚";
    const next = async () => { const mine = timer; day = (day + 1) % list.length; const t0 = performance.now(); for (let i = 1; i <= (speed > 1 ? 5 : 2); i++) load(list[(day + i) % list.length], key).catch(() => { }); await show(); if (timer !== mine) return;
      timer = setTimeout(next, Math.max(15, (day === list.length - 1 ? 1900 : 450 / speed) - (performance.now() - t0))); };
    timer = setTimeout(next, 0); };
  $("hy-in").onclick = () => go(1.6); $("hy-out").onclick = () => go(1 / 1.6); $("hy-full").onclick = full; $("hy-all").onclick = () => go(0); $("hy-arrows").onclick = () => { arrows = !arrows; tell(); draw(); };
  $("hy-save").onclick = () => { const c = document.createElement("canvas"), h = Math.round(canvas.width * .11); c.width = canvas.width; c.height = canvas.height + h; const x = c.getContext("2d"), u = canvas.width / 1000; x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(canvas, 0, 0); x.fillStyle = "#13293d"; x.font = `700 ${24 * u}px system-ui, sans-serif`; x.fillText(`${D.fields[key].name}, ${long(list[day])}${D.now && list[day] > (D.run || D.now) ? " (forecast)" : ""}`, 16 * u, canvas.height + 32 * u);
    const S = K[key][2], bw = 560 * u, by = canvas.height + 48 * u; for (let i = 0; i < bw; i++) { x.fillStyle = `rgb(${tone(key, i / bw).map(Math.round)})`; x.fillRect(16 * u + i, by, 1.5, 14 * u); } x.fillStyle = "#13293d"; x.font = `600 ${13 * u}px system-ui, sans-serif`; x.textAlign = "center"; S.forEach((v, i) => x.fillText(v, 16 * u + bw * i / (S.length - 1) + (i ? i === S.length - 1 ? -8 * u : 0 : 6 * u), by + 30 * u)); x.textAlign = "left"; x.fillText(D.fields[key].unit, 24 * u + bw, by + 12 * u); x.textAlign = "right"; x.font = `italic ${13 * u}px system-ui, sans-serif`; x.fillText("Model: US Navy ESPC-D V02 (HYCOM + CICE), HYCOM.org", c.width - 16 * u, canvas.height + 28 * u); x.fillText("Map: ASIF Charts", c.width - 16 * u, canvas.height + 46 * u);
    const a = document.createElement("a"); a.download = `HYCOM ${D.fields[key].name} ${list[day]}.png`; a.href = c.toDataURL("image/png"); a.click(); };
  // the value under the pointer, dragging, and the double click: out of the zoom first, then full screen
  let live = false, idle = null; const wake = () => { stage.classList.remove("idle"); clearTimeout(idle); if (document.fullscreenElement === stage) idle = setTimeout(() => stage.classList.add("idle"), 2600); };
  ["pointermove", "pointerdown", "keydown"].forEach(n => stage.addEventListener(n, wake, { passive: true })); stage.addEventListener("pointerleave", () => live = false);
  let drag = null; const read = e => { if (!pic) return; const q = canvas.getBoundingClientRect(), f = frame(), x = (e.clientX - q.left) * f.W / q.width / f.s + f.x0, y = (e.clientY - q.top) * f.H / q.height / f.s + f.y0, el = $("hy-read"); if (x < 0 || y < 0 || x >= 1 || y >= 1) return el.textContent = ""; const i = (Math.floor(y * pic.n) * pic.n + Math.floor(x * pic.n)) * pic.step, F = D.fields[key], st = (F.hi - F.lo) / 253, [la, lo] = where(x, y), a = pic.px; let v;
    if (vector(key)) v = a[i + 2] < 1 ? "land" : a[i + 2] < 128 ? "no ice" : num(Math.hypot(F.lo + (a[i] - 2) * st, F.lo + (a[i + 1] - 2) * st)) + " " + F.unit; else v = a[i] === 0 ? "land" : a[i] === 1 ? (K[key][0] === "Ice" ? "no ice" : "not so deep") : (a[i] === 255 ? "more than " : "") + num(F.lo + (a[i] - 2) * st) + " " + F.unit;
    el.innerHTML = `<b>${v}</b> ${la.toFixed(1)}° ${south ? "S" : "N"}, ${Math.abs(lo).toFixed(1)}° ${lo < 0 ? "W" : "E"}`; };
  canvas.addEventListener("pointermove", e => { read(e); if (!drag || view.z === 1 && !document.fullscreenElement) return; const f = frame(), q = f.W / canvas.clientWidth; view.x = drag.x - (e.clientX - drag.px) * q / f.s; view.y = drag.y - (e.clientY - drag.py) * q / f.s; draw(); });
  canvas.addEventListener("pointerdown", e => { live = true; read(e); drag = { px: e.clientX, py: e.clientY, x: view.x, y: view.y }; if (view.z > 1) { canvas.setPointerCapture(e.pointerId); canvas.style.touchAction = "none"; canvas.style.cursor = "grabbing"; } else canvas.style.touchAction = "pan-y"; });
  canvas.style.touchAction = "pan-y";
  ["pointerup", "pointercancel"].forEach(n => canvas.addEventListener(n, () => { drag = null; canvas.style.cursor = view.z > 1 ? "grab" : "crosshair"; })); canvas.addEventListener("pointerleave", () => { if (!drag) $("hy-read").textContent = ""; });
  const fingers = new Map(); let pinch = null; canvas.addEventListener("pointerdown", e => { if (e.pointerType === "touch") { fingers.set(e.pointerId, e); if (fingers.size === 2) { const [a, b] = [...fingers.values()]; pinch = { d: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), z: view.z }; drag = null; } } });
  canvas.addEventListener("pointermove", e => { if (!fingers.has(e.pointerId)) return; fingers.set(e.pointerId, e); if (pinch && fingers.size === 2) { const [a, b] = [...fingers.values()]; view.z = Math.max(1, Math.min(16, pinch.z * Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY) / pinch.d)); drag = null; draw(); } }); ["pointerup", "pointercancel"].forEach(n => canvas.addEventListener(n, e => { fingers.delete(e.pointerId); if (fingers.size < 2) pinch = null; }));
  // one click plays or pauses (after a moment, because it can still become a double click); dragging the map is not a click
  let clicked = null, from = null; canvas.addEventListener("pointerdown", e => { from = [e.clientX, e.clientY]; });
  canvas.addEventListener("click", e => { clearTimeout(clicked); if (e.detail > 1 || list.length < 2 || from && Math.hypot(e.clientX - from[0], e.clientY - from[1]) > 4) return; clicked = setTimeout(() => $("hy-play").click(), 230); });
  canvas.addEventListener("dblclick", () => { clearTimeout(clicked); if (view.z > 1) go(0); else full(); });
  canvas.addEventListener("wheel", e => { if (!document.fullscreenElement && !e.ctrlKey && !live) return; e.preventDefault(); const q = canvas.getBoundingClientRect(), f = frame(), mx = (e.clientX - q.left) * f.W / q.width, my = (e.clientY - q.top) * f.H / q.height, X = mx / f.s + f.x0, Y = my / f.s + f.y0; view.z = Math.max(1, Math.min(16, view.z * Math.exp(-e.deltaY * .0015))); const g = frame(); view.x = X - (mx - f.W / 2) / g.s; view.y = Y - (my - f.H / 2) / g.s; canvas.style.cursor = view.z > 1 ? "grab" : "crosshair"; draw(); }, { passive: false });
  addEventListener("resize", () => D && size()); document.addEventListener("fullscreenchange", () => { wake(); if (D) setTimeout(size, 60); });
  addEventListener("keydown", e => { if (!D || front && !live || /input|textarea/i.test(e.target.tagName) && e.target.id !== "hy-day") return; if (e.key === "ArrowLeft" && day > 0 && e.target.id !== "hy-day") { stop(); fresh = false; day--; show(); } if (e.key === "ArrowRight" && day < list.length - 1 && e.target.id !== "hy-day") { stop(); fresh = false; day++; show(); } });
  const begin = () => fetch(home + "hycom.json", { cache: "no-store" }).then(r => r.ok ? r.json() : Promise.reject()).then(start).catch(() => { $("hy-note").textContent = "The maps could not be loaded. Try again in a few minutes."; });
  if (front && "IntersectionObserver" in window) new IntersectionObserver((e, o) => { if (e.some(x => x.isIntersecting)) { o.disconnect(); begin(); } }, { rootMargin: "500px" }).observe(root); else begin();
})();
