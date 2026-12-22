// The weather stations on weather.html: tables, the details that open with a click, and "is this the warmest year". Reads charts/stations/ (scripts/stations.py).
(() => {
  // where a station is: a small map of the Arctic or Antarctica with a red dot (data/polar-land.json, Natural Earth)
  let land = null;
  const landed = fetch("data/polar-land.json").then(r => r.json()).then(l => land = l).catch(() => {});
  const LABELS = { Arctic: [["Greenland", 74, -41], ["Canada", 62, -108], ["Alaska", 65.5, -152], ["Siberia", 65, 105], ["Svalbard", 81.3, 22], ["Norway", 60, 9], ["Pole", 90, 0]], Antarctic: [["East Antarctica", -78, 75], ["Weddell Sea", -71, -42], ["Ross Sea", -74.5, -172], ["Pole", -90, 0]] };
  const whereMap = (s, all) => { if (!land || !land[s.region]) return "";
    const L = land[s.region], north = s.region === "Arctic", rad = Math.PI / 180, k = 100 / Math.tan((90 - L.edge) / 2 * rad);
    const at = (lat, lon) => { const q = k * Math.tan((90 - Math.abs(lat)) / 2 * rad), a = (north ? lon + 45 : lon) * rad; return [q * Math.sin(a), (north ? 1 : -1) * q * Math.cos(a)]; };
    const xy = (lat, lon) => at(lat, lon).map(v => v.toFixed(1)), circle = k * Math.tan((90 - 66.56) / 2 * rad), [x, y] = xy(s.lat, s.lon), clip = "stc" + Math.random().toString(36).slice(2, 8);
    return `<svg class="st-where" viewBox="-101 -101 202 202" role="img" aria-label="Map: ${s.name}, ${s.place}"><clipPath id="${clip}"><circle r="100"/></clipPath><g clip-path="url(#${clip})"><circle r="100" fill="#d3e6f2"/><path d="${L.path}" fill="#fff" stroke="#9fb7c6" stroke-width=".5"/><circle r="${circle.toFixed(1)}" fill="none" stroke="#7fa3ba" stroke-width=".6" stroke-dasharray="3 2.5"/>
      ${all.filter(q => q.region === s.region && q !== s).map(q => { const [a, b] = xy(q.lat, q.lon); return `<circle cx="${a}" cy="${b}" r="1.5" fill="#8fb4cb"/>`; }).join("")}${LABELS[s.region].map(([n, la, lo]) => { const [a, b] = xy(la, lo); return n === "Pole" ? `<path d="M-2.5 0H2.5M0 -2.5V2.5" stroke="#4a6075" stroke-width=".8"/><text x="4" y="2.2">Pole</text>` : `<text x="${a}" y="${b}" text-anchor="middle">${n}</text>`; }).join("")}</g><circle r="100" fill="none" stroke="#9fb7c6"/><circle cx="${x}" cy="${y}" r="8" fill="#e10600" opacity=".22"/><circle cx="${x}" cy="${y}" r="3.6" fill="#e10600" stroke="#fff" stroke-width="1"/></svg>`; };
  // the big maps: the temperature at every station, the colour is the difference from normal
  const BANDS = [[-10, "#08519c", "#fff"], [-5, "#3182bd", "#fff"], [-2, "#9ecae1", "#13293d"], [2, "#ffffff", "#13293d"], [5, "#fcae91", "#13293d"], [10, "#e34a33", "#fff"], [99, "#a50f15", "#fff"]];
  const band = v => BANDS.find(b => v < b[0]) || BANDS[6];
  const newest = (s, today) => s.now != null ? { v: s.now, diff: s.anomaly24, says: "now" } : s.late && s.last_day && today - Date.parse(s.last_day) < 21 * 864e5 ? { v: s.last_mean, diff: s.normal == null ? null : s.last_mean - (s.last_normal != null ? s.last_normal : s.normal), says: "mean of " + new Date(s.last_day).toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" }) } : null;
  const bigMap = (region, all, today) => { if (!land || !land[region]) return "";
    const L = land[region], north = region === "Arctic", rad = Math.PI / 180, k = 100 / Math.tan((90 - L.edge) / 2 * rad), E = 85, clip = "stb" + region;
    const at = (lat, lon) => { const q = k * Math.tan((90 - Math.abs(lat)) / 2 * rad), a = (north ? lon + 45 : lon) * rad; return [q * Math.sin(a), (north ? 1 : -1) * q * Math.cos(a)]; };
    const list = all.filter(s => s.region === region).map(s => ({ s, n: newest(s, today), p: at(s.lat, s.lon) })).sort((a, b) => (b.n ? 1 : 0) - (a.n ? 1 : 0) || (b.s.now != null) - (a.s.now != null) || (b.s.record_years || 0) - (a.s.record_years || 0));
    const big = []; list.forEach(o => { o.big = !!o.n && big.every(q => Math.hypot(q.p[0] - o.p[0], q.p[1] - o.p[1]) > 12.4); if (o.big) big.push(o); });
    const dot = o => { const [x, y] = o.p.map(v => v.toFixed(1)), c = !o.n ? ["", "#c3ced6", "#fff"] : o.n.diff == null ? ["", "#e4eaee", "#13293d"] : band(o.n.diff), v = o.n && Math.round(o.n.v);
      return `<a class="st-go" href="#${o.s.icao}" data-s="${o.s.icao}" aria-label="${o.s.name}${o.n ? `, ${o.n.v} degrees` : ""}">${o.big ? `<circle cx="${x}" cy="${y}" r="6" fill="${c[1]}" stroke="#13293d" stroke-width=".35"/><text x="${x}" y="${(+y + 1.75).toFixed(1)}" text-anchor="middle" style="fill:${c[2]}">${v < 0 ? "−" + -v : v === 0 ? 0 : v}</text>` : `<circle cx="${x}" cy="${y}" r="4.5" fill="transparent"/><circle cx="${x}" cy="${y}" r="${o.n ? 2.6 : 1.8}" fill="${c[1]}" stroke="${o.n ? "#13293d" : "#7d8f9b"}" stroke-width=".35"/>`}</a>`; };
    return `<svg viewBox="${-E} ${-E} ${2 * E} ${2 * E}" role="group" aria-label="Map of the stations, ${north ? "Arctic" : "Antarctica"}"><clipPath id="${clip}"><circle r="${E - .5}"/></clipPath><g clip-path="url(#${clip})"><circle r="${E}" fill="#d3e6f2"/><path d="${L.path}" fill="#fbfdfe" stroke="#9fb7c6" stroke-width=".4"/><circle r="${(k * Math.tan((90 - 66.56) / 2 * rad)).toFixed(1)}" fill="none" stroke="#7fa3ba" stroke-width=".4" stroke-dasharray="2.5 2"/></g><circle r="${E - .5}" fill="none" stroke="#9fb7c6" stroke-width=".6"/>${list.slice().sort((a, b) => a.big - b.big || !!a.n - !!b.n).map(dot).join("")}</svg>`; };
  fetch("charts/stations/stations.json", { cache: "no-store" }).then(r => r.json()).then(async d => {
    await Promise.race([landed, new Promise(ok => setTimeout(ok, 2500))]);
    const all = d.stations, live = all.filter(s => s.now != null);
    const sign = v => v == null ? "…" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1);
    const t = v => v == null ? "…" : (v <= -0.05 ? "−" : "") + Math.abs(v).toFixed(1);
    const withAn = live.filter(s => s.anomaly24 != null);
    const cold = live.slice().sort((a, b) => a.now - b.now)[0];
    const warm = withAn.slice().sort((a, b) => b.anomaly24 - a.anomaly24)[0], below = withAn.slice().sort((a, b) => a.anomaly24 - b.anomaly24)[0];
    const arctic = withAn.filter(s => s.region === "Arctic");
    const up = arctic.filter(s => s.anomaly24 > 0).length;
    document.getElementById("st-phase").textContent = arctic.length ? `${up} of ${arctic.length} Arctic stations warmer than normal` : "The stations are reporting";
    document.getElementById("st-status").className = "card enso-status " + (arctic.length && up * 2 >= arctic.length ? "warm" : "cold");
    document.getElementById("st-count").textContent = live.length;
    const nameOf = (what, s) => `${what}<br><a class="st-go" href="#${s.icao}" data-s="${s.icao}">${s.name}</a><br>${s.place.split(":")[0]}`;
    if (cold) { document.getElementById("st-cold").textContent = t(cold.now) + " °C"; document.getElementById("st-cold-name").innerHTML = nameOf("coldest", cold); }
    if (warm) { document.getElementById("st-warm").textContent = sign(warm.anomaly24) + " °C"; document.getElementById("st-warm-name").innerHTML = nameOf("furthest above normal", warm); }
    if (below) { document.getElementById("st-below").textContent = sign(below.anomaly24) + " °C"; document.getElementById("st-below-name").innerHTML = nameOf("furthest below normal", below); }
    document.querySelectorAll(".st-updated").forEach(x => x.textContent = "Latest report " + d.newest_report + " UTC · NOAA");
    document.querySelectorAll(".st-month").forEach(x => x.innerHTML = `${d.month} so far<span class="sub">against normal</span>`);
    document.getElementById("st-many").textContent = all.length;
    let key = "lat", dir = -1, lateKey = "last_day", lateDir = -1, open = null;      // the late stations have an order of their own: newest day first
    const body = document.getElementById("st-lists");
    const colour = v => v == null ? "" : v >= 5 ? ' style="color:#b3261e;font-weight:700"' : v > 0 ? ' style="color:#b3261e"' : v <= -5 ? ' style="color:#1d4f91;font-weight:700"' : v < 0 ? ' style="color:#1d4f91"' : "";
    const show = () => {
      const order = (k, way) => all.slice().sort((a, b) => {
        const x = a[k], y = b[k];
        if (x == null || y == null) return (x == null) - (y == null) || b.lat - a.lat;
        return (typeof x === "string" ? x.localeCompare(y) : x - y) * way || b.lat - a.lat; });
      const rows = order(key, dir), lateRows = order(lateKey, lateDir);
      body.querySelectorAll("table[data-region]").forEach(tb => tb.tBodies[0].innerHTML = rows.filter(s => !s.late && s.region === tb.dataset.region).map(s => `<tr class="pick" data-id="${s.icao}" tabindex="0" title="Click for the measurements of this station"><td>${silent(s) ? '<span class="dot off" title="Silent"></span>' : ""}<b>${s.name}</b><span class="sub">${s.place}${silent(s) ? " · " + since(s) : ""}</span></td>
        <td class="num">${Math.abs(s.lat).toFixed(1)}° ${s.lat >= 0 ? "N" : "S"}</td>
        <td class="num"><b>${t(s.now)}</b>${s.now_time ? `<span class="sub">${s.now_time.slice(11)} UTC</span>` : '<span class="sub">no report</span>'}</td>
        <td class="num">${s.low24 == null ? "…" : t(s.low24) + " to " + t(s.high24)}</td>
        <td class="num">${t(s.normal)}${s.normal != null && s.record_years && s.record_years < 25 ? `<span class="sub">from ${s.record_years} years</span>` : ""}</td>
        <td class="num"${colour(s.anomaly24)}>${sign(s.anomaly24)}</td>
        <td class="num"${colour(s.month_anomaly)}>${sign(s.month_anomaly)}${s.month_days ? `<span class="sub">${t(s.month_mean)} °C over ${s.month_days} days</span>` : ""}</td></tr>`).join(""));
      const late = lateRows.filter(s => s.late && s.last_day), old = s => utc(d.newest_report) - Date.parse(s.last_day) > 60 * 864e5, long_ = x => new Date(x).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
            body.querySelectorAll("table[data-late]").forEach(tb => tb.tBodies[0].innerHTML = late.filter(s => s.region === tb.dataset.late).map(s => `<tr class="pick" data-id="${s.icao}" tabindex="0" title="Click for the record of this station"><td>${old(s) ? '<span class="dot off" title="Nothing new for more than two months"></span>' : ""}<b>${s.name}</b><span class="sub">${s.place}</span></td>
        <td class="num">${Math.abs(s.lat).toFixed(1)}° ${s.lat >= 0 ? "N" : "S"}</td><td class="num">${long_(s.last_day)}</td><td class="num"><b>${t(s.last_mean)}</b></td><td class="num">${t(s.last30)}</td><td class="num"${colour(s.last30_anomaly)}>${sign(s.last30_anomaly)}</td></tr>`).join(""));
      if (open) { const row = body.querySelector(`tr.pick[data-id="${open}"]`); open = null; if (row) toggle(row); }
    };
    // this year among all years
    const placed = all.filter(s => s.year).sort((a, b) => (a.year.missing > 8) - (b.year.missing > 8) || a.year.place - b.year.place || b.year.anomaly - a.year.anomaly);
    if (placed.length) {
      const y = placed[0].year, th = n => n + (n % 10 === 1 && n % 100 !== 11 ? "st" : n % 10 === 2 && n % 100 !== 12 ? "nd" : n % 10 === 3 && n % 100 !== 13 ? "rd" : "th"), gap = s => s.year.anomaly - s.year.warmest_anomaly;
      const holes = s => s.year.missing > 8, sure = placed.filter(s => s.year.place === 1 && gap(s) >= .3 && !holes(s)), close = placed.filter(s => Math.abs(gap(s)) < .3 && !holes(s)), lead = close.filter(s => s.year.place === 1), chase = close.filter(s => s.year.place > 1), names = l => l.map(s => "<b>" + s.name + "</b>").join(", ").replace(/, ([^,]*)$/, " and $1");
      const whole = y.to > 364, till = new Date(Date.UTC(2001, 0, y.to)).toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" });
      document.getElementById("st-yearhead").textContent = whole ? `Was ${y.year} the warmest year?` : `Is ${y.year} the warmest year?`;
      document.getElementById("st-yearline").innerHTML = `${whole ? "The whole of" : "Up to " + till + ","} ${y.year} ${sure.length ? `is the warmest of all measured years at ${names(sure)}` : "is not clearly the warmest at any station"}. ${lead.length ? `At ${names(lead)} it is in front, but too close to call. ` : ""}${chase.length ? `At ${names(chase)} it is within 0.3 degrees of the warmest. ` : ""}It was warmer than normal at ${placed.filter(s => s.year.anomaly > 0).length} of the ${placed.length} stations that can be compared.`;
      document.querySelector("#st-year tbody").innerHTML = placed.map(s => { const q = s.year, near = Math.abs(gap(s)) < .3, odd = holes(s);
        return `<tr><td><b>${s.name}</b><span class="sub">${s.region}</span></td><td>${q.place === 1 ? (odd ? "warmest" : "<b>warmest</b>") : th(q.place) + " warmest"}<span class="sub">of ${q.of} years since ${q.since}${near && !odd ? " · too close to call" : ""}${odd ? `<br>not a fair place: ${q.missing} of the ${q.recent} years since 1991 are missing` : ""}</span></td><td class="num">${t(q.mean)}</td><td class="num"${colour(q.anomaly)}>${sign(q.anomaly)}</td><td>${q.warmest}<span class="sub">${sign(q.warmest_anomaly)}</span></td></tr>`; }).join("");
    }
    // silent: nothing heard for more than a day (the South Pole is normally quiet for six hours at a time)
    const utc = x => Date.parse(x.replace(" ", "T") + "Z");
    const silent = s => !s.late && s.now == null && (!s.last_report || utc(d.newest_report) - utc(s.last_report) > 864e5);
    const since = s => s.last_report ? "silent since " + new Date(utc(s.last_report)).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }) : "not heard from yet";
    // --- one station: its last days, its last twelve months and its whole record, from the files the site keeps
    const DAY = 864e5, RED = "#e10600", NAVY = "#13293d", dir_ = "charts/stations/";
    let files = null;
    const csv = f => fetch(dir_ + f + ".csv", { cache: "no-store" }).then(r => { if (!r.ok) throw new Error(f); return r.text(); }).then(x => {
      const by = {};
      x.trim().split("\n").slice(1).forEach(l => { const p = l.trim().split(","); (by[p[0]] = by[p[0]] || []).push(p.slice(1)); });
      return by; });
    const load = () => files = files || Promise.all(["obs", "daily", "ghcn_recent", "normals", "annual"].map(csv).concat(csv("monthly").catch(() => ({})))).catch(e => { files = null; throw e; });
    const doy = ms => { const x = new Date(ms), m = x.getUTCMonth(), n = x.getUTCDate();          // day 1 to 365; 29 February counts as the 28th
      return m === 1 && n === 29 ? 59 : Math.round((Date.UTC(2001, m, n) - Date.UTC(2001, 0, 1)) / DAY) + 1; };
    const say = (ms, o) => new Date(ms).toLocaleDateString("en-GB", Object.assign({ day: "numeric", month: "short", timeZone: "UTC" }, o));
    const plot = (title, note, o) => {                      // o: x0, x1, ticks [[x, label]], lines [{pts, colour, w, gap, dots}], band [[x, low, high]]
      const W = o.wide && window.innerWidth > 760 ? 960 : 440, H = 190, L = 34, R = W - 8, T = 8, B = H - 20;
      const vs = o.lines.flatMap(l => l.pts.map(p => p[1])).concat((o.band || []).flatMap(b => [b[1], b[2]]));
      let lo = Math.min(...vs), hi = Math.max(...vs);
      const pad = Math.max(.5, (hi - lo) * .05); lo -= pad; hi += pad;
      const step = [.5, 1, 2, 5, 10, 20].find(q => (hi - lo) / q <= 6) || 25;
      const X = x => (L + (x - o.x0) / (o.x1 - o.x0) * (R - L)).toFixed(1), Y = v => (B - (v - lo) / (hi - lo) * (B - T)).toFixed(1);
      let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#eaf3f8"/>`;
      if (o.band && o.band.length) g += `<polygon fill="#b9dbea" points="${o.band.map(b => X(b[0]) + "," + Y(b[2])).concat(o.band.slice().reverse().map(b => X(b[0]) + "," + Y(b[1]))).join(" ")}"/>`;
      for (let v = Math.ceil(lo / step) * step; v <= hi; v += step)
        g += `<line x1="${L}" x2="${R}" y1="${Y(v)}" y2="${Y(v)}" stroke="${Math.abs(v) < 1e-9 ? "#5b1a8c" : "#b8c7d2"}" stroke-width=".7" stroke-dasharray="3 3"/><text x="${L - 4}" y="${+Y(v) + 3}" text-anchor="end">${(v < -1e-9 ? "−" : "") + Math.abs(v).toFixed(step < 1 ? 1 : 0)}</text>`;
      o.ticks.forEach(k => { g += `<line x1="${X(k[0])}" x2="${X(k[0])}" y1="${T}" y2="${B}" stroke="#b8c7d2" stroke-width=".7" stroke-dasharray="3 3"/><text x="${X(k[0])}" y="${H - 6}" text-anchor="middle">${k[1]}</text>`; });
      o.lines.forEach(l => {                                // a line breaks where data is missing
        let part = []; const parts = [part];
        l.pts.forEach((p, i) => { if (i && p[0] - l.pts[i - 1][0] > l.gap) parts.push(part = []); part.push(p); });
        parts.forEach(q => { if (q.length > 1) g += `<polyline fill="none" stroke="${l.colour}" stroke-width="${l.w}" stroke-linejoin="round" points="${q.map(p => X(p[0]) + "," + Y(p[1])).join(" ")}"/>`;
          if (l.dots || q.length === 1) g += q.map(p => `<circle cx="${X(p[0])}" cy="${Y(p[1])}" r="${l.big ? 4 : 1.8}" fill="${l.colour}"/>`).join(""); });
      });
      return `<figure class="spark${o.wide ? " wide" : ""}"><figcaption>${title}<span>${note}</span></figcaption><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${title}">${g}</svg></figure>`;
    };
    const mark = (c, x, band) => `<i class="key${band ? " band" : ""}" style="background:${c}"></i>${x}`;
    // the whole record of one month, one season or the year; the buttons choose which
    const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], SEASONS = ["Dec-Feb", "Mar-May", "Jun-Aug", "Sep-Nov"];
    const LABEL = { year: "Whole year" };
    SEASONS.forEach((x, i) => LABEL["s" + i] = x); MONTHS.forEach((x, i) => LABEL["m" + i] = x);
    let records = {};
    const record = k => {
      const ys = records[k], x0 = ys[0][0], x1 = ys[ys.length - 1][0], ten = [], ticks = [], every = x1 - x0 > 90 ? 20 : 10;
      ys.forEach(p => { const w = ys.filter(q => q[0] > p[0] - 10 && q[0] <= p[0]); if (w.length > 6) ten.push([p[0], w.reduce((a, q) => a + q[1], 0) / w.length]); });
      for (let x = Math.ceil(x0 / every) * every; x <= x1; x += every) ticks.push([x, x]);
      const rank = ys.slice().sort((a, b) => b[1] - a[1]), hot = rank[0], cold = rank[rank.length - 1];
      return plot((k === "year" ? "Every year" : "Every " + LABEL[k]) + " since " + x0, mark("#7f9bb3", "mean, °C") + mark(RED, "ten years"), { x0: x0 - 1, x1: x1 + 1, ticks,
        lines: [{ pts: ys, colour: "#7f9bb3", w: 1, gap: 1, dots: true }, { pts: ten, colour: RED, w: 2, gap: 1 }] })
        + `<p class="note">Warmest: ${hot[0]} (${t(hot[1])} °C). Coldest: ${cold[0]} (${t(cold[1])} °C). ${ys.length} years with data, the last one ${x1}.</p>`;
    };
    const detail = (s, [obs, own, long, norm, year, month]) => {
      const now = Date.parse(d.newest_report.replace(" ", "T") + "Z"), today = Math.floor(now / DAY) * DAY, out = [], notes = [];
      const n = {}; (norm[s.icao] || []).forEach(p => n[+p[0]] = [+p[1], +p[2], +p[3]]);
      const has = !!n[1];
      // the hourly reports
      const hours = (obs[s.icao] || []).map(p => [Date.parse(p[0].replace(" ", "T") + "Z"), +p[1]]);
      if (hours.length > 2) {
        const x0 = hours[0][0], x1 = Math.max(now, hours[hours.length - 1][0]), ticks = [], every = x1 - x0 > 3 * DAY ? DAY : DAY / 2;
        for (let x = Math.ceil(x0 / every) * every; x <= x1; x += every) ticks.push([x, x % DAY ? "12:00" : say(x)]);
        const lines = [{ pts: hours, colour: RED, w: 1.6, gap: 4 * 36e5 }];
        if (has) lines.unshift({ pts: [[x0, n[doy(x0)][0]], [x1, n[doy(x1)][0]]], colour: NAVY, w: 1, gap: Infinity });
        out.push(plot("The last days, every report", mark(RED, "°C, times in UTC") + (has ? mark(NAVY, "normal for the date") : ""), { x0, x1, ticks, lines }));
      }
      // the last twelve months: the site's own daily means go before NOAA's long record, as in the big picture
      const from = today - 365 * DAY, m = {};
      (long[s.icao] || []).concat(own[s.icao] || []).forEach(p => m[p[0]] = +p[1]);
      const days = Object.keys(m).sort().map(k => [Date.parse(k + "T00:00:00Z"), m[k]]).filter(p => p[0] >= from && (!has || Math.abs(p[1] - n[doy(p[0])][0]) < 25));
      const lately = s.now == null ? [] : hours.filter(p => p[0] > now - DAY), dot = lately.length ? [[now, lately.reduce((a, p) => a + p[1], 0) / lately.length]] : [];
      if (days.length > 1 || (has && dot.length)) {
        const band = [], mean = [], ticks = [];
        for (let x = from; x <= today + DAY; x += DAY) { if (has) { const q = n[doy(x)]; band.push([x, q[1], q[2]]); mean.push([x, q[0]]); } if (new Date(x).getUTCDate() === 1) ticks.push([x, say(x, { day: undefined })]); }
        const lines = [{ pts: days, colour: RED, w: 1.6, gap: DAY }, { pts: dot, colour: RED, w: 1, gap: DAY, big: true }];
        if (has) lines.unshift({ pts: mean, colour: NAVY, w: 1.2, gap: Infinity });
        out.push(plot("The last twelve months, day by day", mark(RED, "daily mean, °C") + (dot.length ? `<i class="dot now"></i>last 24 hours: ${t(dot[0][1])} °C` : "") + (has ? mark(NAVY, "normal 1991-2020") + mark("#b9dbea", "four days in five", true) : ""),
          { wide: true, x0: from, x1: today + DAY, ticks: window.innerWidth <= 760 ? ticks.filter((k, i) => i % 2 === 0) : ticks, band, lines }));
        const last = days.length ? days[days.length - 1][0] : 0;
        if (today - last > 4 * DAY) notes.push(days.length ? `The daily values stop on ${say(last, { month: "long" })}: nothing newer has been published yet.` : s.late ? `The daily values stop on ${say(Date.parse(s.last_day), { month: "long", year: "numeric" })}.` : "No daily values of the past year could be found for this station yet; the site builds up its own.");
      }
      if (!has) notes.push("There is no long record for this station that can be used, so there is no normal to compare with.");
      if (s.dmi) notes.push(`The days of the past year come from the <a href="https://www.dmi.dk/friedata">Danish Meteorological Institute</a> (DMI, CC BY 4.0).`);
      else if (s.filled) notes.push(`${s.filled.days} of these days come from NOAA's hourly archive (its station ${s.filled.name || s.filled.id}, number ${s.filled.id}).`);
      // every month of the record; months that are not in it yet come from the daily values above, when 25 days are there
      const months = {}, sums = {};
      (month[s.icao] || []).forEach(p => months[+p[0]] = p.slice(1).map(v => v === "" ? null : +v));
      days.forEach(p => { const x = new Date(p[0]), k = x.getUTCFullYear() * 12 + x.getUTCMonth(); (sums[k] = sums[k] || []).push(p[1]); });
      Object.keys(sums).forEach(k => { const y = Math.floor(k / 12), i = k % 12; if (sums[k].length < 25) return;
        months[y] = months[y] || Array(12).fill(null); if (months[y][i] == null) months[y][i] = sums[k].reduce((a, v) => a + v, 0) / sums[k].length; });
      const val = (y, i) => months[y] ? months[y][i] : null, years = Object.keys(months).map(Number).sort((a, b) => a - b);
      const series = { year: (year[s.icao] || []).map(p => [+p[0], +p[1]]) };
      MONTHS.forEach((q, i) => series["m" + i] = years.map(y => [y, val(y, i)]).filter(p => p[1] != null));
      SEASONS.forEach((q, i) => series["s" + i] = years.concat(years.length ? [years[years.length - 1] + 1] : []).map(y => {      // December counts with the January after it
        const v = i ? [0, 1, 2].map(k => val(y, i * 3 - 1 + k)) : [val(y - 1, 11), val(y, 0), val(y, 1)];
        return [y, v.some(q => q == null) ? null : (v[0] + v[1] + v[2]) / 3]; }).filter(p => p[1] != null));
      records = series;
      const can = Object.keys(series).filter(k => series[k].length > 9), first = can.includes("year") ? "year" : can[0];
      const pick = can.length ? `<p class="note st-pick">${can.map(k => `<button class="linkbtn" data-rec="${k}"${k === first ? " disabled" : ""}>${LABEL[k]}</button>`).join(" ")}</p>` : "";
      if (can.length) out.splice(hours.length > 2 ? 1 : 0, 0, `<div class="st-rec">${record(first)}</div>`);
      // each of the last twelve whole months among all the same months of the record
      let table = "";
      if (has) {
        const list = [], here = new Date(today);
        for (let k = 1; k <= 12; k++) { const x = new Date(Date.UTC(here.getUTCFullYear(), here.getUTCMonth() - k, 1)), y = x.getUTCFullYear(), i = x.getUTCMonth(), v = val(y, i), all_ = series["m" + i];
          if (v == null || all_.length < 10) continue;
          const len = new Date(Date.UTC(y, i + 1, 0)).getUTCDate(); let usual = 0; for (let q = 0; q < len; q++) usual += n[doy(x.getTime() + q * DAY)][0] / len;
          const warmer = all_.filter(p => p[1] > v + 1e-9).length + 1, colder = all_.filter(p => p[1] < v - 1e-9).length + 1, hot = warmer <= colder, place = hot ? warmer : colder;
          const nth = place === 1 ? "" : place + (place % 10 === 1 && place % 100 !== 11 ? "st " : place % 10 === 2 && place % 100 !== 12 ? "nd " : place % 10 === 3 && place % 100 !== 13 ? "rd " : "th ");
          list.push(`<tr><td>${MONTHS[i]} ${y}</td><td class="num">${t(v)}</td><td class="num">${t(usual)}</td><td class="num"${colour(v - usual)}>${sign(v - usual)}</td><td>${nth}${hot ? "warmest" : "coldest"} of ${all_.length}</td></tr>`); }
        if (list.length) table = `<table class="data st-months"><thead><tr><th>Month</th><th class="num">Mean °C</th><th class="num">Normal</th><th class="num">Difference</th><th>Among all the same months since ${years[0]}</th></tr></thead><tbody>${list.join("")}</tbody></table>`;
      }
      if (silent(s)) notes.unshift(`<span class="dot off"></span>${since(s)[0].toUpperCase() + since(s).slice(1)}.`);
      return `<div class="st-detail">${whereMap(s, all)}<p class="note"><b>${s.name}</b> · ${s.place} · ${Math.abs(s.lat).toFixed(2)}° ${s.lat >= 0 ? "N" : "S"}, ${Math.abs(s.lon).toFixed(2)}° ${s.lon >= 0 ? "E" : "W"} · ${s.late ? "WMO number " + s.wmo : "station code " + s.icao} · <button class="linkbtn" data-dl="${s.icao}">${s.record_years ? "Download the whole record" : "Download the daily means"} (CSV)</button><br>${notes.join(" ")}</p><div class="st-fc" hidden><h3>The next ten days</h3><div class="tc-box"></div></div>${pick}<div class="sparks">${out.join("")}</div><div class="timechart st-any"></div>${table}</div>`;
    };
    // under the small charts: the forecast, and the whole daily record in the big chart of the front page, with every measurement the station makes
    const NAMES = { mean_C: ["Mean", "°C", 1, 1], min_C: ["Lowest", "°C", 1, 1], max_C: ["Highest", "°C", 1, 1], precipitation_mm: ["Precipitation", "mm", 1, "plain"], snow_depth_cm: ["Snow depth", "cm", 0, "plain"] };
    const extras = (box, s, norm) => {
      const n = {}; (norm[s.icao] || []).forEach(p => n[+p[0]] = [+p[1], +p[2], +p[3]]);
      const fc = box.querySelector(".st-fc"); placeForecast.has(s.icao).then(yes => { if (!yes || !fc.isConnected) return; fc.hidden = false; return placeForecast.draw(fc.querySelector(".tc-box"), s.icao, n[1] ? n : null); }).catch(() => fc.remove());
      const el = box.querySelector(".st-any");
      stationData.text(s.record_years ? s : Object.assign({}, s, { file: null })).then(raw => {
        const rows = raw.split("\n"), head = rows[0].split(","), year = +rows[rows.length - 1].slice(0, 4), file = s.record_years ? `stations/full/${s.icao}.csv` : "stations/daily.csv";
        const series = Object.keys(NAMES).filter(h => head.includes(h) && rows.slice(1).filter(r => r.split(",")[head.indexOf(h)]).length > 60).map(h => ({ name: NAMES[h][0], file, y: h, unit: NAMES[h][1], n: NAMES[h][2], gap: 6, zero: NAMES[h][3] === 1, warm: NAMES[h][3], normals: h === "mean_C" && n[1] ? Array.from({ length: 365 }, (_, i) => n[i + 1]) : null, normal: 1, get: () => Promise.resolve(raw), source: s.dmi ? "NOAA, DMI" : "NOAA" }));
        if (!el.isConnected) return; if (!series.length) return el.remove();
        timechart(el, { title: "Any year, any period", start: "jan", years: 1, warm: 1, pick: [year - 1, year - 2, year - 10], series }, "station");
      }).catch(e => { console.error(e); el.remove(); });
    };
    const toggle = row => {
      const id = row.dataset.id, was = open === id;
      body.querySelectorAll("tr.detail").forEach(x => x.remove()); body.querySelectorAll("tr.pick.open").forEach(x => x.classList.remove("open"));
      open = was ? null : id;
      if (was) return;
      row.classList.add("open");
      row.insertAdjacentHTML("afterend", '<tr class="detail"><td colspan="7"><p class="note">Loading the measurements…</p></td></tr>');
      const put = x => { const cell = body.querySelector("tr.detail td"); if (!cell || open !== id) return; cell.innerHTML = x;
        const box = cell.querySelector(".st-detail"), wrap = cell.closest(".table-wrap"); if (box) box.style.width = Math.min(cell.clientWidth, wrap.clientWidth) - 24 + "px"; };
      load().then(f => { const s = all.find(s => s.icao === id); put(detail(s, f)); const box = body.querySelector("tr.detail .st-detail"); if (box && open === id) extras(box, s, f[3]); }).catch(e => { console.error(e); put('<p class="note">The measurements could not be loaded.</p>'); });
    };
    body.addEventListener("click", e => { const b = e.target.closest("[data-dl]"); if (b) { const s = all.find(x => x.icao === b.dataset.dl); stationData.one(b, s.record_years ? s : Object.assign({}, s, { file: null })); } });
    body.addEventListener("click", e => { const b = e.target.closest("[data-rec]"); if (!b) return;
      b.parentNode.querySelectorAll("button").forEach(x => x.disabled = x === b); body.querySelector(".st-rec").innerHTML = record(b.dataset.rec); });
    body.addEventListener("click", e => { const row = e.target.closest("tr.pick"); if (row) toggle(row); });
    body.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { const row = e.target.closest("tr.pick"); if (row) { e.preventDefault(); toggle(row); } } });

    document.querySelectorAll("#st-lists th[data-k]").forEach(th => th.addEventListener("click", () => {
      const k = th.dataset.k, first = k === "name" ? 1 : -1;
      if (th.closest("table[data-late]")) { lateDir = lateKey === k ? -lateDir : first; lateKey = k; } else { dir = key === k ? -dir : first; key = k; }
      show();
    }));
    show();
    // one part at a time; #late, #warmest or the code of a station in the address opens that part
    const PARTS = { arctic: "Arctic", late: "Arctic, coming in late", antarctic: "Antarctica", warmest: document.getElementById("st-yearhead").textContent, year: "The last twelve months", records: "The long records" }, tabs = document.getElementById("st-tabs");
    if (!placed.length) delete PARTS.warmest;
    const part = k => { document.querySelectorAll("[data-st-panel]").forEach(p => p.hidden = p.dataset.stPanel !== k); tabs.innerHTML = Object.entries(PARTS).map(([q, n]) => `<button class="tab" data-p="${q}" aria-selected="${q === k}">${n}</button>`).join(""); };
    tabs.addEventListener("click", e => { const b = e.target.closest("[data-p]"); if (b) part(b.dataset.p); });
    // the parts above fill in later and push this one down: keep it in view until the visitor scrolls
    let hold = null; ["wheel", "touchstart", "keydown", "pointerdown"].forEach(k => addEventListener(k, () => hold = null, { passive: true }));
    const keep = x => { hold = x; [0, 400, 1200, 2500].forEach(t => setTimeout(() => hold === x && x.scrollIntoView(), t)); };
    const follow = () => { const k = location.hash.slice(1), s = all.find(s => s.icao === k);
      if (s) { part(s.region === "Antarctic" ? "antarctic" : s.late ? "late" : "arctic"); const row = body.querySelector(`tr.pick[data-id="${k}"]`); if (row) { if (open !== k) toggle(row); keep(row); } }
      else if (PARTS[k]) { part(k); keep(document.getElementById("stations")); } else if (["stations", "animations", "ao", "videos-head"].includes(k)) keep(document.getElementById(k)); };
    part("arctic"); follow(); addEventListener("hashchange", follow);
    // the names in the card at the top: hover for the map, click for the station
    const maps = document.getElementById("st-maps"), today = Date.now();
    if (land) maps.innerHTML = `<figure class="card"><h3>Arctic</h3>${bigMap("Arctic", all, today)}</figure><figure class="card"><h3>Antarctica</h3>${bigMap("Antarctic", all, today)}</figure>
      <p class="st-key"><span>Compared with normal:</span>${["10° colder", "5 to 10°", "2 to 5°", "normal", "2 to 5°", "5 to 10°", "10° warmer"].map((n, i) => `<span><i style="background:${BANDS[i][1]}"></i>${n}</span>`).join("")}<span><i style="background:#c3ced6"></i>nothing new</span></p>`; else maps.remove();
    const card = document.getElementById("st-top"), pop = document.createElement("div"); pop.className = "st-pop"; pop.hidden = true; document.body.append(pop);
    const hide = () => pop.hidden = true;
    const peek = e => { const a = e.target.closest(".st-go"); if (!a) return; const s = all.find(q => q.icao === a.dataset.s), onMap = !!a.closest("#st-maps"), map = onMap ? "" : whereMap(s, all), n = newest(s, today); if (!map && !onMap) return; pop.classList.toggle("small", onMap);
      pop.innerHTML = `${map}<b>${s.name}</b><span>${s.place}</span><span>${n ? `<strong>${t(n.v)} °C</strong> ${n.says}${n.diff != null ? `, ${Math.abs(n.diff) < .05 ? "exactly normal" : `${Math.abs(n.diff).toFixed(1)}° ${n.diff > 0 ? "warmer" : "colder"} than normal`}` : ""}` : s.last_day ? "Nothing new since " + new Date(s.last_day).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }) : "No report today"}</span>`; pop.hidden = false;
      const q = a.getBoundingClientRect(), h = pop.offsetHeight, w = pop.offsetWidth; pop.style.left = Math.max(8, Math.min(innerWidth - w - 8, q.left + q.width / 2 - w / 2)) + "px"; pop.style.top = (q.bottom + 8 + h < innerHeight ? q.bottom + 8 : Math.max(8, q.top - h - 8)) + "px"; };
    card.addEventListener("pointerover", e => { if (e.pointerType === "mouse") peek(e); }); card.addEventListener("pointerout", e => { if (e.target.closest(".st-go")) hide(); });
    card.addEventListener("focusin", e => { if (e.target.matches(":focus-visible")) peek(e); }); card.addEventListener("focusout", hide); addEventListener("scroll", hide, { passive: true });
    card.addEventListener("click", e => { const a = e.target.closest(".st-go"); if (!a) return; hide(); e.preventDefault(); if (location.hash === "#" + a.dataset.s) follow(); else location.hash = a.dataset.s; });
  }).catch(e => { console.error(e); document.getElementById("stations").remove(); });
})();
