// data.html: click a row to look inside the file: a chart of any column, the newest lines and what the columns mean.
window.filePreview = (() => {
  const D = 864e5, esc = t => String(t == null ? "" : t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const KM = "km²", MKM = "million km²";
  // column -> [name, unit, what it means]; "file|column" goes first where one word means different things
  const MEANS = {
    date: ["Date", "", "Year-month-day. For monthly values the middle of the month, for weekly values one day of that week."],
    jaxa_extent_km2: ["JAXA extent", KM, "Extent measured by JAXA."], nsidc_extent_km2: ["NSIDC extent", KM, "Extent from NSIDC, a value per single day."], osisaf_extent_km2: ["OSI SAF extent", KM, "Extent from EUMETSAT OSI SAF."],
    nsidc_area_5day_average_km2: ["NSIDC area", KM, "Area from NSIDC, the average of the last five days."], osisaf_area_km2: ["OSI SAF area", KM, "Area from EUMETSAT OSI SAF."],
    "more/bremen_extent.csv|km2": ["Extent", KM, "Sea ice extent."], "more/bremen_area.csv|km2": ["Area", KM, "Sea ice area."], "more/masie.csv|km2": ["Extent", KM, "Sea ice extent."],
    "history/sea_ice_since_1850.csv|extent": ["Extent", MKM, "Mean extent of the month."], year: ["Year", "", "The year."], month: ["Month", "", "The month."], day: ["Day", "", "Day of the year, 1 to 366."],
    volume: ["Volume", "thousand km³", "Ice volume."], extent: ["Extent", MKM, "Ice extent in the model."], area: ["Area", MKM, "Ice area in the model."],
    thickness: ["Mean thickness", "m", "Average thickness of all the ice."], "thickness/volume.csv|area": ["Area", MKM, "Ice area: the open water between the floes does not count."],
    mean_thickness_m: ["Mean thickness", "m", "Average thickness of the measured ice."], ice_cells: ["Measured cells", "", "How many squares of the map were measured that month."],
    "1": ["First-year ice", MKM, "Ice in its first year."], "2": ["Second-year ice", MKM, "Ice in its second year."], "3": ["Third-year ice", MKM, "Ice in its third year."], "4": ["Fourth-year ice", MKM, "Ice in its fourth year."], "5+": ["Older ice", MKM, "Ice in its fifth year or older."],
    co2: ["Carbon dioxide", "ppm", "Parts per million."], "climate/co2_monthly.csv|average": ["Carbon dioxide", "ppm", "Mean of the month, parts per million."], "climate/ch4_monthly.csv|average": ["Methane", "ppb", "Mean of the month, parts per billion."],
    "climate/n2o_monthly.csv|average": ["Nitrous oxide", "ppb", "Mean of the month, parts per billion."], "climate/sf6_monthly.csv|average": ["Sulphur hexafluoride", "ppt", "Mean of the month, parts per trillion."],
    mkm2: ["Snow cover", MKM, "Land under snow in the Northern Hemisphere."], ao: ["Arctic Oscillation", "", "The index. Above zero: strong westerly winds keep the cold in the Arctic. Below zero: the cold escapes south more easily."],
    oni: ["Oceanic Niño Index", "°C", "Difference from normal. From +0.5: El Niño. From −0.5: La Niña."], nino34: ["Niño 3.4", "°C", "Difference from normal of the sea surface in the middle of the Pacific."],
    min_C: ["Lowest", "°C", "Lowest temperature of the day."], max_C: ["Highest", "°C", "Highest temperature of the day."], mean_C: ["Mean", "°C", "Mean temperature of the day."],
    precipitation_mm: ["Precipitation", "mm", "Rain and melted snow of the day."], snow_depth_cm: ["Snow depth", "cm", "Snow on the ground."], source: ["Source", "", "Where the line comes from."] };
  const about = (file, c) => { const m = MEANS[file + "|" + c] || MEANS[c]; if (m) return m;
    const s = c.match(/^(.+)_(extent|area)_km2$/); if (s) return [s[1].split("_").map(w => w === "of" ? w : w[0].toUpperCase() + w.slice(1)).join(" ") + ", " + s[2], KM, ""]; return [c, "", ""]; };
  const PAGE = [[/^records\/arctic/, "charts.html", "Daily extent and area"], [/^records\/ant/, "antarctica.html", "Antarctica"], [/^records\/glo/, "antarctica.html#global", "Global sea ice"], [/^more\//, "charts.html", "Daily extent and area"], [/^history\//, "history.html", "Climate history"],
    [/^regional\//, "regional.html", "Regional seas"], [/^(volume\/|thickness\/|PIOMAS)/, "volume.html", "Volume and thickness"], [/^iceage\//, "maps.html", "Ice maps"], [/^ERA5/, "temperature.html", "Arctic temperature"], [/^other\/(snow)/, "temperature.html#snow", "Arctic temperature and snow"], [/^other\/ao/, "weather.html#ao", "Weather"],
    [/^climate\/(oni|nino)/, "enso.html", "El Niño and La Niña"], [/^(climate\/(ERA5|north)|other\/sst)/, "world.html", "World temperature"], [/^climate\//, "climate.html", "Greenhouse gases"], [/^stations\//, "weather.html#stations", "Station temperatures"]];
  const show = v => { if (v === "" || v == null) return "–"; if (!isFinite(+v)) return esc(v); const a = Math.abs(+v); return (+v).toLocaleString("en-GB", { maximumFractionDigits: a >= 1000 ? 0 : a >= 100 ? 1 : 2 }).replace("-", "−"); };
  const day = (t, o) => new Date(t).toLocaleDateString("en-GB", Object.assign({ day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }, o));

  const read = (file, text) => {
    const rows = text.trim().split("\n").map(l => l.trim().split(",")), head = rows.shift(), years = head.filter(h => /^\d{4}$/.test(h)), cols = [];
    if (years.length > 5) {                                  // a line per day of the year, a column per year: put the years one after the other
      const pts = [];
      head.forEach((y, c) => { if (/^\d{4}$/.test(y)) rows.forEach(r => { const t = Date.UTC(+y, 0, +r[0]); if (r[c] !== "" && r[c] != null && new Date(t).getUTCFullYear() === +y) pts.push([t, +r[c]]); }); });
      const y = years.slice(-4), at = y.map(q => head.indexOf(q)), last = rows.map((r, i) => r[at[at.length - 1]] !== "" ? i : -1).reduce((a, b) => Math.max(a, b), 0);
      return { cols: [{ name: "Temperature", unit: "°C", pts }], lines: [["day", ...y], ...rows.slice(Math.max(0, last - 4), last + 1).reverse().map(r => [r[0], ...at.map(k => r[k])])], cut: years.length - 4,
        words: [["day", "Day of the year, 1 to 366 (day 60 is 29 February in a leap year and 1 March in other years)."], [`${years[0]} to ${years[years.length - 1]}`, "One column per year, in °C."]] };
    }
    const dc = head.indexOf("date"), ym = head[0] === "year" && head[1] === "month", mo = head[0] === "month";
    const time = r => dc >= 0 ? Date.parse(r[dc].slice(0, 10) + "T00:00:00Z") : ym ? Date.UTC(+r[0], +r[1] - 1, 15) : mo ? Date.parse(r[0] + "-15T00:00:00Z") : NaN, ts = rows.map(time);
    head.forEach((h, c) => { if (["date", "year", "month", "day", "source"].includes(h)) return; const m = about(file, h), pts = []; rows.forEach((r, i) => { if (r[c] !== "" && r[c] != null && isFinite(+r[c]) && isFinite(ts[i])) pts.push([ts[i], +r[c]]); }); if (pts.length > 1) cols.push({ name: m[0], unit: m[1], pts }); });
    const many = head.length > 10, use = many ? head.slice(0, 5) : head;
    return { cols, lines: [use, ...rows.slice(-5).reverse().map(r => use.map((_, i) => r[i]))], cut: many ? head.length - 5 : 0,
      words: many ? [["date", MEANS.date[2]], ["..._extent_km2", "Extent of that sea in km²."], ["..._area_km2", "Area of that sea in km²."]] : head.map(h => [h, about(file, h)[2] + (about(file, h)[1] && h !== "date" ? ` In ${about(file, h)[1]}.` : "")]) };
  };

  const chart = (col, whole) => {
    const phone = window.innerWidth < 700, W = phone ? 420 : 900, H = phone ? 210 : 250, L = 52, R = W - 8, T = 10, B = H - 22, all = col.pts, end = all[all.length - 1][0];
    let p = whole ? all : all.filter(q => q[0] > end - 366 * D); if (p.length < 2) p = all;
    const x0 = p[0][0], x1 = p[p.length - 1][0]; let lo = Infinity, hi = -Infinity; p.forEach(q => { if (q[1] < lo) lo = q[1]; if (q[1] > hi) hi = q[1]; });
    const pad = (hi - lo) * .05 || 1; lo -= pad; hi += pad;
    const div = Math.max(Math.abs(lo), Math.abs(hi)) >= 1e6 ? 1e6 : 1, raw = (hi - lo) / div / 5, e = Math.pow(10, Math.floor(Math.log10(raw))), step = [1, 2, 5, 10].map(k => k * e).find(k => k >= raw * .8), n = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
    const X = t => L + (t - x0) / (x1 - x0) * (R - L), Y = v => B - (v - lo) / (hi - lo) * (B - T);
    let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#f7fafc"/>`;
    for (let v = Math.ceil(lo / div / step) * step; v <= hi / div; v += step) { if (Math.abs(v) < step / 1e3) v = 0; g += `<line x1="${L}" x2="${R}" y1="${Y(v * div)}" y2="${Y(v * div)}" stroke="#c0d2df" stroke-dasharray="3 3" stroke-width=".7"/><text x="${L - 6}" y="${Y(v * div) + 4}" text-anchor="end">${v.toLocaleString("en-GB", { minimumFractionDigits: n, maximumFractionDigits: n }).replace("-", "−")}</text>`; }
    const span = (x1 - x0) / D / 365.25, marks = [];
    if (span < 2) for (let d = new Date(x0), m = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1)); +m <= x1; m = new Date(Date.UTC(m.getUTCFullYear(), m.getUTCMonth() + (phone ? 2 : 1), 1))) marks.push([+m, day(m, { day: undefined, year: undefined })]);
    else { const s = [1, 2, 5, 10, 20, 50].find(k => span / k <= (phone ? 6 : 12)); for (let y = Math.ceil(new Date(x0).getUTCFullYear() / s) * s; Date.UTC(y, 0, 1) <= x1; y += s) if (Date.UTC(y, 0, 1) >= x0) marks.push([Date.UTC(y, 0, 1), y]); }
    marks.forEach(([t, l]) => { g += `<line x1="${X(t)}" x2="${X(t)}" y1="${T}" y2="${B}" stroke="#c0d2df" stroke-dasharray="3 3" stroke-width=".7"/><text x="${Math.max(L + 10, Math.min(R - 12, X(t)))}" y="${H - 6}" text-anchor="middle">${l}</text>`; });
    // long series: the lowest and the highest value in every bit of the width, so no peak is lost
    let q = p; if (p.length > 2400) { const k = Math.ceil(p.length / 1000); q = []; for (let i = 0; i < p.length; i += k) { const b = p.slice(i, i + k); let a = b[0], z = b[0]; b.forEach(o => { if (o[1] < a[1]) a = o; if (o[1] > z[1]) z = o; }); q.push(...(a[0] < z[0] ? [a, z] : [z, a])); } }
    const gaps = []; for (let i = 1; i < Math.min(p.length, 400); i++) gaps.push(p[i][0] - p[i - 1][0]); gaps.sort((a, b) => a - b);
    const hole = Math.max(gaps[gaps.length >> 1] * 4, (x1 - x0) / 150), parts = [[]]; q.forEach((o, i) => { if (i && o[0] - q[i - 1][0] > hole) parts.push([]); parts[parts.length - 1].push(o); });
    parts.forEach(s => { g += `<polyline fill="none" stroke="#f0502d" stroke-width="${q.length > 900 ? .8 : 1.7}" stroke-linejoin="round" points="${s.map(o => X(o[0]).toFixed(1) + "," + Y(o[1]).toFixed(1)).join(" ")}"/>`; });
    let a = p[0], z = p[0]; p.forEach(o => { if (o[1] < a[1]) a = o; if (o[1] > z[1]) z = o; });
    const l = all[all.length - 1], u = col.unit ? " " + col.unit : "";
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(col.name)}">${g}</svg><p class="note"><b>${esc(col.name)}</b>${div > 1 ? ", million" + u : u ? "," + u : ""}. Newest: ${show(l[1])}${u} (${day(l[0])}). ${whole ? "In the whole file" : "In this period"}: lowest ${show(a[1])}${u} (${day(a[0])}), highest ${show(z[1])}${u} (${day(z[0])}).</p>`;
  };

  // cell: where to draw · file: its name, for the meaning of the columns · get: gives the text · download: html of the link
  return (cell, file, get, download) => {
    cell.innerHTML = '<p class="note">Loading the file…</p>';
    return get().then(text => {
      if (!cell.isConnected) return;
      const d = read(file, text), first = Math.max(0, d.cols.findIndex(c => c.name === "Mean")), page = PAGE.find(p => p[0].test(file)); let now = first, whole = d.cols[first].pts.filter(p => p[0] > d.cols[first].pts[d.cols[first].pts.length - 1][0] - 366 * D).length < 40;
      const pick = d.cols.length > 8 ? `<label>Show <select class="pv-col">${d.cols.map((c, i) => `<option value="${i}">${esc(c.name)}</option>`).join("")}</select></label>` : d.cols.length > 1 ? d.cols.map((c, i) => `<button class="linkbtn" data-c="${i}">${esc(c.name)}</button>`).join(" ") : "";
      cell.innerHTML = `<div class="pv"><div class="pv-pick">${pick}</div><div class="pv-pick"><button class="linkbtn" data-w="0">The last year</button> <button class="linkbtn" data-w="1">The whole file</button></div><div class="pv-chart"></div>
        <h3>The newest lines</h3><div class="pv-scroll"><table class="pv-lines"><thead><tr>${d.lines[0].map(h => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${d.lines.slice(1).map(r => `<tr>${r.map((v, i) => `<td>${/^(date|month|year|day|source)$/.test(d.lines[0][i]) ? esc(v) : show(v)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>${d.cut ? `<p class="note">And ${d.cut} more columns.</p>` : ""}
        <h3>What the columns mean</h3><dl class="pv-words">${d.words.map(w => `<dt>${esc(w[0])}</dt><dd>${esc(w[1])}</dd>`).join("")}</dl><p class="ck-links">${download}${page ? `<a href="${page[1]}">See the charts: ${page[2]} →</a>` : ""}</p></div>`;
      const draw = () => { cell.querySelector(".pv-chart").innerHTML = chart(d.cols[now], whole);
        cell.querySelectorAll("[data-c]").forEach(b => b.disabled = +b.dataset.c === now); cell.querySelectorAll("[data-w]").forEach(b => b.disabled = (b.dataset.w === "1") === whole); };
      cell.querySelector(".pv").addEventListener("click", e => { const b = e.target.closest("[data-c],[data-w]"); if (!b) return; if (b.dataset.c) now = +b.dataset.c; else whole = b.dataset.w === "1"; draw(); });
      const s = cell.querySelector("select"); if (s) s.addEventListener("change", () => { now = +s.value; draw(); });
      draw();
    }).catch(e => { console.error(e); cell.innerHTML = '<p class="note">The file could not be loaded.</p>'; });
  };
})();
