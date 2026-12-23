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
      <div class="hy-zoom"><button id="hy-in" aria-label="Zoom in">+</button><button id="hy-out" aria-label="Zoom out">−</button><button id="hy-all" aria-label="The whole map" title="The whole map">⌂</button><button id="hy-full" aria-label="Full screen" title="Full screen">⛶</button><button id="hy-paint" aria-label="Colour settings" title="Colour settings"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M12 3a9 9 0 0 0 0 18c1 0 1.7-.8 1.7-1.7 0-.5-.2-.8-.4-1.1-.3-.3-.4-.7-.4-1.1 0-.9.7-1.6 1.6-1.6h2A4.5 4.5 0 0 0 21 11c0-4.400-4-8-9-8ZM6.500 12.700a1.500 1.500 0 1 1 0-3 1.500 1.500 0 0 1 0 3Zm3-4a1.500 1.500 0 1 1 0-3 1.500 1.500 0 0 1 0 3Zm5 0a1.500 1.500 0 1 1 0-3 1.500 1.500 0 0 1 0 3Zm3 4a1.500 1.500 0 1 1 0-3 1.500 1.500 0 0 1 0 3Z"/></svg></button></div>
      <div class="hy-read" id="hy-read"></div>
      <div class="hy-under" id="hy-under">
        <div class="hy-time" id="hy-time" hidden><button class="anim-play" id="hy-play" aria-label="Play or pause">▶</button><button class="hy-speed" id="hy-speed" title="Speed" aria-label="Speed of the animation">1×</button><div class="hy-track"><input type="range" id="hy-day" min="0" max="0" value="0" aria-label="Day"><span class="hy-mark" id="hy-mark" hidden></span></div></div>
        <div class="hy-legend"><div id="hy-scale"></div><b id="hy-unit"></b></div>
      </div>
    </div>
    <div class="hy-below"><div class="hy-seas" id="hy-modes"></div></div>
    <p class="intro" id="hy-text"></p><p class="feed-src"><span id="hy-note">Loading…</span> <span id="hy-updated"></span></p>
  </section>
  <aside class="hy-side"><nav class="tabs" id="hy-poles" hidden><button class="tab" data-pole="" aria-selected="true">Arctic</button><button class="tab" data-pole="S_">Antarctica</button><button class="tab" data-pole="O_">Okhotsk</button></nav>
    <div id="hy-kinds" class="hy-kinds"></div></aside>
  <div class="hy-colours"><div class="hy-chead"><h3>Colours</h3><button class="linkbtn" id="hy-open" aria-expanded="false">⚙ Colour settings</button></div>
    <div id="hy-sets"><div class="hy-pals" id="hy-pals"></div><p class="hy-why" id="hy-why"></p></div></div>
  <section class="card hy-set" id="hy-set" aria-label="Colour settings" hidden><div class="hy-chead"><h3>Colour settings</h3><button id="hy-shut" aria-label="Close" title="Close">×</button></div><div id="hy-body"></div>
    <div class="hy-ask" id="hy-ask" role="alertdialog" aria-label="Save your changes?" hidden><p><b></b> If you don't, your changes are gone.</p><div><button class="main" data-ask="save">Save</button><button data-ask="as">Save as a new one</button><button data-ask="no">Don't save</button><button data-ask="back">Go on changing</button></div></div></section>
  </div>`;
  const canvas = $("hy-map"), ctx = canvas.getContext("2d"), box = $("hy-box"), stage = $("hy-stage"), R = 6371;
  const LANDS = [[186, 179, 164], [44, 47, 52]], SEA = [16, 36, 56], DEEP = [38, 56, 74];
  // colours, from low to high
  const PAL = {
    red: ["Blue to red", ["#173a86", "#2f73c4", "#74b9e8", "#cdeef6", "#fff4b8", "#fdc85c", "#f67f33", "#da2b20", "#930a1f", "#4a0012"]],
    gofs: ["Navy", ["#ffffff", "#faeefe", "#f3d8fd", "#edc4fc", "#e7b0fa", "#e09cf9", "#da88f8", "#d473f7", "#ce5ff5", "#c74bf4", "#c137f3", "#bb1bf5", "#ae05f9", "#9900fb", "#8700fc", "#7900fc", "#6800fc", "#5400fc", "#4000fc", "#2c00fa", "#0e00f1", "#01069b", "#03223a", "#073a4e", "#0c5069", "#156f89", "#23989b", "#32b4b4", "#46cfcf", "#5ce9e9", "#67f8f2", "#49f0c3", "#30dc93", "#1bad74", "#0c7d47", "#14751e", "#329000", "#6bcc00", "#b4e900", "#e7dc00", "#e58e00", "#e54100", "#cf0000", "#770000", "#190000"]],      // read off the scale of a GOFS 3.1 map of the Navy (9 March 2020), sent by Freegrass
    navy: ["Navy classic", ["#cccccc", "#cf0000", "#e60000", "#ff1500", "#ff8d00", "#ffbd00", "#f8da00", "#e8f000", "#c4fc00", "#58ff00", "#00f700", "#00df00", "#00c700", "#00a400", "#00aa8b", "#00aaab", "#009ecf", "#0090dd", "#007ddd", "#0038dd", "#0000bd", "#4d00a0", "#830094", "#830094"]],      // from Freegrass's own HYCOM script (nipy_spectral_r with its bands); he says the Navy used these before 2018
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
    thick: ["Ice", "Thickness", [0, .25, .5, .75, 1, 1.25, 1.5, 2, 2.5, 3, 4, 5], ["gofs", "navy"], "How thick the ice is. The model gives the mean thickness of all the ice in a square, ridges included. The old thick ice lies against Greenland and the Canadian islands."],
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
  for (const z of ["S_", "O_"]) for (const k of ["thick", "open", "drift", "conc"]) K[z + k] = [K[k][0], K[k][1], K[k][2], K[k][3], K[k][4]];
  K.S_thick[4] = "How thick the ice is. The model gives the mean thickness of all the ice in a square, ridges included. The thickest ice lies in the west of the Weddell Sea, against the Antarctic Peninsula.";
  K.O_thick[4] = "The Sea of Okhotsk. Its ice comes as far south as the latitude of Venice, and all of it is new ice, every winter again. North is up here.";
  K.O_drift[4] = "How fast the ice moves, and where to. Along Sakhalin it drifts to the south, down to Hokkaido in Japan.";
  K.O_conc[4] = "How much of the sea is covered with ice.";
  K.S_drift[4] = "How fast the ice moves, and where to. Along the coast it drifts to the west; further out, in the belt of the west winds, to the east.";
  K.S_thick[2] = [0, .25, .5, .75, 1, 1.25, 1.5, 2, 2.5, 3, 4];
  let D, zone = "", south = false, mode = "1m", list = [], key = "thick", day = 0, pic = null, view = { x: .5, y: .5, z: 1 }, arrows = true, colours = {}, look = {}, painted = null, timer = null, fresh = true;      // fresh: the page opens on today, but the first play starts at the first day (Freegrass)
  try { colours = JSON.parse(localStorage.getItem("hycom-colours") || "{}"); look = JSON.parse(localStorage.getItem("hycom-look") || "{}"); } catch (e) { }
  const cache = new Map(), rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const vector = k => /drift|current/.test(k);
  // the periods: name, days back, with the forecast behind it or not, explanation. Not longer than two months (Freegrass): a year of maps is 140 MB for every visitor. The year is there, in asif-hycom, for videos on the forum
  const PERIODS = { "1d": ["1 day", 2, false, "Yesterday and today: what changed in a day"], "5d": ["5 days", 5, false, "The last five days, without the forecast"], "2w": ["2 weeks", 14, true, "The last two weeks and the forecast"], "1m": ["1 month", 31, true, "The last month and the forecast"], "2m": ["2 months", 61, true, "The last two months and the forecast"], "fc": ["Forecast", 1, true, "Today and the days that the model looks ahead"] };
  const back = d => Math.round((Date.parse(D.now) - Date.parse(d)) / 864e5), period = (k, m) => [...new Set([...(D.fields[k].daily || []), ...D.fields[k].days])].sort().filter(d => back(d) < PERIODS[m][1] && (PERIODS[m][2] || back(d) >= 0));
  // which periods a map has: some maps are made every other day or every five days, not every map has a forecast, and older days are still being fetched
  const offers = (k, m) => { const l = period(k, m); return l.length > 1 && (m !== "fc" || back(l[l.length - 1]) < 0) && (m !== "2m" || back(l[0]) > 45); };
  const daysOf = k => period(k, mode);
  const bare = k => k.replace(/^[SO]_/, ""), stepsOf = k => STEPS[bare(k)];
  // Two kinds of sets. The ready ones never change (Freegrass: "they all need a setting that can't be changed"). An own set is kept in
  // look.own: { id, name, from: the ready set it began as, kind: smooth or steps, cols, rep: repeat the colours, h: turned, s: strength, maps: { map: { r: part of the scale, z: size of the steps } } }
  const STEPS = { thick: [0, .25, .5, 1], open: [-10, 1, 2, 5], drift: [0, 5, 10, 20], conc: [0, 5, 10, 20], sss: [26, .5, 1, 2], sst: [-2, .5, 1, 2], current: [0, 5, 10, 20], ssh: [-1.2, .1, .2, .4], t100: [-2, .5, 1, 2], t300: [-1, .5, 1, 2], t700: [-1, .25, .5, 1], s100: [31, .25, .5, 1] };      // where the steps begin, and round sizes; the third is the standard one
  const sizes = k => { const F = D.fields[k], fine = 1.5 * (F.hi - F.lo) / 253; return [.2, .4, .6, .8, 1, 1.2, 1.6, 2, 3, 4, 6, 8].map(f => +(f * stepsOf(k)[1]).toFixed(3)).filter(z => z >= fine); };      // not finer than the numbers in the pictures
  // four ready sets a map, not more (Freegrass): its own first, then these. For the thickness the Navy's colours of 2018 to 2024 are the standard, because people know them
  const ready = k => [...new Set([...K[k][3], ...(k.endsWith("thick") ? [] : ["strong"]), "steps", "ice"])].slice(0, 4);
  const saved = p => (look.own || []).find(m => m.id === p), MOST = 8;
  const palette = k => ready(k).includes(colours[k]) || saved(colours[k]) ? colours[k] : K[k][3][0];
  const standard = (k, p) => (k === "thick" || p === "steps" && k.endsWith("thick")) && p !== "navy" && p !== "gofs" ? [0, .7] : [0, 1];
  const darkLand = () => look.dark ?? true;
  const spec = (k, p = palette(k)) => { const m = saved(p), q = m && (m.maps || {})[k] || {}; return m ? { ...m, r: q.r || standard(k), z: q.z || stepsOf(k)[2] } : { id: p, kind: p === "steps" ? "steps" : "smooth", cols: p !== "steps" ? PAL[p][1] : PAL[k.endsWith("thick") ? "red" : K[k][3][0]][1], rep: false, h: 0, s: 100, r: standard(k, p), z: stepsOf(k)[p === "steps" && k.endsWith("thick") ? 1 : 2] }; };      // Steps: the colours of the map itself, cut into steps from low to high; for the thickness Freegrass's own blue to red, every 25 cm
  const mix = (a, b, f) => a.map((v, i) => v + (b[i] - v) * f);
  const place = (s, v) => { if (v <= s[0]) return 0; for (let i = 1; i < s.length; i++) if (v <= s[i]) return (i - 1 + (v - s[i - 1]) / (s[i] - s[i - 1])) / (s.length - 1); return 1; };
  const value = (s, x) => { const q = Math.max(0, Math.min(1, x)) * (s.length - 1), i = Math.min(s.length - 2, Math.floor(q)); return s[i] + (q - i) * (s[i + 1] - s[i]); };      // the way back: from the place on the scale to the number
  // from the place on the scale (0 to 1) to a colour. One colour alone runs from pale to dark, or takes turns with its own pale shade
  const toner = (k, p) => { const m = spec(k, p), S = K[k][2], c = m.cols.map(h => turned(rgb(h), m.h, m.s)), white = [255, 255, 255], [a, b] = m.r;
    const flow = c.length > 1 ? c : [mix(c[0], white, .85), c[0], mix(c[0], [0, 0, 0], .65)], turns = c.length > 1 ? c : [c[0], mix(c[0], white, .6)];
    const run = x => { const f = Math.max(0, Math.min(1, (x - a) / (b - a))) * (flow.length - 1), i = Math.min(flow.length - 2, Math.floor(f)); return mix(flow[i], flow[i + 1], f - i); };
    if (m.kind !== "steps") return run;
    const from = stepsOf(k)[0]; return x => { const n = Math.max(0, Math.floor((value(S, x) - from) / m.z + 1e-6)); return m.rep ? turns[n % turns.length] : run(place(S, from + (n + .5) * m.z)); }; };
  // every colour turned round the colour wheel (0 to 360 degrees), and stronger or weaker (100 = as it is); dark stays dark
  const turned = (c, deg, strong) => { const h = (deg || 0) * Math.PI / 180, s = (strong ?? 100) / 100; if (!h && s === 1) return c; const [R0, G, B] = c, y = .299 * R0 + .587 * G + .114 * B, u = R0 - y, v = B - y, co = Math.cos(h) * s, si = Math.sin(h) * s;
    const u2 = u * co - v * si, v2 = u * si + v * co; return [y + u2, y - (.299 * u2 + .114 * v2) / .587, y + v2].map(q => Math.max(0, Math.min(255, q))); };
  // a day that is over never changes, so it keeps its address: the browser needs to fetch it only once. The forecast does change with every update
  const load = (d, k, small) => { const id = `${d}/${k}${small ? "_s" : ""}`; if (cache.has(id)) return cache.get(id);
    const p = new Promise((ok, no) => { const im = new Image(); im.crossOrigin = "anonymous"; im.onerror = no; im.onload = () => { const c = document.createElement("canvas"); c.width = im.naturalWidth; c.height = im.naturalHeight; const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0); const px = x.getImageData(0, 0, c.width, c.height).data; if (vector(k)) return ok({ n: c.width, px, step: 4 }); const one = new Uint8Array(px.length / 4); for (let i = 0; i < one.length; i++) one[i] = px[i * 4]; ok({ n: c.width, px: one, step: 1 }); }; im.src = `${home}${id}.webp?v=${!small && d <= D.now && !(D.redo || []).includes(d) ? "day" : encodeURIComponent(D.updated)}`; });
    p.catch(() => cache.delete(id)); cache.set(id, p); const big = [...cache.keys()].filter(q => !q.endsWith("_s")); if (big.length > (vector(k) ? 20 : 60)) cache.delete(big[0]); return p; };
  // numbers to colours
  const paint = (k, p) => { const F = D.fields[k], S = K[k][2], tone = toner(k), out = document.createElement("canvas"); out.width = out.height = p.n; const c = out.getContext("2d"), im = c.createImageData(p.n, p.n), o = im.data, a = p.px, step = (F.hi - F.lo) / 253;
    const land = LANDS[darkLand() ? 1 : 0], none = K[k][0] === "Under water" ? DEEP : SEA;
    if (!vector(k)) { const lut = new Uint8ClampedArray(768); for (let b = 0; b < 256; b++) lut.set(b === 0 ? land : b === 1 ? none : tone(place(S, F.lo + (b - 2) * step)), b * 3); for (let j = 0, i = 0; j < a.length; j++, i += 4) { const b = a[j] * 3; o[i] = lut[b]; o[i + 1] = lut[b + 1]; o[i + 2] = lut[b + 2]; o[i + 3] = 255; } }
    else { const top = S[S.length - 1], lut = new Uint8ClampedArray(1024 * 3); for (let b = 0; b < 1024; b++) lut.set(tone(place(S, b / 1023 * top)), b * 3);
      for (let i = 0; i < a.length; i += 4) { let q; if (a[i + 2] < 128) { q = a[i + 2] < 1 ? land : none; o[i] = q[0]; o[i + 1] = q[1]; o[i + 2] = q[2]; } else { const u = F.lo + (a[i] - 2) * step, v = F.lo + (a[i + 1] - 2) * step, b = Math.min(1023, Math.round(Math.sqrt(u * u + v * v) / top * 1023)) * 3; o[i] = lut[b]; o[i + 1] = lut[b + 1]; o[i + 2] = lut[b + 2]; } o[i + 3] = 255; } }
    c.putImageData(im, 0, 0); return out; };
  // places on the map, 0 to 1 from the left and from the top
  // the frame of the map: half its width in km, the longitude that points down (up for Antarctica), and how far its middle lies below the Pole
  const view0 = () => zone === "O_" ? D.frames.O_ : { lim: D.lim, lon0: south ? 0 : -45, cy: 0 };
  const at = (lat, lon) => { const { lim, lon0, cy } = view0(), q = 2 * R * Math.tan((90 - Math.abs(lat)) / 2 * Math.PI / 180), a = (lon - lon0) * Math.PI / 180, Y = (south ? 1 : -1) * q * Math.cos(a); return [.5 + q * Math.sin(a) / (2 * lim), .5 - (Y - cy) / (2 * lim)]; };
  const where = (x, y) => { const { lim, lon0, cy } = view0(), X = (x - .5) * 2 * lim, Y = -(y - .5) * 2 * lim + cy; let lon = Math.atan2(X, south ? Y : -Y) * 180 / Math.PI + lon0; if (lon < -180) lon += 360; if (lon > 180) lon -= 360; return [90 - 2 * Math.atan(Math.hypot(X, Y) / (2 * R)) * 180 / Math.PI, lon]; };
  const frame = () => { const W = canvas.width, H = canvas.height, s = Math.max(W, H) * (document.fullscreenElement ? Math.min(W, H) / Math.max(W, H) : 1) * view.z, w = W / s, h = H / s; const keep = (c, half) => half >= .5 ? .5 : Math.max(half, Math.min(1 - half, c)); view.x = keep(view.x, w / 2); view.y = keep(view.y, h / 2); return { W, H, s, x0: view.x - w / 2, y0: view.y - h / 2 }; };
  const draw = () => { if (!painted) return; const f = frame(), dpr = f.W / canvas.clientWidth; ctx.fillStyle = "#0b1b2b"; ctx.fillRect(0, 0, f.W, f.H); ctx.imageSmoothingEnabled = f.s / painted.width < 2.5; ctx.imageSmoothingQuality = "high";
    ctx.drawImage(painted, -f.x0 * f.s, -f.y0 * f.s, f.s, f.s); const sx = x => (x - f.x0) * f.s, sy = y => (y - f.y0) * f.s;
    ctx.save(); ctx.strokeStyle = "rgba(255,255,255,.28)"; ctx.lineWidth = dpr * .8; ctx.setLineDash([4 * dpr, 5 * dpr]); ctx.font = `600 ${11 * dpr}px system-ui, sans-serif`; ctx.fillStyle = "rgba(255,255,255,.75)";
    const okh = zone === "O_", mid = at(90, 0); for (const la of okh ? [45, 50, 55, 60] : [60, 70, 80]) { const y = at(la, view0().lon0)[1]; ctx.beginPath(); ctx.arc(sx(mid[0]), sy(mid[1]), Math.abs(y - mid[1]) * f.s, 0, 7); ctx.stroke(); const [tx, ty] = at(la, okh ? 162.5 : south ? -140 : 178); ctx.fillText(la + (south ? "° S" : "° N"), sx(tx) + 4 * dpr, sy(ty) - 4 * dpr); }
    for (let lo = -180; lo < 180; lo += okh ? 10 : 30) { const a = at(okh ? 75 : 88, lo), b = at(okh ? 40 : 50, lo); ctx.beginPath(); ctx.moveTo(sx(a[0]), sy(a[1])); ctx.lineTo(sx(b[0]), sy(b[1])); ctx.stroke(); } ctx.restore();
    if (vector(key) && arrows && pic) { const F = D.fields[key], st = (F.hi - F.lo) / 253, gap = 26 * dpr, most = /drift/.test(key) ? 45 : 60; ctx.lineCap = "round";
      for (const [w, c] of [[2.6 * dpr, "rgba(0,0,0,.45)"], [1.25 * dpr, "#fff"]]) { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath();
        for (let y = gap / 2; y < f.H; y += gap) for (let x = gap / 2; x < f.W; x += gap) { const mx = Math.floor((x / f.s + f.x0) * pic.n), my = Math.floor((y / f.s + f.y0) * pic.n); if (mx < 0 || my < 0 || mx >= pic.n || my >= pic.n) continue; const i = (my * pic.n + mx) * 4; if (pic.px[i + 2] < 128) continue;
          const u = F.lo + (pic.px[i] - 2) * st, v = -(F.lo + (pic.px[i + 1] - 2) * st), q = Math.hypot(u, v); if (q < most * .03) continue; const L = gap * .85 * Math.min(1, .3 + .7 * q / most), dx = u / q * L / 2, dy = v / q * L / 2, hx = x + dx, hy = y + dy, a = Math.atan2(dy, dx), n = L * .34;
          ctx.moveTo(x - dx, y - dy); ctx.lineTo(hx, hy); ctx.moveTo(hx - n * Math.cos(a - .5), hy - n * Math.sin(a - .5)); ctx.lineTo(hx, hy); ctx.lineTo(hx - n * Math.cos(a + .5), hy - n * Math.sin(a + .5)); } ctx.stroke(); } } };
  const size = () => { const full = document.fullscreenElement === stage, dpr = Math.min(2, devicePixelRatio || 1), w = canvas.parentNode.clientWidth, h = full ? innerHeight : Math.min(w, Math.max(420, innerHeight * .94)); canvas.style.height = h + "px"; canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); draw(); };
  const long = d => new Date(d).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const num = v => { const a = Math.abs(v), s = a >= 20 ? v.toFixed(0) : a >= 10 ? v.toFixed(1) : v.toFixed(2); return s.replace("-", "−"); };
  const stripe = (k, p, n) => { const tone = toner(k, p), g = []; for (let i = 0; i < n; i++) g.push(`rgb(${tone((i + .5) / n).map(Math.round)}) ${i / n * 100}% ${(i + 1) / n * 100}%`); return g.join(","); };
  const nice = (v, k = key) => { const u = D.fields[k].unit; return u === "m" && k.endsWith("thick") && Math.abs(v) < 1 && v ? Math.round(v * 100) + " cm" : `${String(+v.toFixed(2)).replace("-", "−")} ${u}`; };
  const title = p => p === "ice" && !K[key][3].includes("ice") ? "One colour" : p === "two" && !K[key][3].includes("two") ? "Two colours" : p === "fire" ? "Dark to light" : saved(p) ? saved(p).name : PAL[p][0];
  const WHY = { gofs: "The colours of the Navy's own maps from 2018 to 2024. White and purple is thin ice, the dark edge is at about 1.4 metres, and yellow and red is very thick ice.", navy: "Colours like those of the older HYCOM maps, from before 2018. Mind the order: thin ice is red, thick ice is blue and purple.", warm: "Blue is cold, red is warm.", salt: "Purple and blue are fresh, yellow is salt.", speed: "Dark blue is slow, red is fast.", red: "Blue is low, red is high.", strong: "The colours jump from dark to bright and back, so small differences stand out.", rainbow: "Many colours: easy to tell values apart. The bright edges are in the colours, not in the ice.", neon: "Very bright colours on black, to make weak patterns visible.", stripes: "Dark and light take turns, like the height lines on a map. Every change from dark to light is a change in value.", ice: "From dark to light in one colour: quiet, and it shows the big picture without false edges.", two: "Blue on one side, red on the other, pale in the middle.", steps: "Flat colours with a sharp edge, from low to high, like the height lines on a map.", lead: "Quiet where little happens, yellow where the ice opens.", fire: "From black to pale yellow." };
  const why = () => { const m = spec(key), S = K[key][2], [a, b] = m.r.map(x => value(S, x)); let s = saved(m.id) ? (m.kind === "steps" ? "Your own steps." : "Your own colours.") : WHY[m.id] || "";
    if (m.kind === "steps") s += ` A new colour every ${nice(m.z)}.${m.rep && m.cols.length < (S[S.length - 1] - stepsOf(key)[0]) / m.z ? " When the colours run out, they start again." : ""}`; else if (m.r[0] > 0 || m.r[1] < 1) s += ` The colours run from ${nice(a)} to ${nice(b)}; outside that the last colour stays.`; return s; };
  const scale = () => { const S = K[key][2], F = D.fields[key], g = stripe(key, palette(key), 500);
    $("hy-scale").innerHTML = `<div class="hy-bar" style="background:linear-gradient(90deg,${g})"></div><div class="hy-ticks">${S.map(v => `<span>${String(v).replace("-", "−")}</span>`).join("")}</div>`; $("hy-unit").textContent = F.unit; };
  // Buttons are only built again when something about them changed, and never while the mouse is down on them: otherwise the button is
  // swapped between pressing and letting go, and the click is lost. That happened with every picture while the map played (Freegrass)
  let pressed = false, waiting = false; const put = (el, html) => { if (el.made === html) return; if (pressed) { waiting = true; return; } el.made = html; el.innerHTML = html; };
  addEventListener("pointerdown", e => { pressed = root.contains(e.target); }, true);
  for (const n of ["pointerup", "pointercancel"]) addEventListener(n, () => setTimeout(() => { pressed = false; if (waiting) { waiting = false; tell(); } }), true);
  const tell = () => { const d = list[day], late = D.now && d > (D.run || D.now); $("hy-title").innerHTML = `${D.fields[key].name}<span${late ? ' class="ahead"' : ""}>${long(d)}${late ? " · forecast" : ""}</span>`; $("hy-day").max = list.length - 1; mark(); $("hy-time").hidden = list.length < 2; put($("hy-modes"), Object.keys(PERIODS).filter(m => offers(key, m)).map(m => `<button data-m="${m}" title="${PERIODS[m][3]}" aria-pressed="${m === mode}">${PERIODS[m][0]}</button>`).join("")); $("hy-date").innerHTML = `<b>${long(d)}</b>${late ? ` <i>forecast</i>` : ""}<span>${D.fields[key].name}</span>`; $("hy-text").textContent = K[key][4]; $("hy-day").value = day; $("hy-arrows").hidden = !vector(key); $("hy-arrows").setAttribute("aria-pressed", arrows);
    const button = p => `<button data-p="${p}" aria-pressed="${p === palette(key)}"${p === palette(key) ? ' title="Click again to change these colours"' : ""}><i style="background:linear-gradient(90deg,${stripe(key, p, 60)})"></i>${esc(title(p))}</button>`;
    put($("hy-pals"), ready(key).map(button).join("") + "<b>Your own</b>" + (look.own || []).map(m => button(m.id)).join("") + ((look.own || []).length < MOST ? `<button data-new title="Starts as a copy of the colours you see now"><i class="hy-plus">+</i>Make one</button>` : ""));
    $("hy-why").textContent = why(); document.querySelectorAll("#hy-kinds [data-k]").forEach(b => b.setAttribute("aria-pressed", b.dataset.k === key)); scale(); settings(); };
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
  const choose = (k, m) => { const was = list[day]; if (k) key = k; if (m) mode = m; if (!offers(key, mode)) mode = "1m"; list = daysOf(key); const goal = Date.parse(was || D.run || D.now || list[list.length - 1]); day = list.reduce((b, d, i) => Math.abs(Date.parse(d) - goal) < Math.abs(Date.parse(list[b]) - goal) ? i : b, 0);  };
  const kinds = () => { const have = Object.keys(K).filter(k => D.fields[k] && (k.match(/^[SO]_/) || [""])[0] === zone), groups = [...new Set(have.map(k => K[k][0]))];
    $("hy-kinds").innerHTML = groups.map(g => `<div><h3>${g}</h3><div class="hy-small">${have.filter(k => K[k][0] === g).map(k => `<button data-k="${k}"><canvas data-c="${k}" width="10" height="10"></canvas><span>${K[k][1]}</span></button>`).join("")}</div></div>`).join("");
    $("hy-poles").querySelectorAll("button").forEach(b => b.setAttribute("aria-selected", b.dataset.pole === zone)); };
  const remember = () => { if (!front) history.replaceState(null, "", "#" + key); };
  const pole = z => { stop(); zone = z; south = z === "S_"; view = { x: .5, y: .5, z: 1 }; const other = z + bare(key); choose(D.fields[other] ? other : z + "thick"); kinds(); show(); thumbs(); remember(); };
  const start = d => { D = d; const want = front ? "" : location.hash.slice(1); if (K[want]) key = want;
    if (!D.fields[key]) key = "thick"; zone = (key.match(/^[SO]_/) || [""])[0]; south = zone === "S_"; $("hy-poles").hidden = !D.fields.S_thick; $("hy-poles").lastElementChild.hidden = !D.fields.O_thick; choose(); kinds();
    $("hy-updated").textContent = "Updated " + D.updated; size(); show(); thumbs(); };
  $("hy-kinds").onclick = e => { const b = e.target.closest("[data-k]"); if (!b) return; choose(b.dataset.k); remember(); show(); const q = box.getBoundingClientRect(); if (q.top < 0 || q.top > innerHeight * .6) box.scrollIntoView({ behavior: "smooth" }); };
  $("hy-poles").onclick = e => { const b = e.target.closest("[data-pole]"); if (b) pole(b.dataset.pole); };
  $("hy-modes").onclick = e => { const b = e.target.closest("[data-m]"); if (b) { const on = timer; stop(); choose(null, b.dataset.m); day = 0; fresh = false; show(); if (on) $("hy-play").click(); } };      // a period starts at its beginning
  // the settings box. It shows the settings of the set in use. A ready set never changes: the first change makes a copy of it, "your own"
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // Changes are only kept when the visitor saves them: until then they are in the page alone, and after a reload everything is as it was (Freegrass)
  const unsaved = {}, came = {};      // of every changed set: how it was before ("new": it did not exist), and which set was in use before a new one
  const keep = () => { const own = (look.own || []).filter(o => unsaved[o.id] !== "new").map(o => unsaved[o.id] ? JSON.parse(unsaved[o.id]) : o), c = { ...colours }; for (const k in c) if (unsaved[c[k]] === "new") { if (came[c[k]]) c[k] = came[c[k]]; else delete c[k]; }
    try { localStorage.setItem("hycom-colours", JSON.stringify(c)); localStorage.setItem("hycom-look", JSON.stringify({ ...look, ...(look.own ? { own } : {}) })); } catch (x) { } };
  const recolour = () => { keep(); tell(); if (pic) { painted = paint(key, pic); draw(); } };
  const few = c => c.length > 24 ? Array.from({ length: 24 }, (_, i) => c[Math.round(i * (c.length - 1) / 23)]) : [...c];      // a ready set can have more colours than there is room for in the box
  const copy = () => { const m = spec(key); look.own = look.own || []; if (look.own.length >= MOST) return null; let n = 1; while (look.own.some(q => q.name === "My colours " + n)) n++;
    const c = { id: "own" + Date.now(), name: "My colours " + n, from: m.from || m.id, kind: m.kind, cols: few(m.cols), rep: !!m.rep, h: m.h, s: m.s, maps: { [key]: { r: [...m.r], z: m.z } } }; look.own.push(c); colours[key] = c.id; return c; };
  const change = f => { const from = palette(key), was = saved(from), m = was || copy(); if (!m) { $("hy-full8").hidden = false; return; } if (!(m.id in unsaved)) { unsaved[m.id] = was ? JSON.stringify(was) : "new"; came[m.id] = from; } said = ""; const q = (m.maps = m.maps || {})[key] = m.maps[key] || {}; f(m, q); recolour(); };
  // back to how it was before the changes
  const revert = id => { if (unsaved[id] === "new") { look.own = look.own.filter(o => o.id !== id); for (const k in colours) if (colours[k] === id) { if (came[id] && came[id] !== id) colours[k] = came[id]; else delete colours[k]; } } else if (unsaved[id]) look.own[look.own.findIndex(o => o.id === id)] = JSON.parse(unsaved[id]); delete unsaved[id]; built = ""; };
  // a set of its own for the changes; the old one stays as it was. Gives false when there is no room for one more
  const saveAs = m => { if (look.own.length >= MOST) { $("hy-full8").hidden = false; $("hy-full8").scrollIntoView({ block: "nearest" }); return false; }
    const c = JSON.parse(JSON.stringify(m)), old = unsaved[m.id], stem = m.name.replace(/ \d+$/, ""); let n = 2; while (look.own.some(o => o.name === `${stem} ${n}`)) n++; c.id = "own" + Date.now(); c.name = `${stem} ${n}`; delete c.kept;
    if (old && old !== "new") look.own[look.own.findIndex(o => o.id === m.id)] = JSON.parse(old); delete unsaved[m.id]; look.own.push(c); for (const k in colours) if (colours[k] === m.id && (k === key || !(m.maps || {})[k])) colours[k] = c.id; colours[key] = colours[key] === m.id ? c.id : colours[key];
    said = `Saved as ${c.name}.${old && old !== "new" ? ` ${m.name} is as it was.` : ""} You can change the name at the top.`; return true; };
  // leaving a set with changes that are not saved: ask first. next: what the visitor was doing
  let asking = null; const quiet = () => { asking = null; $("hy-ask").hidden = true; };
  const leave = next => { const m = saved(palette(key)); if (!m || !unsaved[m.id]) return next(); if (asking) return; asking = { m, next }; $("hy-ask").querySelector("b").textContent = `Do you want to save ${m.name}?`; $("hy-ask").querySelector("[data-ask=as]").hidden = unsaved[m.id] === "new"; $("hy-ask").hidden = false; $("hy-ask").scrollIntoView({ block: "nearest", behavior: "smooth" }); $("hy-ask").querySelector("button").focus({ preventScroll: true }); };
  addEventListener("beforeunload", e => { if (Object.keys(unsaved).length) e.preventDefault(); });
  let said = "", built = "", opened = false, held = false;      // held: a slider or a colour is being changed. Then the box is not built again, or it would vanish under the hand
  const SETS = { "One": ["#1f6fd6"], "Two": ["#0b3c8c", "#ffd23c"], "Three": ["#1c4fb0", "#f7f7f7", "#c4161c"], "Many": ["#eaf6ff", "#9fd3f5", "#4aa3df", "#1f63b5", "#1b9e77", "#66c23a", "#d9e021", "#ffc61a", "#ff8a1e", "#e8412c", "#b3125f", "#6a1b9a"] };
  const settings = () => { const el = $("hy-body"); $("hy-set").hidden = !opened; $("hy-open").setAttribute("aria-expanded", opened); if (!opened) { built = ""; return; }
    const m = { ...spec(key), cols: few(spec(key).cols) }, own = saved(m.id), S = K[key][2], Z = sizes(key), steps = m.kind === "steps", part = !(steps && m.rep), shape = [m.id, key, m.kind, m.rep, m.cols.length].join();
    if (shape !== built && pressed && built) waiting = true; else if (shape !== built && !(held && built)) { built = shape; el.innerHTML = `
      ${own ? `<p class="hy-mine"><input id="hy-name" maxlength="24" value="${esc(own.name)}" aria-label="Name"> <button class="linkbtn" data-do="remove">Remove</button></p>`
        : `<p class="hy-help"><b>${esc(title(m.id))}</b> is a ready set and stays as it is. Change anything below, and you get your own copy.</p>`}
      <p class="hy-help hy-warn" id="hy-full8" hidden>You have ${MOST} sets of your own. Remove one first.</p>
      <h4>Smooth or steps?</h4><div class="hy-seas"><button data-kind="smooth" aria-pressed="${!steps}">Smooth</button><button data-kind="steps" aria-pressed="${steps}">Steps</button></div>
      <p class="hy-help">${steps ? "Every step is one flat colour, with a sharp edge to the next. Good for small differences, and for reading the value." : "The colours flow into each other. Good for the big picture."}</p>
      ${steps ? `<h4>Size of the steps: <span id="hy-zt"></span></h4><div class="hy-line"><button data-z="-1" aria-label="Smaller steps">−</button><input type="range" id="hy-z" min="0" max="${Z.length - 1}" aria-label="Size of the steps"><button data-z="1" aria-label="Bigger steps">+</button></div><p class="hy-help">Smaller steps show more detail, bigger steps give a quieter map.</p>` : ""}
      <h4>Colours</h4><div class="hy-seas">${Object.keys(SETS).map(n => `<button data-set="${n}">${n}</button>`).join("")}</div>
      <div class="hy-cols">${m.cols.map((c, i) => `<span><input type="color" data-i="${i}" value="${c}" aria-label="Colour ${i + 1}">${m.cols.length > 1 ? `<button data-off="${i}" aria-label="Remove colour ${i + 1}" title="Remove">×</button>` : ""}</span>`).join("")}${m.cols.length < 24 ? `<button data-do="add" class="hy-add" title="One more colour" aria-label="One more colour">+</button>` : ""}</div>
      <p class="hy-help">Click a colour to change it. The first is for the lowest values.${m.cols.length === 1 ? (steps && m.rep ? " One colour takes turns with a pale shade of itself." : " One colour runs from pale to dark.") : ""}</p>
      ${steps ? `<div class="hy-seas"><button data-rep="0" aria-pressed="${!m.rep}">From low to high</button><button data-rep="1" aria-pressed="${!!m.rep}">Take turns</button></div><p class="hy-help">${m.rep ? "The colours follow each other step by step, and start again when they run out. With two colours you get height lines." : "The colours are spread over the whole scale, so low and high never look the same."}</p>` : ""}
      ${part ? `<h4>Contrast: <span id="hy-rt"></span></h4><div class="hy-line"><label>from <input type="range" id="hy-lo" min="0" max="100"></label><label>to <input type="range" id="hy-hi" min="0" max="100"></label></div><p class="hy-help">All the colours on a smaller part of the scale: more contrast there, none outside it.</p>` : ""}
      <h4>All colours together</h4><div class="hy-line"><label>turn <input type="range" id="hy-hue" min="0" max="360"></label><label>strength <input type="range" id="hy-sat" min="0" max="200"></label></div>
      <h4>Land</h4><label class="hy-help"><input type="checkbox" id="hy-dark"> Dark land (for all sets)</label>
      ${own ? `<p><button class="linkbtn" data-do="again">Start again from ${esc(PAL[own.from] ? title(own.from) : "the beginning")}</button></p>
      <div class="hy-savebar"><div><button data-do="save" class="main">Save</button><button data-do="saveas">Save as a new one</button><button data-do="undo">Undo</button></div><p id="hy-said" role="status"></p></div>` : ""}`; }
    const put = (id, v) => { const e = $(id); if (e && document.activeElement !== e || e && e.type === "range") e.value = v; }, near = Z.reduce((b, z, i) => Math.abs(z - m.z) < Math.abs(Z[b] - m.z) ? i : b, 0);
    put("hy-z", near); if ($("hy-zt")) $("hy-zt").textContent = nice(m.z); put("hy-lo", m.r[0] * 100); put("hy-hi", m.r[1] * 100); if ($("hy-rt")) $("hy-rt").textContent = `${nice(value(S, m.r[0]))} to ${nice(value(S, m.r[1]))}`; put("hy-hue", m.h); put("hy-sat", m.s); $("hy-dark").checked = darkLand();
    if (own && el.querySelector(".hy-savebar")) { const b = unsaved[own.id], q = n => el.querySelector(`[data-do=${n}]`); q("save").disabled = !b; q("undo").hidden = !b || b === "new"; $("hy-said").textContent = said || (b === "new" ? "Not saved yet." : b ? "Changed, not saved yet. Save as a new one leaves the old one as it was." : "Saved in this browser, on this computer."); }
    el.querySelectorAll("[data-i]").forEach(e => { if (document.activeElement !== e) e.value = m.cols[+e.dataset.i]; }); };
  // in full screen only what is inside the stage is shown, so the box moves in there, and back
  const house = () => { const home = document.fullscreenElement === stage ? stage : root.querySelector(".hy-pair"); if (box2.parentNode !== home) home.append(box2); };
  const box2 = $("hy-set"), open = on => { opened = on; const sets = $("hy-sets"); if (on) box2.insertBefore(sets, $("hy-body")); else document.querySelector(".hy-colours").append(sets); $("hy-open").hidden = on; house(); settings(); if (on && innerWidth <= 960 && !document.fullscreenElement) box2.scrollIntoView({ behavior: "smooth", block: "nearest" }); };
  $("hy-open").onclick = () => open(true); $("hy-paint").onclick = () => opened ? leave(() => open(false)) : open(true);
  // a click next to the box closes it. Dragging the map and its own buttons (play, zoom) don't, so you can look around while you choose; the click on the map that closes the box doesn't also play
  let down = null; addEventListener("pointerdown", e => { down = opened ? { x: e.clientX, y: e.clientY, in: e.composedPath().includes(box2) } : null; }, true);
  addEventListener("click", e => { if (!opened || !down || down.in || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 4) return; const path = e.composedPath(); if (path.includes(box2) || path.some(n => /^(BUTTON|INPUT)$/.test(n.tagName) && stage.contains(n))) return;
    leave(() => open(false)); if (e.target === canvas) e.stopPropagation(); }, true);
  addEventListener("keydown", e => { if (e.key === "Escape" && opened && !document.fullscreenElement) leave(() => open(false)); });
  box2.addEventListener("input", e => { const x = e.target, v = +x.value; held = /^(color|range)$/.test(x.type); if (x.id === "hy-name") { const m = saved(palette(key)); m.name = x.value.trim() || "My colours"; keep(); const b = $("hy-pals").querySelector('[aria-pressed="true"]'); if (b) b.lastChild.textContent = m.name; return; }
    if (x.id === "hy-dark") { look.dark = x.checked; return recolour(); }
    if (x.dataset.i) return change(m => m.cols[+x.dataset.i] = x.value); if (x.id === "hy-z") return change((m, q) => q.z = sizes(key)[v]); if (x.id === "hy-hue") return change(m => m.h = v); if (x.id === "hy-sat") return change(m => m.s = v);
    if (x.id === "hy-lo" || x.id === "hy-hi") { let a = +$("hy-lo").value, b = +$("hy-hi").value; if (b - a < 5) { if (x.id === "hy-lo") a = b - 5; else b = a + 5; } a = Math.max(0, Math.min(95, a)); b = Math.max(a + 5, b); change((m, q) => q.r = [a / 100, b / 100]); } });
  box2.addEventListener("change", () => { held = false; settings(); thumbs(); });
  box2.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; held = false; const d = b.dataset; if (b.id === "hy-shut") return leave(() => open(false));
    if (d.ask) { const { m, next } = asking; if (d.ask === "as" && !saveAs(m)) return; quiet(); if (d.ask === "back") return; if (d.ask === "save") delete unsaved[m.id]; if (d.ask === "no") revert(m.id); next(); recolour(); return thumbs(); }
    if (asking && !b.closest("#hy-sets")) quiet();
    if (b.closest("#hy-sets")) return; if (d.kind) change(m => { if (m.kind !== d.kind) { m.kind = d.kind; if (d.kind === "steps") m.rep = false; } }); else if (d.set) change(m => { m.cols = [...SETS[d.set]]; m.h = 0; m.s = 100; }); else if (d.rep) change(m => m.rep = d.rep === "1");
    else if (d.off) change(m => m.cols.splice(+d.off, 1)); else if (d.z) { const Z = sizes(key), i = Math.max(0, Math.min(Z.length - 1, +$("hy-z").value + +d.z)); change((m, q) => q.z = Z[i]); }
    else if (d.do === "add") change(m => m.cols.push(PAL.steps[1].find(c => !m.cols.includes(c)) || "#888888"));
    else if (d.do === "again") change((m, q) => { const f = spec(key, PAL[m.from] ? m.from : K[key][3][0]); m.kind = f.kind; m.rep = f.rep; m.cols = few(f.cols); m.h = 0; m.s = 100; q.r = [...f.r]; q.z = f.z; });
    else if (d.do === "save") { const m = saved(palette(key)); delete unsaved[m.id]; said = `Saved as ${m.name}.`; recolour(); }
    else if (d.do === "undo") { revert(palette(key)); said = "Back to how it was."; recolour(); }
    else if (d.do === "saveas") { if (saveAs(saved(palette(key)))) recolour(); }
    else if (d.do === "remove") { const m = saved(palette(key)); look.own = look.own.filter(q => q !== m); delete unsaved[m.id]; for (const k in colours) if (colours[k] === m.id) delete colours[k]; recolour(); } else return; thumbs(); });
  $("hy-pals").onclick = e => { const b = e.target.closest("button"); if (!b) return; if (b.dataset.p === palette(key)) return open(true);
    leave(() => { held = false; said = ""; if ("new" in b.dataset) { const from = palette(key), c = copy(); if (c) { unsaved[c.id] = "new"; came[c.id] = from; } recolour(); thumbs(); return open(true); } colours[key] = b.dataset.p; recolour(); thumbs(); }); };      // a click on the set in use opens its settings
  // what visitors saved before the settings box (23 Dec 2026): their sets, and changes to a ready set, become own sets
  const older = () => { if (look.own || !(look.mine || look.hue || look.sat || Object.keys(look.range || {}).length)) return; look.own = []; const add = (id, p, h, s, k, r, z) => { if (PAL[p] && look.own.length < MOST) { look.own.push({ id, name: "My colours " + (look.own.length + 1), from: p, kind: p === "steps" ? "steps" : "smooth", cols: [...PAL[p][1]], rep: p === "steps", h: h || 0, s: s ?? 100, maps: k ? { [k]: { ...(r ? { r } : {}), ...(z ? { z } : {}) } } : {} }); return true; } };
    for (const m of look.mine || []) { const on = Object.keys(colours).filter(k => colours[k] === m.id); add(m.id, m.p, m.h, m.s, on[0], m.r, m.z); const o = look.own[look.own.length - 1]; if (o) on.slice(1).forEach(k => o.maps[k] = { ...(m.r ? { r: m.r } : {}) }); if (o && !on.length && m.r) o.maps.thick = { r: m.r }; }
    for (const k of new Set([...Object.keys(colours), ...Object.keys(look.range || {})])) { if (!K[k] || saved(colours[k])) continue; const p = PAL[colours[k]] ? colours[k] : K[k][3][0], h = (look.hue || {})[p] ?? (look.hue || {})["~" + p], s = (look.sat || {})[p] ?? (look.sat || {})["~" + p], rr = (look.range || {})[k], z = p === "steps" && (look.size || {})[k]; if ((h || (s ?? 100) !== 100 || rr || z) && add("own" + k, p, h, s, k, rr, z)) colours[k] = "own" + k; }
    for (const n of ["mine", "hue", "sat", "range", "size"]) delete look[n]; keep(); };
  delete look.before; older();
  // a ready set that is no longer offered: whoever was using it keeps it, as a set of his own
  for (const k in colours) if (K[k] && PAL[colours[k]] && !ready(k).includes(colours[k])) { const p = colours[k], had = (look.own = look.own || []).find(o => o.from === p && o.kept); if (had) { had.maps[k] = { r: [...standard(k, p)] }; colours[k] = had.id; }
    else if (look.own.length < MOST) { const o = { id: "own" + p + k, kept: 1, name: PAL[p][0], from: p, kind: "smooth", cols: few(PAL[p][1]), rep: false, h: 0, s: 100, maps: { [k]: { r: [...standard(k, p)] } } }; look.own.push(o); colours[k] = o.id; } } colours = {}; keep();      // the page always opens in the standard colours (the Navy's for the thickness); your own sets stay in the box, one click away (Freegrass, 23 Dec 2026)
  $("hy-day").oninput = () => { stop(); fresh = false; day = +$("hy-day").value; show(); };
  const SPEEDS = [1, 2, 4, .5]; let speed = SPEEDS.includes(look.speed) ? look.speed : 1; const tempo = () => { $("hy-speed").textContent = (speed === .5 ? "½" : speed) + "×"; }; tempo();
  $("hy-speed").onclick = () => { speed = look.speed = SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length]; tempo(); try { localStorage.setItem("hycom-look", JSON.stringify(look)); } catch (x) { } };
  // playing, with a stop at the end (none where the forecast begins: the mark on the slider is enough, Freegrass)
  $("hy-play").onclick = () => { if (timer) return stop(); if (fresh) { fresh = false; day = -1; } $("hy-play").textContent = "❚❚";
    const seen = () => { const q = stage.getBoundingClientRect(); return !document.hidden && q.bottom > 0 && q.top < innerHeight; };      // nobody is looking: wait, so an open page costs nothing
    const next = async () => { if (!seen()) { timer = setTimeout(next, 500); return; } const mine = timer; day = (day + 1) % list.length; const t0 = performance.now(); for (let i = 1; i <= (speed > 1 ? 5 : 2); i++) load(list[(day + i) % list.length], key).catch(() => { }); await show(); if (timer !== mine) return;
      timer = setTimeout(next, Math.max(15, (day === list.length - 1 ? 1900 : 450 / speed) - (performance.now() - t0))); };
    timer = setTimeout(next, 0); };
  $("hy-in").onclick = () => go(1.6); $("hy-out").onclick = () => go(1 / 1.6); $("hy-full").onclick = full; $("hy-all").onclick = () => go(0); $("hy-arrows").onclick = () => { arrows = !arrows; tell(); draw(); };
  $("hy-save").onclick = () => { const c = document.createElement("canvas"), h = Math.round(canvas.width * .11); c.width = canvas.width; c.height = canvas.height + h; const x = c.getContext("2d"), u = canvas.width / 1000; x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(canvas, 0, 0); x.fillStyle = "#13293d"; x.font = `700 ${24 * u}px system-ui, sans-serif`; x.fillText(`${D.fields[key].name}, ${long(list[day])}${D.now && list[day] > (D.run || D.now) ? " (forecast)" : ""}`, 16 * u, canvas.height + 32 * u);
    const tone = toner(key), S = K[key][2], bw = 560 * u, by = canvas.height + 48 * u; for (let i = 0; i < bw; i++) { x.fillStyle = `rgb(${tone(i / bw).map(Math.round)})`; x.fillRect(16 * u + i, by, 1.5, 14 * u); } x.fillStyle = "#13293d"; x.font = `600 ${13 * u}px system-ui, sans-serif`; x.textAlign = "center"; S.forEach((v, i) => x.fillText(v, 16 * u + bw * i / (S.length - 1) + (i ? i === S.length - 1 ? -8 * u : 0 : 6 * u), by + 30 * u)); x.textAlign = "left"; x.fillText(D.fields[key].unit, 24 * u + bw, by + 12 * u); x.textAlign = "right"; x.font = `italic ${13 * u}px system-ui, sans-serif`; x.fillText("Model: US Navy ESPC-D V02 (HYCOM + CICE), HYCOM.org", c.width - 16 * u, canvas.height + 28 * u); x.fillText("Map: ASIF Charts", c.width - 16 * u, canvas.height + 46 * u);
    const a = document.createElement("a"); a.download = `HYCOM ${D.fields[key].name} ${list[day]}.png`; a.href = c.toDataURL("image/png"); a.click(); };
  // the value under the pointer, dragging, and the double click: out of the zoom first, then full screen
  let live = false, idle = null; const wake = () => { stage.classList.remove("idle"); clearTimeout(idle); if (document.fullscreenElement === stage) idle = setTimeout(() => opened || stage.classList.add("idle"), 2600); };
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
  addEventListener("resize", () => D && size()); document.addEventListener("fullscreenchange", () => { house(); wake(); if (D) setTimeout(size, 60); });
  addEventListener("keydown", e => { if (!D || front && !live || /input|textarea/i.test(e.target.tagName) && e.target.id !== "hy-day") return; if (e.key === "ArrowLeft" && day > 0 && e.target.id !== "hy-day") { stop(); fresh = false; day--; show(); } if (e.key === "ArrowRight" && day < list.length - 1 && e.target.id !== "hy-day") { stop(); fresh = false; day++; show(); } });
  const begin = () => fetch(home + "hycom.json", { cache: "no-store" }).then(r => r.ok ? r.json() : Promise.reject()).then(start).catch(() => { $("hy-note").textContent = "The maps could not be loaded. Try again in a few minutes."; });
  if (front && "IntersectionObserver" in window) new IntersectionObserver((e, o) => { if (e.some(x => x.isIntersecting)) { o.disconnect(); begin(); } }, { rootMargin: "500px" }).observe(root); else begin();
})();
