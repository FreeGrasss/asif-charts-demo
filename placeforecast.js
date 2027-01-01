// The temperature of the next ten days at a place, from the European (red) and the American model (blue): used on weather.html and stations.html.
// The numbers come from forecast.py in the asif-gifs repository (forecast/places.json). normal: optional, day of the year (1-365) -> [mean, low, high].
window.placeForecast = (() => {
  const FILE = "https://freegrasss.github.io/asif-gifs/forecast/places.json", H = 36e5, NAVY = "#0e2233", MODELS = { ECMWF: ["European model", "#f0502d"], GFS: ["American model", "#1d4f91"] };
  let data = null;
  const load = () => data = data || fetch(FILE, { cache: "no-store" }).then(r => { if (!r.ok) throw new Error("no forecast"); return r.json(); }).then(d => {
    if (!Object.values(d.runs).some(r => Date.now() - Date.parse(r) < 48 * H)) throw new Error("the forecast is old"); return d; });
  const t = v => (v <= -.05 ? "−" : "") + Math.abs(v).toFixed(1), say = (x, o) => new Date(x).toLocaleDateString("en-GB", Object.assign({ day: "numeric", month: "short", timeZone: "UTC" }, o));
  const doy = x => { const d = new Date(x), m = d.getUTCMonth(), n = d.getUTCDate(); return m === 1 && n === 29 ? 59 : Math.round((Date.UTC(2001, m, n) - Date.UTC(2001, 0, 1)) / 864e5) + 1; };
  const draw = (box, d, id, normal) => {
    const lines = Object.entries(MODELS).filter(([m]) => d.places[id][m]).map(([m, [name, colour]]) => ({ name, colour, run: d.runs[m], pts: d.places[id][m].hours.map((h, i) => [Date.parse(d.runs[m]) + h * H, asifUnits.T(d.places[id][m].temps[i])]) }));
    const W = box.clientWidth > 640 ? 900 : 440, h = 230, L = 36, R = W - 10, T = 10, B = h - 22, all = lines.flatMap(l => l.pts), x0 = Math.min(...all.map(p => p[0])), x1 = Math.max(...all.map(p => p[0]));
    const usual = []; if (normal && normal[1]) for (let x = x0; x <= x1; x += 24 * H) usual.push([x, ...normal[doy(x)].map(asifUnits.T)]);
    let lo = Math.min(...all.map(p => p[1]), ...usual.map(p => p[2])), hi = Math.max(...all.map(p => p[1]), ...usual.map(p => p[3])); const pad = Math.max(1, (hi - lo) * .06); lo -= pad; hi += pad;
    const step = [1, 2, 5, 10, 20].find(q => (hi - lo) / q <= 7) || 25, X = x => (L + (x - x0) / (x1 - x0) * (R - L)).toFixed(1), Y = v => (B - (v - lo) / (hi - lo) * (B - T)).toFixed(1);
    let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#f7fafc"/>`;
    if (usual.length) g += `<polygon fill="#dbe7f0" points="${usual.map(p => X(p[0]) + "," + Y(p[3])).concat(usual.slice().reverse().map(p => X(p[0]) + "," + Y(p[2]))).join(" ")}"/>`;
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) g += `<line x1="${L}" x2="${R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v === 0 ? "#7a5bd0" : "#b8c7d2"}" stroke-width=".8" stroke-dasharray="3 3"/><text x="${L - 5}" y="${+Y(v) + 4}" text-anchor="end">${(v < 0 ? "−" : "") + Math.abs(v)}</text>`;
    for (let x = Math.ceil(x0 / (24 * H)) * 24 * H, i = 0; x <= x1; x += 24 * H, i++) g += `<line x1="${X(x)}" x2="${X(x)}" y1="${T}" y2="${B}" stroke="#b8c7d2" stroke-width=".7" stroke-dasharray="3 3"/>` + (W < 600 && i % 2 || +X(x) > R - 14 ? "" : `<text x="${X(x)}" y="${h - 6}" text-anchor="middle">${say(x)}</text>`);
    if (usual.length) g += `<polyline fill="none" stroke="${NAVY}" stroke-width="1.1" stroke-dasharray="5 3" points="${usual.map(p => X(p[0]) + "," + Y(p[1])).join(" ")}"/>`;
    lines.slice().reverse().forEach(l => { g += `<polyline fill="none" stroke="${l.colour}" stroke-width="2" stroke-linejoin="round" points="${l.pts.map(p => X(p[0]) + "," + Y(p[1])).join(" ")}"/>`; });
    box.innerHTML = `<svg viewBox="0 0 ${W} ${h}" role="img" aria-label="Temperature forecast">${g}<line class="tc-line" y1="${T}" y2="${B}" stroke="${NAVY}" stroke-width=".8" visibility="hidden"/></svg><p class="tc-read tc-values"></p>
      <p class="tc-note">${usual.length ? '<i style="background:#5d7389"></i>normal 1991-2020<i class="band" style="background:#dbe7f0"></i>four days in five<br>' : ""}${asifUnits.t} at 2 m, model values for the nearest point, not measurements. Where the lines part, the forecast is less sure. ${lines.map(l => `${l.name}: run of ${say(l.run)}, ${l.run.slice(11, 13)} UTC`).join(". ")}. Data: ECMWF open data (CC BY 4.0), NOAA GFS.</p>`;
    const svg = box.querySelector("svg"), mark = box.querySelector(".tc-line"), out = box.querySelector(".tc-values");
    const rest = () => { out.innerHTML = lines.map(l => { const v = l.pts.map(p => p[1]); return `<span style="color:${l.colour}"><b>${l.name}</b> ${t(Math.min(...v))} to ${t(Math.max(...v))}</span>`; }).join(" "); };
    const at = e => { const q = svg.getBoundingClientRect(), x = Math.max(x0, Math.min(x1, x0 + ((e.clientX - q.left) / q.width * W - L) / (R - L) * (x1 - x0))), near = l => l.pts.reduce((a, b) => Math.abs(b[0] - x) < Math.abs(a[0] - x) ? b : a), p = near(lines[0]);
      mark.setAttribute("visibility", "visible"); mark.setAttribute("x1", X(p[0])); mark.setAttribute("x2", X(p[0]));
      out.innerHTML = `<b>${say(p[0], { weekday: "short" })}, ${String(new Date(p[0]).getUTCHours()).padStart(2, "0")} UTC</b> ` + lines.map(l => { const o = near(l); return Math.abs(o[0] - p[0]) > 4 * H ? "" : `<span style="color:${l.colour}"><b>${l.name}</b> ${t(o[1])}</span>`; }).join(" ") + (usual.length ? ` <span>normal ${t(asifUnits.T(normal[doy(p[0])][0]))}</span>` : ""); };
    svg.addEventListener("pointermove", at); svg.addEventListener("pointerdown", at); svg.addEventListener("pointerleave", () => { mark.setAttribute("visibility", "hidden"); rest(); }); rest();
  };
  return { load, has: id => load().then(d => !!d.places[id], () => false), draw: (box, id, normal) => load().then(d => { if (!d.places[id]) throw new Error("not in the forecast"); draw(box, d, id, normal); }) };
})();
