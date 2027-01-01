// Charts with a choice of period, drawn in the page from the data files the scripts save.
// Put <div class="timechart" data-chart="extent"></div> on a page; what it shows is in CHARTS below.
// warm: a temperature, so "warmest years" instead of "lowest minimums" among the ready-made choices.
// With years: 1 every year is a button and every chosen year a line, for every period up to ten years: the same stretch of days, ending on
// the same date in that year. pick: the years shown at first.
// regions: a row of buttons for the place, each with its own series; a file is only fetched when its region is chosen. data-region="Antarctic" starts there.
// To add one: a file in charts/ with a date (or month) and a value on every line, and an entry here.
//   file: under charts/ · y: column with the value (default: the last one) · wide: a line per day of the year, a column per year
//   fill: one value a week, drawn as a line to be read on every day · div: divide by this · gap: days without data after which the line breaks · normal: also the 1991-2020 normal · zero: a line at 0
(() => {
  const D = 864e5, CHARTS = {
    extent: { title: "Sea ice: any year, any period", start: "jan", years: 1, pick: [2025, 2020, 2016, 2012, 2007, 1980], regions: { Arctic: [
      { name: "JAXA extent", file: "JAXA_Extent.csv", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "JAXA / ADS-NIPR VISHOP" },
      { name: "NSIDC extent", file: "NSIDC_Extent.csv", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "NSIDC Sea Ice Index v4" },
      { name: "NSIDC area", about: "5-day trailing average", file: "NSIDC_Area.csv", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "NSIDC Sea Ice Index v4" },
      { name: "OSI SAF extent", file: "OSI_SAF_Extent.csv", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "EUMETSAT OSI SAF" },
      { name: "OSI SAF area", file: "OSI_SAF_Area.csv", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "EUMETSAT OSI SAF" },
      { name: "Bremen extent", file: "more/bremen_extent.csv", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "University of Bremen (ASI algorithm)" },
      { name: "Bremen area", file: "more/bremen_area.csv", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "University of Bremen (ASI algorithm)" },
      { name: "MASIE extent", about: "since 2006", file: "more/masie.csv", div: 1e6, unit: "million km²", n: 2, source: "NSIDC / US National Ice Center, MASIE-NH (4 km)" }], Antarctic: [
      { name: "JAXA extent", file: "records/antarctic_daily.csv", y: "jaxa_extent_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "JAXA / ADS-NIPR VISHOP" },
      { name: "NSIDC extent", file: "records/antarctic_daily.csv", y: "nsidc_extent_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "NSIDC Sea Ice Index v4" },
      { name: "NSIDC area", about: "5-day trailing average", file: "records/antarctic_daily.csv", y: "nsidc_area_5day_average_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "NSIDC Sea Ice Index v4" },
      { name: "OSI SAF extent", file: "records/antarctic_daily.csv", y: "osisaf_extent_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "EUMETSAT OSI SAF" },
      { name: "OSI SAF area", file: "records/antarctic_daily.csv", y: "osisaf_area_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "EUMETSAT OSI SAF" }], Global: [
      { name: "JAXA extent", file: "records/global_daily.csv", y: "jaxa_extent_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "JAXA / ADS-NIPR VISHOP" },
      { name: "NSIDC extent", file: "records/global_daily.csv", y: "nsidc_extent_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "NSIDC Sea Ice Index v4" },
      { name: "NSIDC area", about: "5-day trailing average", file: "records/global_daily.csv", y: "nsidc_area_5day_average_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "NSIDC Sea Ice Index v4" },
      { name: "OSI SAF extent", file: "records/global_daily.csv", y: "osisaf_extent_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "EUMETSAT OSI SAF" },
      { name: "OSI SAF area", file: "records/global_daily.csv", y: "osisaf_area_km2", div: 1e6, unit: "million km²", n: 2, normal: 1, source: "EUMETSAT OSI SAF" }] } },
    volume: { title: "Arctic sea ice volume: any year, any period", start: "jan", years: 1, pick: [2025, 2024, 2017, 2012, 1980], series: [
      { name: "CryoSat-2 + SMOS (measured)", file: "thickness/volume.csv", y: "volume", unit: "thousand km³", n: 1, gap: 20, fill: 1, about: "October to April only, the mean of seven days", source: "AWI/ESA, CS2SMOS v300" },
      { name: "PIOMAS", file: "PIOMAS_Volume.csv", y: "volume", unit: "thousand km³", n: 1, normal: 1, about: "stopped at 28 February 2026", source: "PIOMAS, University of Washington" },
      { name: "US Navy model (HYCOM)", file: "volume/hycom_volume_all.csv", y: "volume", unit: "thousand km³", n: 1, source: "ESPC-D V02 (HYCOM + CICE), via HYCOM.org" }] },
    export: { title: "Ice export: any year, any period", start: "1y", years: 1, pick: [2025, 2024], series: [
      { name: "Fram Strait", file: "export/week.csv", y: "fram", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" },
      { name: "Nares Strait", file: "export/week.csv", y: "nares", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" },
      { name: "Bering Strait", file: "export/week.csv", y: "bering", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" },
      { name: "Svalbard to Franz Josef Land", file: "export/week.csv", y: "barents", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" },
      { name: "Queen Elizabeth Islands", file: "export/week.csv", y: "qei", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" },
      { name: "M'Clure Strait", file: "export/week.csv", y: "mclure", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" },
      { name: "Davis Strait", file: "export/week.csv", y: "davis", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" },
      { name: "All of the Arctic Ocean", file: "export/week.csv", y: "all", unit: "km³ a day", n: 1, zero: 1, about: "mean of seven days", source: "US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org" }] },
    thickness: { title: "Ice thickness measured from space: any winter", start: "near", years: 1, pick: [2025, 2024, 2023, 2017, 2013], series: [
      { name: "CryoSat-2 + SMOS", file: "thickness/volume.csv", y: "thickness", unit: "m", n: 2, gap: 20, fill: 1, about: "the mean over all ice, seven days together", source: "AWI/ESA, CS2SMOS v300" }] },
    icesat2: { title: "Average ice thickness from space, month by month", start: "all", ranges: ["1y", "3y", "5y", "all"], picture: ["Winters compared", "volume/ICESat-2 mean thickness.png"], series: [
      { name: "ICESat-2", file: "volume/icesat2_monthly.csv", y: "mean_thickness_m", unit: "m", n: 2, gap: 45, dots: 1, source: "NASA ICESat-2, via NSIDC. No summer months: over melting ice the method does not work" }] },
    arctic_temperature: { title: "Arctic air temperature: any year, any period", warm: 1, start: "1y", years: 1, pick: [2025, 2024, 2016, 1980], series: [
      { name: "Arctic (66.5-90°N)", file: "ERA5_Arctic_T2.csv", wide: 1, unit: "°C", n: 1, normal: 1, zero: 1, source: "ERA5 via Climate Reanalyzer" }] },
    world_temperature: { title: "Global air temperature: any year, any period", warm: 1, start: "1y", years: 1, pick: [2025, 2024, 2016, 1980], series: [
      { name: "World", file: "climate/ERA5_World_T2.csv", wide: 1, unit: "°C", n: 2, normal: 1, source: "ERA5 via Climate Reanalyzer" }] },
    sst: { title: "Sea surface temperature: any year, any period", warm: 1, start: "1y", years: 1, pick: [2025, 2024, 2023, 2016, 1985], series: [
      { name: "World (60°S-60°N)", file: "other/sst_world.csv", wide: 1, unit: "°C", n: 2, normal: 1, source: "NOAA OISST v2.1 via Climate Reanalyzer" },
      { name: "North Atlantic (0-60°N)", file: "climate/north_atlantic_sst.csv", wide: 1, unit: "°C", n: 2, normal: 1, source: "NOAA OISST v2.1 via Climate Reanalyzer" }] },
    gases: { title: "Greenhouse gases, any period", start: "10y", series: [
      { name: "CO₂, daily", file: "climate/co2_daily.csv", unit: "ppm", n: 1, source: "NOAA GML, Mauna Loa", gap: 20 },
      { name: "CO₂, monthly since 1958", file: "climate/co2_monthly.csv", unit: "ppm", n: 1, gap: 70, source: "NOAA GML, Mauna Loa" },
      { name: "Methane", file: "climate/ch4_monthly.csv", unit: "ppb", n: 0, gap: 45, source: "NOAA GML, global average" },
      { name: "Nitrous oxide", file: "climate/n2o_monthly.csv", unit: "ppb", n: 1, gap: 45, source: "NOAA GML, global average" },
      { name: "SF₆", file: "climate/sf6_monthly.csv", unit: "ppt", n: 2, gap: 45, source: "NOAA GML, global average" }] },
    ao: { title: "Arctic Oscillation, any period", start: "1y", series: [
      { name: "Daily index", file: "other/ao.csv", unit: "", n: 1, zero: 1, source: "NOAA Climate Prediction Center" }] },
    enso: { title: "El Niño and La Niña, any period", start: "10y", series: [
      { name: "Niño 3.4, weekly", file: "climate/nino34_weekly.csv", unit: "°C", n: 1, gap: 20, zero: 1, source: "NOAA Climate Prediction Center" },
      { name: "Relative index (RONI), official", file: "climate/roni.csv", unit: "°C", n: 1, gap: 45, zero: 1, source: "NOAA Climate Prediction Center" },
      { name: "Trade winds, central Pacific", file: "climate/enso_wind_clouds.csv", y: "trade_wind_central_pacific", unit: "m/s", n: 1, gap: 45, zero: 1, about: "difference from normal", source: "NOAA Climate Prediction Center" },
      { name: "Old index (ONI)", file: "climate/oni.csv", unit: "°C", n: 1, gap: 45, zero: 1, source: "NOAA Climate Prediction Center" }] },
    snow: { title: "Snow cover of the Northern Hemisphere, any period", start: "3y", series: [
      { name: "Weekly, on land", file: "other/snow_weekly.csv", unit: "million km²", n: 1, gap: 20, source: "Rutgers University Global Snow Lab" }] } };
  const LABEL = { jan: "January to December", near: "60 days either side", "3m": "3 months", "1y": "1 year", "3y": "3 years", "5y": "5 years", "10y": "10 years", "30y": "30 years", all: "All" };
  const back = (t, r) => { const d = new Date(t), k = parseInt(r); r.endsWith("m") ? d.setUTCMonth(d.getUTCMonth() - k) : d.setUTCFullYear(d.getUTCFullYear() - k); return d.getTime(); };
  const day = (t, o) => new Date(t).toLocaleDateString("en-GB", Object.assign({ day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }, o));
  const doy = t => { const d = new Date(t), m = d.getUTCMonth(), n = d.getUTCDate(); return m === 1 && n === 29 ? 58 : Math.round((Date.UTC(2001, m, n) - Date.UTC(2001, 0, 1)) / D); };
  const enc = f => "charts/" + f.split("/").map(encodeURIComponent).join("/"), files = {}, texts = {};
  const text = f => texts[f] = texts[f] || fetch(enc(f), { cache: "no-store" }).then(r => { if (!r.ok) throw new Error(f); return r.text(); });

  // the unit the visitor chose (units.js); a difference from normal has no 32 to add
  const unitOf = s => window.asifUnits ? asifUnits.of(s.unit, /nino34|roni|oni\.csv|enso_wind/.test(s.file)) : { unit: s.unit, f: v => v };
  const read = s => files[s.file + (s.y || "")] = files[s.file + (s.y || "")] || (s.get ? s.get() : text(s.file)).then(raw => {
    const rows = raw.trim().split("\n").map(l => l.trim().split(",")), head = rows.shift(), pts = [], fu = unitOf(s).f;
    const put = (t, v) => { if (v !== "" && v != null && isFinite(t) && isFinite(+v)) pts.push([t, fu(+v / (s.div || 1))]); };
    if (s.wide) head.slice(1).forEach((y, c) => { const leap = new Date(Date.UTC(+y, 1, 29)).getUTCMonth() === 1; rows.forEach(r => { if (+r[0] < 366 || leap) put(Date.UTC(+y, 0, +r[0]), r[c + 1]); }); });
    else {
      const dc = Math.max(head.indexOf("date"), head.indexOf("month")), vc = s.y ? head.indexOf(s.y) : head.length - 1;
      rows.forEach(r => put(Date.parse(r[dc].length === 7 ? r[dc] + "-15T00:00:00Z" : r[dc].slice(0, 10) + "T00:00:00Z"), r[vc]));
    }
    pts.sort((a, b) => a[0] - b[0]);
    if (s.fill) for (let i = pts.length - 1; i > 0; i--) {   // a value a week: a straight line between them, so that every day can be read
      const [a, b] = [pts[i - 1], pts[i]], n = Math.round((b[0] - a[0]) / D); if (n > 1 && n <= s.gap) pts.splice(i, 0, ...Array.from({ length: n - 1 }, (_, k) => [a[0] + (k + 1) * D, a[1] + (b[1] - a[1]) * (k + 1) / n])); }
    let normal = s.normals ? s.normals.map(q => q && q.map(fu)) : null;                                      // for every day of the year: the mean and where four days in five fall, smoothed over 15 days
    if (s.normal && !normal) {
      const by = Array.from({ length: 365 }, () => []);
      pts.forEach(p => { const y = new Date(p[0]).getUTCFullYear(); if (y >= 1991 && y <= 2020) by[doy(p[0])].push(p[1]); });
      if (by.every(b => b.length >= 25)) {
        const raw = by.map(b => { b.sort((x, y) => x - y); return [b.reduce((x, y) => x + y, 0) / b.length, b[Math.round((b.length - 1) * .1)], b[Math.round((b.length - 1) * .9)]]; });
        normal = raw.map((_, i) => [0, 1, 2].map(k => { let a = 0; for (let j = -7; j <= 7; j++) a += raw[(i + j + 365) % 365][k]; return a / 15; }));
      }
    }
    return { pts, normal };
  });

  // the size of the drawing: wide, for a phone, or filling the screen
  const size = (box, tall) => { if (document.fullscreenElement && document.fullscreenElement.contains(box)) { const W = Math.max(700, Math.min(1500, window.innerWidth - 60)); return [false, W, Math.max(260, window.innerHeight - box.getBoundingClientRect().top - 150) * W / Math.max(300, box.clientWidth)]; }
    return box.clientWidth < 560 ? [true, 420, tall ? 300 : 270] : [false, 1000, tall ? 440 : 380]; };
  // zoom: [a, b], the part of the period that is shown, from 0 to 1. Both draw functions give back the length of the whole period in days
  // the newest value: a ball at the end of the line, and the number in red on the scale beside it
  const flag = (g, x, y, R, text) => g.replace(new RegExp(`<text x="${R + 5}" y="([\\d.]+)">[^<]*</text>`, "g"), (m, at) => Math.abs(at - 3.5 - y) < 16 ? "" : m) + `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.8" fill="#f0502d"/><rect x="${R + 2}" y="${(y - 9).toFixed(1)}" width="${Math.min(44, text.length * 6.6 + 7).toFixed(1)}" height="18" rx="4" fill="#f0502d"/><text x="${R + 5}" y="${(y + 4).toFixed(1)}" style="fill:#fff;font-weight:700">${text}</text>`;
  const draw = (box, s, data, range, zoom) => {
    const { pts, normal } = data, end0 = pts[pts.length - 1][0], from0 = range === "all" ? pts[0][0] : Math.max(pts[0][0], back(end0, range));
    const from = from0 + zoom[0] * (end0 - from0), end = from0 + zoom[1] * (end0 - from0);
    const see = pts.filter(p => p[0] >= from && p[0] <= end), years = (end - from) / D / 365.25, whole = (end0 - from0) / D;
    if (!see.length) { box.innerHTML = '<p class="tc-note">No data in this part.</p>'; return whole; }
    const [small, W, H] = size(box), L = 46, R = W - 46, T = 10, B = H - 24;
    const showNormal = normal && years <= 5.1;
    const vs = see.map(p => p[1]); let lo = Math.min(...[1e99]), hi = -1e99; vs.forEach(v => { if (v < lo) lo = v; if (v > hi) hi = v; });
    const band = []; if (showNormal) for (let t = Math.ceil(from / D) * D; t <= end; t += D) { const q = normal[doy(t)]; band.push([t, ...q]); if (zoom[1] - zoom[0] > .995) { lo = Math.min(lo, q[1]); hi = Math.max(hi, q[2]); } }
    const pad = (hi - lo) * .05 || 1; lo -= pad; hi += pad;
    const p10 = 10 ** Math.floor(Math.log10((hi - lo) / 5)), step = [1, 2, 5, 10].map(k => k * p10).find(q => (hi - lo) / q <= 7), dec = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
    const X = t => L + (t - from) / Math.max(D, end - from) * (R - L), Y = v => B - (v - lo) / (hi - lo) * (B - T), f = x => x.toFixed(1), edge = y => Math.max(T, Math.min(B, y));
    const num = (v, n) => (v < 0 && +v.toFixed(n) !== 0 ? "−" : "") + Math.abs(v).toLocaleString("en-GB", { minimumFractionDigits: n, maximumFractionDigits: n });
    let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#f7fafc"/>`;
    if (band.length) g += `<polygon fill="#cfe0ec" points="${band.map(b => f(X(b[0])) + "," + f(edge(Y(b[3])))).concat(band.slice().reverse().map(b => f(X(b[0])) + "," + f(edge(Y(b[2]))))).join(" ")}"/>`;
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) g += `<line class="grid-line" x1="${L}" x2="${R}" y1="${f(Y(v))}" y2="${f(Y(v))}"/><text x="${L - 5}" y="${f(Y(v) + 3.5)}" text-anchor="end">${num(Math.abs(v) < step / 1e6 ? 0 : v, dec)}</text><text x="${R + 5}" y="${f(Y(v) + 3.5)}">${num(Math.abs(v) < step / 1e6 ? 0 : v, dec)}</text>`;
    const zero = unitOf(s).f(0); if (s.zero && lo < zero && hi > zero) g += `<line x1="${L}" x2="${R}" y1="${f(Y(zero))}" y2="${f(Y(zero))}" stroke="#7a5bd0" stroke-dasharray="4 3"/>`;
    // dates along the bottom: months for short periods, years for long ones
    const months = years < 1.6 ? (small ? 2 : 1) : years < 3.6 ? (small ? 6 : 3) : 0, every = months ? 0 : [1, 2, 5, 10, 20].find(k => years / k <= (small ? 7 : 13)) || 25;
    const a = new Date(from); let t = months ? Date.UTC(a.getUTCFullYear(), Math.ceil((a.getUTCMonth() + 1) / months) * months, 1) : Date.UTC(Math.ceil((a.getUTCFullYear() + .001) / every) * every, 0, 1);
    const weeks = end - from < 75 * D; if (weeks) t = Math.ceil(from / D) * D;
    while (t <= end) {
      if (weeks) { const d = new Date(t).getUTCDate(); if ([1, 8, 15, 22].includes(d)) g += `<line class="grid-line" x1="${f(X(t))}" x2="${f(X(t))}" y1="${T}" y2="${B}"/>` + (X(t) < R - 18 && X(t) > L + 18 ? `<text x="${f(X(t))}" y="${H - 7}" text-anchor="middle">${day(t, { year: undefined })}</text>` : ""); t += D; continue; }
      const d = new Date(t), label = months ? (d.getUTCMonth() === 0 || years >= 1.6 ? day(t, { day: undefined, year: d.getUTCMonth() === 0 ? "numeric" : undefined }) : day(t, { day: undefined, year: undefined })) : d.getUTCFullYear();
      g += `<line class="grid-line" x1="${f(X(t))}" x2="${f(X(t))}" y1="${T}" y2="${B}"/>` + (X(t) < R - 14 && X(t) > L + 8 ? `<text x="${f(X(t))}" y="${H - 7}" text-anchor="middle">${label}</text>` : "");
      t = months ? Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + months, 1) : Date.UTC(d.getUTCFullYear() + every, 0, 1);
    }
    if (band.length) g += `<polyline fill="none" stroke="#0e2233" stroke-width="1.3" points="${band.filter(b => Y(b[1]) >= T && Y(b[1]) <= B).map(b => f(X(b[0])) + "," + f(Y(b[1]))).join(" ")}"/>`;
    // the line: broken where data is missing; more points than pixels: only the lowest and highest of each pixel
    const parts = [[]]; see.forEach((p, i) => { if (i && p[0] - see[i - 1][0] > (s.gap || 10) * D) parts.push([]); parts[parts.length - 1].push(p); });
    parts.forEach(q => {
      let show = q;
      if (see.length > 2200) { show = []; for (let i = 0; i < q.length;) { const x = Math.floor(X(q[i][0])); let mn = q[i], mx = q[i]; while (i < q.length && Math.floor(X(q[i][0])) === x) { if (q[i][1] < mn[1]) mn = q[i]; if (q[i][1] > mx[1]) mx = q[i]; i++; } show.push(...(mn === mx ? [mn] : mn[0] < mx[0] ? [mn, mx] : [mx, mn])); } }
      if (show.length > 1) g += `<polyline fill="none" stroke="#f0502d" stroke-width="${years > 12 ? 1.1 : 1.8}" stroke-linejoin="round" points="${show.map(p => f(X(p[0])) + "," + f(Y(p[1]))).join(" ")}"/>`;
      if (s.dots || show.length === 1) g += show.map(p => `<circle cx="${f(X(p[0]))}" cy="${f(Y(p[1]))}" r="2.6" fill="#f0502d"/>`).join("");
    });
    const newest = see[see.length - 1]; if (zoom[1] > .995) g = flag(g, X(newest[0]), Y(newest[1]), R, num(newest[1], s.n));
    const mn = see.reduce((x, p) => p[1] < x[1] ? p : x, see[0]), mx = see.reduce((x, p) => p[1] > x[1] ? p : x, see[0]), last = pts[pts.length - 1];
    const when = p => s.gap === 45 || s.gap === 70 ? day(p[0], { day: undefined }) : day(p[0]), say = p => `${num(p[1], s.n)}${s.unit ? " " + unitOf(s).unit : ""}`;
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${s.place || ""} ${s.name}, ${LABEL[range]}">${g}<g class="tc-point" visibility="hidden"><line y1="${T}" y2="${B}" stroke="#0e2233" stroke-width=".8"/><circle r="4.5" fill="#fff" stroke="#f0502d" stroke-width="2"/></g></svg>
      <p class="tc-read"><b>${when(last)}: ${say(last)}</b></p>
      <p class="tc-note"><i style="background:#f0502d"></i>${s.place ? s.place + ", " : ""}${s.name}${s.about ? ` (${s.about})` : ""}${band.length ? '<i style="background:#0e2233"></i>normal 1991-2020<i class="band" style="background:#cfe0ec"></i>four days in five' : ""}<br>In this period: lowest ${say(mn)} (${when(mn)}), highest ${say(mx)} (${when(mx)}).<br>Source: ${s.source}. Chart: ASIF Charts · <a href="${enc(s.file)}" download>data (CSV)</a></p>`;
    const svg = box.querySelector("svg"), mark = box.querySelector(".tc-point"), out = box.querySelector(".tc-read");
    const at = e => { const r = svg.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * W, t = from + (x - L) / (R - L) * (end - from);
      let i = 0, j = see.length - 1; while (j - i > 1) { const m = (i + j) >> 1; see[m][0] < t ? i = m : j = m; }
      const p = Math.abs(see[i][0] - t) < Math.abs(see[j][0] - t) ? see[i] : see[j];
      mark.setAttribute("visibility", "visible"); mark.firstChild.setAttribute("x1", X(p[0])); mark.firstChild.setAttribute("x2", X(p[0])); mark.lastChild.setAttribute("cx", X(p[0])); mark.lastChild.setAttribute("cy", Y(p[1]));
      const n = showNormal ? p[1] - normal[doy(p[0])][0] : null;
      out.innerHTML = `<b>${when(p)}: ${say(p)}</b>${n == null ? "" : ` · ${n < 0 ? "−" : "+"}${Math.abs(n).toFixed(s.n)} against normal`}`; };
    svg.addEventListener("pointermove", at); svg.addEventListener("pointerdown", at);
    svg.addEventListener("pointerleave", () => { mark.setAttribute("visibility", "hidden"); out.innerHTML = `<b>${when(last)}: ${say(last)}</b>`; });
    return whole;
  };

  // --- compare years: one line for every chosen year
  const COLOURS = ["#d99a00", "#1b6a9f", "#0f9d94", "#7a5bd0", "#c9578f", "#5b9e3a", "#0b3c62", "#8a5a2b", "#7fb2d6", "#7d8f9c"];
  // a year keeps its colour while others come and go: it holds the first free place in the list
  const places = (sel, cur, held) => { Object.keys(held).forEach(y => { if (!sel.includes(+y)) delete held[y]; });
    sel.forEach(y => { if (y !== cur && held[y] == null) { const used = Object.values(held); let i = 0; while (used.includes(i)) i++; held[y] = i; } }); };
  // more than fourteen years at once: no colour of their own, but from light blue (long ago) to dark blue (recent)
  const MANY = 14, shade = { on: false, first: 0, last: 0 }, mix = k => [[143, 190, 215], [19, 41, 61]].reduce((a, b) => `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * k)).join()})`);
  const colourOf = (y, held, cur) => y === cur ? "#f0502d" : shade.on ? mix((y - shade.first) / Math.max(1, shade.last - shade.first)) : COLOURS[held[y] % COLOURS.length];
  // ready-made choices for "Compare with", worked out from the numbers themselves. warm: for temperatures
  const cap = t => t[0].toUpperCase() + t.slice(1);
  const choices = (data, warm) => {
    if (data.choices) return data.choices;
    const { pts } = data, at = new Map(pts.map(p => [Math.round(p[0] / D), p[1]])), get = t => { const k = Math.round(t / D); return at.has(k) ? at.get(k) : at.has(k - 1) ? at.get(k - 1) : at.get(k + 1); };
    const end = pts[pts.length - 1][0], E = new Date(end), cur = E.getUTCFullYear(), by = {}; pts.forEach(p => { const y = new Date(p[0]).getUTCFullYear(); (by[y] = by[y] || []).push(p); });
    const all = Object.keys(by).map(Number), stat = {};
    all.filter(y => y < cur).forEach(y => { const q = by[y]; if (q[0][0] > Date.UTC(y, 0, 12) || q[q.length - 1][0] < Date.UTC(y, 11, 20) || q.some((p, i) => i && p[0] - q[i - 1][0] > 45 * D)) return;   // whole years only
      let lo = Infinity, hi = -Infinity, sum = 0; q.forEach(p => { if (p[1] < lo) lo = p[1]; if (p[1] > hi) hi = p[1]; sum += p[1]; }); stat[y] = { lo, hi, mean: sum / q.length }; });
    const whole = Object.keys(stat).map(Number), top = (f, down) => whole.slice().sort((a, b) => (f(a) - f(b)) * (down ? -1 : 1)).slice(0, 5);
    // the best of every decade: the 1980s, the 1990s and so on, the running decade too
    const each = (f, down) => [...new Set(whole.map(y => Math.floor(y / 10)))].map(d => whole.filter(y => Math.floor(y / 10) === d).reduce((a, b) => (f(b) - f(a)) * (down ? -1 : 1) < 0 ? b : a));
    const day = y => get(Date.UTC(y, E.getUTCMonth(), E.getUTCDate())), dated = all.filter(y => y < cur && day(y) != null).sort((a, b) => (day(a) - day(b)) * (warm ? -1 : 1)).slice(0, 5);
    const far = y => { let s = 0, n = 0; for (let k = 0; k < 60; k++) { const t = new Date(end - k * D), a = get(+t), b = get(Date.UTC(t.getUTCFullYear() - cur + y, t.getUTCMonth(), t.getUTCDate())); if (a != null && b != null) { s += (a - b) ** 2; n++; } } return n < 45 ? Infinity : s / n; };
    const like = all.filter(y => y < cur && isFinite(far(y))).map(y => [far(y), y]).sort((a, b) => a[0] - b[0]).slice(0, 3).map(q => q[1]);
    // when in the year the lowest and the highest value came
    const when = (y, low) => { let b = null; by[y].forEach(p => { if (!b || (low ? p[1] < b[1] : p[1] > b[1])) b = p; }); return b[0] - Date.UTC(y, 0, 1); }, first = (low, late) => top(y => when(y, low), late);
    // every year that broke the record of its time: first is only where the record starts
    const records = (f, down) => { let best = null; return whole.filter(y => { const v = f(y); if (best == null) { best = v; return false; } if (down ? v > best : v < best) { best = v; return true; } return false; }); };
    const other = all.filter(y => y < cur && day(y) != null).sort((a, b) => (day(b) - day(a)) * (warm ? -1 : 1)).slice(0, 5), unlike = all.filter(y => y < cur && isFinite(far(y))).map(y => [far(y), y]).sort((a, b) => b[0] - a[0]).slice(0, 3).map(q => q[1]);
    const S = y => stat[y], G = [], group = (name, ...q) => G.push([name, q.filter(Boolean)]), many = whole.length > 9 && warm !== "plain", dates = all.length > 9 && warm !== "plain", H = warm ? "warmest" : "lowest", C = warm ? "coldest" : "highest";
    if (dates) group("Like this year", ["like", "Most like this year", "The three years that ran closest to this one over the last 60 days", like], ["unlike", "Least like this year", "The three years that were furthest from this one over the last 60 days", unlike], ["date", `${cap(H)} on this date`, `The five earlier years that were ${H} on the date of the newest value`, dated], ["dateh", `${cap(C)} on this date`, `The five earlier years that were ${C} on the date of the newest value`, other]);
    if (many && warm) { group("Warm and cold", ["hot", "Warmest years", "The five years with the highest mean", top(y => S(y).mean, true)], ["cold", "Coldest years", "The five years with the lowest mean", top(y => S(y).mean)], ["rec", "Every new record", "Each of these years was the warmest until then", records(y => S(y).mean, true)]);
      group("Decades", ["dhot", "Warmest per decade", "The warmest year of every decade", each(y => S(y).mean, true)], ["dcold", "Coldest per decade", "The coldest year of every decade", each(y => S(y).mean)]); }
    else if (many) { group("Low", ["min", "Lowest minimums", "The five years with the lowest value of the year", top(y => S(y).lo)], ["max", "Lowest maximums", "The five years with the lowest peak", top(y => S(y).hi)], ["mean", "Lowest averages", "The five years with the lowest mean over the whole year", top(y => S(y).mean)], ["rec", "Every new record low", "Each of these years had the lowest minimum until then", records(y => S(y).lo)]);
      group("High", ["high", "Highest minimums", "The five years with the highest minimum", top(y => S(y).lo, true)], ["highm", "Highest maximums", "The five years with the highest peak", top(y => S(y).hi, true)], ["meanh", "Highest averages", "The five years with the highest mean over the whole year", top(y => S(y).mean, true)]);
      group("Melt and timing", ["melt", "Biggest melt", "The five years that lost most between the peak and the minimum", top(y => S(y).hi - S(y).lo, true)], ["melts", "Smallest melt", "The five years that lost least between the peak and the minimum", top(y => S(y).hi - S(y).lo)], ["emin", "Earliest minimum", "The five years that reached their minimum first", first(true)], ["lmin", "Latest minimum", "The five years that went on melting longest", first(true, true)], ["emax", "Earliest maximum", "The five years that reached their peak first", first(false)], ["lmax", "Latest maximum", "The five years that went on freezing longest", first(false, true)]);
      group("Decades", ["dlow", "Lowest per decade", "The year with the lowest minimum of every decade", each(y => S(y).lo)], ["dhigh", "Highest per decade", "The year with the highest minimum of every decade", each(y => S(y).lo, true)]); }
    const tens = [...new Set(all.map(y => Math.floor(y / 10) * 10))].filter(d => all.filter(y => y >= d && y < d + 10 && y < cur).length > 2);
    if (all.length > 9) { const q = [["tens", "One per decade", "This year and every tenth year before it", [10, 20, 30, 40, 50, 60, 70, 80].map(k => cur - k)], ["fives", "Every fifth year", "This year and every fifth year before it", Array.from({ length: 18 }, (_, i) => cur - 5 * (i + 1))], ...tens.map(d => ["d" + d, `The ${d}s`, `All the years of the ${d}s`, all.filter(y => y >= d && y < d + 10 && y < cur)])], g = G.find(g => g[0] === "Decades"); if (g) g[1].push(...q); else group("Decades", ...q); }
    group("Special years", ["nino", "Big El Niño years", "The years after the start of the strongest El Niños", [1983, 1998, 2016, 2024]], ["nina", "Strong La Niña years", "The years after the start of the strongest La Niñas", [1974, 1976, 1989, 1999, 2000, 2008, 2011]], ["volcano", "After the big volcanoes", "The years after El Chichón (1982) and Pinatubo (1991), when their haze dimmed the Sun", [1983, 1992]]);
    group("Recent", ["last", "The last ten years", "The ten years before this one", Array.from({ length: 10 }, (_, i) => cur - 1 - i)], ["last5", "The last five years", "The five years before this one", Array.from({ length: 5 }, (_, i) => cur - 1 - i)], ["all", "Every year", "From light blue (long ago) to dark blue (recent)", all.filter(y => y < cur)], ["none", "Only this year", "No other year", []]);
    return data.choices = G.flatMap(([g, q]) => q.map(([key, name, tip, years]) => ({ g, key, name, tip, years: years.filter(y => all.includes(y) && y < cur) }))).filter(q => q.years.length || q.key === "none");
  };
  const idx = t => new Date(t).getUTCFullYear() * 365 + doy(t);             // days counted without 29 February, so every year is as long
  const dateOf = i => { const d = new Date(Date.UTC(2001, 0, 1 + ((i % 365) + 365) % 365)); return Date.UTC(Math.floor(i / 365), d.getUTCMonth(), d.getUTCDate()); };
  const drawYears = (box, s, data, sel, range, held, zoom) => {
    const { pts, normal } = data, last = pts[pts.length - 1], cur = new Date(last[0]).getUTCFullYear(), L0 = new Date(last[0]);
    const end = near => Date.UTC(near, L0.getUTCMonth(), L0.getUTCDate()), near = range === "near", jan = range === "jan";
    const start = y => idx(jan ? Date.UTC(y, 0, 1) : near ? end(y) - 60 * D : back(end(y), range)), whole = jan ? 364 : near ? 120 : idx(end(cur)) - start(cur), long = whole > 400;
    const skip = Math.round(zoom[0] * whole), len = Math.max(1, Math.round(zoom[1] * whole) - skip), from = y => start(y) + skip;
    // lined up by date, so that 20 December is 20 December in a leap year too; 29 February is left out
    const lines = sel.map(y => { const a = from(y), q = pts.filter(p => { const d = new Date(p[0]); return !(d.getUTCMonth() === 1 && d.getUTCDate() === 29); }).map(p => [idx(p[0]) - a, p[1]]).filter(p => p[0] >= 0 && p[0] <= len); return { y, pts: q, at: new Map(q) }; }).filter(l => l.pts.length);
    const [small, W, H] = size(box, true), L = 46, R = W - 46, T = 10, B = H - 24, base = from(cur), band = [], when = i => dateOf(base + i);
    let lo = 1e99, hi = -1e99; const fit = v => { if (v < lo) lo = v; if (v > hi) hi = v; };
    lines.forEach(l => l.pts.forEach(p => fit(p[1])));
    if (normal && len < 1850) for (let i = 0; i <= len; i++) { const q = normal[doy(when(i))]; band.push([i, ...q]); if (zoom[1] - zoom[0] > .995) { fit(q[1]); fit(q[2]); } }
    if (hi < lo) { box.innerHTML = '<p class="tc-note">No data for these years in this part.</p>'; return whole; }
    const pad = (hi - lo) * .04 || 1; lo -= pad; hi += pad;
    const p10 = 10 ** Math.floor(Math.log10((hi - lo) / 5)), step = [1, 2, 5, 10].map(k => k * p10).find(q => (hi - lo) / q <= 8), dec = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
    const X = i => L + i / len * (R - L), Y = v => B - (v - lo) / (hi - lo) * (B - T), f = x => x.toFixed(1), edge = y => Math.max(T, Math.min(B, y)), num = (v, n) => (v < 0 && +v.toFixed(n) !== 0 ? "−" : "") + Math.abs(v).toFixed(n);
    let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#f7fafc"/>`;
    if (band.length) g += `<polygon fill="#dbe7f0" points="${band.map(b => f(X(b[0])) + "," + f(edge(Y(b[3])))).concat(band.slice().reverse().map(b => f(X(b[0])) + "," + f(edge(Y(b[2]))))).join(" ")}"/>`;
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) g += `<line class="grid-line" x1="${L}" x2="${R}" y1="${f(Y(v))}" y2="${f(Y(v))}"/><text x="${L - 5}" y="${f(Y(v) + 3.5)}" text-anchor="end">${num(Math.abs(v) < step / 1e6 ? 0 : v, dec)}</text><text x="${R + 5}" y="${f(Y(v) + 3.5)}">${num(Math.abs(v) < step / 1e6 ? 0 : v, dec)}</text>`;
    const months = len < 580 ? 1 : len < 1300 ? 3 : 12, sayAll = !small || len < 150;
    for (let i = 0; i <= len; i++) { const t = new Date(when(i)), m = t.getUTCMonth(); if (len < 75) { if ([1, 8, 15, 22].includes(t.getUTCDate())) g += `<line class="grid-line" x1="${f(X(i))}" x2="${f(X(i))}" y1="${T}" y2="${B}"/>` + (X(i) > R - 18 || X(i) < L + 18 ? "" : `<text x="${f(X(i))}" y="${H - 7}" text-anchor="middle">${day(t, { year: undefined })}</text>`); continue; }
      if (t.getUTCDate() !== 1 || m % months) continue;
      const label = months === 12 ? t.getUTCFullYear() : day(t, { day: undefined, year: long && m === 0 ? "numeric" : undefined });
      g += `<line class="grid-line" x1="${f(X(i))}" x2="${f(X(i))}" y1="${T}" y2="${B}"/>` + (X(i) > R - 16 || (!sayAll && (months === 1 ? m % 2 : months === 3 ? m % 6 : t.getUTCFullYear() % 2)) ? "" : `<text x="${f(X(i))}" y="${H - 7}" text-anchor="${X(i) < L + 8 ? "start" : "middle"}">${label}</text>`); }
    if (band.length) g += `<polyline fill="none" stroke="#5d7389" stroke-width="1.2" stroke-dasharray="5 3" points="${band.filter(b => Y(b[1]) >= T && Y(b[1]) <= B).map(b => f(X(b[0])) + "," + f(Y(b[1]))).join(" ")}"/>`;
    const thin = q => { if (len < 1100) return q;           // more days than pixels: the lowest and highest of each pixel
      const out = []; for (let i = 0; i < q.length;) { const x = Math.floor(X(q[i][0])); let a = q[i], b = q[i]; while (i < q.length && Math.floor(X(q[i][0])) === x) { if (q[i][1] < a[1]) a = q[i]; if (q[i][1] > b[1]) b = q[i]; i++; } out.push(...(a === b ? [a] : a[0] < b[0] ? [a, b] : [b, a])); } return out; };
    lines.sort((a, b) => (a.y === cur) - (b.y === cur)).forEach(l => {
      const parts = [[]]; l.pts.forEach((p, i) => { if (i && p[0] - l.pts[i - 1][0] > (s.gap || 10)) parts.push([]); parts[parts.length - 1].push(p); });
      const again = l.y !== cur && held[l.y] >= COLOURS.length ? ' stroke-dasharray="7 3"' : "";
      parts.forEach(q => { g += `<polyline fill="none" stroke="${colourOf(l.y, held, cur)}" stroke-width="${(l.y === cur ? 2.8 : shade.on ? .9 : 1.6) * (len > 400 ? .7 : 1)}"${shade.on ? "" : again} stroke-linejoin="round" points="${thin(q).map(p => f(X(p[0])) + "," + f(Y(p[1]))).join(" ")}"/>`; });
      const z = l.pts[l.pts.length - 1]; if (l.y === cur && z[0] === idx(last[0]) - base) g = flag(g, X(z[0]), Y(z[1]), R, num(z[1], s.n)); });
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${s.place || ""} ${s.name}, ${sel.join(", ")}">${g}<line class="tc-line" y1="${T}" y2="${B}" stroke="#0e2233" stroke-width=".8" visibility="hidden"/></svg><p class="tc-read tc-values"></p>
      <p class="tc-note">${band.length ? '<i style="background:#5d7389"></i>normal 1991-2020<i class="band" style="background:#dbe7f0"></i>four days in five<br>' : ""}${jan ? "" : near ? "Each line: 60 days before and after " + day(last[0], { year: undefined }) + " of that year. " : `Each line: the ${LABEL[range].replace(/^1 /, "")} up to ${day(last[0], { year: undefined })} of that year${long ? "; the years along the bottom are those of " + cur : ""}. `}${s.place ? s.place + ", " : ""}${s.name}${s.about ? ` (${s.about})` : ""}${s.unit ? ", " + unitOf(s).unit : ""}. Data to ${day(last[0])}. Source: ${s.source}. Chart: ASIF Charts · <a href="${enc(s.file)}" download>data (CSV)</a></p>`;
    const svg = box.querySelector("svg"), mark = box.querySelector(".tc-line"), out = box.querySelector(".tc-read");
    const tell = i => {                                     // the chosen years on this day, highest first
      const v = lines.map(l => { const q = l.at.get(i), a = l.at.get(i - 1), b = l.at.get(i + 1); return q != null ? [l.y, q] : a != null && b != null ? [l.y, (a + b) / 2] : null; }).filter(Boolean).sort((a, b) => b[1] - a[1]);
      const ago = long ? Math.round((whole - skip - i) / 365 * 10) / 10 : 0;
      out.innerHTML = `<b>${day(when(i), { year: undefined })}${long && ago >= .1 ? ", " + ago + " years before the end" : ""}</b> ` + (v.length > MANY ? [["highest", v[0]], ["lowest", v[v.length - 1]], ...v.slice(1, -1).filter(q => q[0] === cur).map(q => ["", q])].map(([w, q]) => `<span>${w} <b${q[0] === cur ? ' style="color:#f0502d"' : ""}>${q[0]}</b> ${num(q[1], s.n)}</span>`) : v).map(q => typeof q === "string" ? q : `<span style="color:${colourOf(q[0], held, cur)}"><b>${q[0]}</b> ${num(q[1], s.n)}</span>`).join(" ") + (normal ? ` <span>normal ${num(normal[doy(when(i))][0], s.n)}</span>` : ""); };
    const rest = Math.max(0, Math.min(len, idx(last[0]) - base)); tell(rest);
    const at = e => { const q = svg.getBoundingClientRect(), i = Math.max(0, Math.min(len, Math.round(((e.clientX - q.left) / q.width * W - L) / (R - L) * len))); mark.setAttribute("visibility", "visible"); mark.setAttribute("x1", X(i)); mark.setAttribute("x2", X(i)); tell(i); };
    svg.addEventListener("pointermove", at); svg.addEventListener("pointerdown", at);
    svg.addEventListener("pointerleave", () => { mark.setAttribute("visibility", "hidden"); tell(rest); });
    return whole;
  };

  // el: an empty element · c: a chart as in CHARTS · name: under which the chosen years are remembered. Also for charts other scripts make (stations.html)
  const start = window.timechart = (el, c, name) => {
    let now = 0, range = c.start, good = [], sel = null, zoom = [0, 1], focus = null, last = "", boom = false; const held = {};
    const store = "tc-years-" + name;           // the chosen years stay in this visitor's own browser, nowhere else
    try { const v = JSON.parse(localStorage.getItem(store)); if (Array.isArray(v) && v.length) sel = v.filter(Number.isInteger); } catch (e) { /* no storage: start with the usual years */ }
    el.classList.add("card");
    el.innerHTML = `<div class="tc-top"><h3>${c.title}</h3>${el.requestFullscreen ? '<button class="tc-full">Full screen</button>' : ""}</div><div class="tc-menu" hidden><label hidden><span>Where</span><select data-m="p"></select></label><label hidden><span>What</span><select data-m="i"></select></label><label><span>Period</span><select data-m="r"></select></label></div><div class="tc-years" hidden></div><div class="tc-box"></div><div class="tc-zoom"></div>`;
    const places_ = c.regions ? Object.keys(c.regions) : [], loaded = {}; let place = places_.includes(el.dataset.region) ? el.dataset.region : places_[0];
    const [regs, names, periods] = el.querySelectorAll(".tc-menu select"), box = el.querySelector(".tc-box"), yearBox = el.querySelector(".tc-years"), zoomBox = el.querySelector(".tc-zoom");
    // zoom: drag over the chart with the mouse, or use the buttons; a zoom in goes to the day last pointed at, else to the newest days
    const setZoom = (a, b) => { const least = Math.min(1, ((good[now].gap || 10) > 25 ? 370 : 10) / whole); let w = Math.min(1, Math.max(least, b - a)); a = Math.max(0, Math.min(1 - w, (a + b) / 2 - w / 2)); zoom = w > .995 ? [0, 1] : [a, a + w]; show(); };
    const after = () => {
      const svg = box.querySelector("svg"), full = zoom[1] - zoom[0] > .995, w = zoom[1] - zoom[0];
      zoomBox.innerHTML = !svg ? "" : `<button data-z="in">+ Zoom in</button><button data-z="out"${full ? " disabled" : ""}>− Zoom out</button><button data-z="left"${zoom[0] <= 0 ? " disabled" : ""} aria-label="Earlier">◀</button><button data-z="right"${zoom[1] >= 1 ? " disabled" : ""} aria-label="Later">▶</button>${full ? "" : '<button data-z="all">Whole period</button>'}<span>${!full ? "Double-click to leave the zoom" : "Drag over a part to see it closer" + (el.requestFullscreen ? `, double-click ${document.fullscreenElement === el ? "to leave full screen" : "for full screen"}` : "")}</span>`;
      if (!svg) return;
      const plot = svg.querySelector("rect"), at = e => { const q = plot.getBoundingClientRect(); return Math.max(0, Math.min(1, (e.clientX - q.left) / q.width)); };
      let from = null, sel2 = null;
      svg.addEventListener("pointerdown", e => { focus = zoom[0] + at(e) * w; if (e.pointerType !== "mouse" || e.button) return; from = at(e); e.preventDefault();
        sel2 = plot.cloneNode(); sel2.setAttribute("fill", "#1b6ca8"); sel2.setAttribute("opacity", ".18"); sel2.setAttribute("width", 0); svg.append(sel2); svg.setPointerCapture(e.pointerId); });
      svg.addEventListener("pointermove", e => { if (from == null) return; const x = at(e), W = +plot.getAttribute("width"); sel2.setAttribute("x", +plot.getAttribute("x") + Math.min(from, x) * W); sel2.setAttribute("width", Math.abs(x - from) * W); });
      const up = e => { if (from == null) return; const x = at(e), a = Math.min(from, x), b = Math.max(from, x); from = null; sel2.remove(); if (e.type === "pointerup" && b - a > .015) setZoom(zoom[0] + a * w, zoom[0] + b * w); };
      svg.addEventListener("pointerup", up); svg.addEventListener("pointercancel", up);
      svg.addEventListener("dblclick", e => { e.preventDefault(); if (full) toggleFull(); else setZoom(0, 1); });       // zoomed in: back to the whole period; otherwise full screen, like the animations
    };
    zoomBox.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; const [a, c] = zoom, w = c - a, z = b.dataset.z;
      if (z === "in") { const m = focus != null && focus >= a && focus <= c ? focus : c - w / 4; setZoom(m - w / 4, m + w / 4); }
      else if (z === "out") setZoom(a - w / 2, c + w / 2); else if (z === "left") setZoom(a - w / 2, c - w / 2); else if (z === "right") setZoom(a + w / 2, c + w / 2);
      else if (z === "all") { focus = null; setZoom(0, 1); }
    });
    function toggleFull() { if (document.fullscreenElement) document.exitFullscreen(); else if (el.requestFullscreen) el.requestFullscreen().catch(() => {}); }
    const fullBtn = el.querySelector(".tc-full"); if (fullBtn) fullBtn.onclick = toggleFull;      // beside the title: people open it large first, and explore then (Freegrass, 26 December 2026)
    document.addEventListener("fullscreenchange", () => { if (fullBtn) fullBtn.textContent = document.fullscreenElement === el ? "Leave full screen" : "Full screen"; if (good.length) show(); });
    let whole = 365;
    const show = () => { paint(); after(); };
    const paint = () => {
      const s = good[now]; if (!s) return;
      names.closest(".tc-menu").hidden = false; names.parentNode.hidden = good.length < 2; regs.parentNode.hidden = places_.length < 2; const opt = (v, on, t) => `<option value="${v}"${on ? " selected" : ""}>${t}</option>`;
      regs.innerHTML = places_.map(q => opt(q, q === place, q)).join("");
      names.innerHTML = good.map((x, i) => opt(i, i === now, x.name)).join("");
      const p = s.data.pts, long = (p[p.length - 1][0] - p[0][0]) / D / 365.25, dense = p.length / long > 40;
      const have = (c.ranges || Object.keys(LABEL).filter(k => k !== "jan" && k !== "near")).filter(r => r === "all" || (r === "3m" ? dense : parseInt(r) < long));
      if (c.years) have.unshift("jan", "near");
      if (range !== "picture" && !have.includes(range)) range = have.includes(c.start) ? c.start : "all";
      periods.innerHTML = have.map(r => opt(r, r === range, LABEL[r])).join("") + (c.picture ? opt("picture", range === "picture", c.picture[0]) : "");
      const byYear = c.years && range !== "picture" && range !== "all" && range !== "30y";     // thirty years or everything: one line has them all
      yearBox.hidden = !byYear;
      if (byYear) {
        const ys = [...new Set(p.map(q => new Date(q[0]).getUTCFullYear()))], cur = ys[ys.length - 1];
        if (!sel) sel = [...new Set([cur, cur - 1, ...c.pick])];
        const on = sel.filter(y => ys.includes(y)); shade.on = on.length > MANY; shade.first = Math.min(...on); shade.last = cur - 1; places(on, cur, held); const same = q => q.length === on.filter(y => y !== cur).length && q.every(y => on.includes(y)) && on.includes(cur); const chip = y => { const k = on.includes(y); return `<button data-y="${y}" aria-pressed="${k}"${k ? ` style="background:${colourOf(y, held, cur)};border-color:${colourOf(y, held, cur)}"` : ""}>${y}</button>`; };
        const list = choices(s.data, "warm" in s ? s.warm : c.warm), mine = list.find(q => q.key === last && same(q.years)) || list.find(q => same(q.years)); last = mine && mine.key;
        yearBox.innerHTML = `<div class="tc-light"><span>Light up</span><button data-go="-1" aria-label="The one before" title="The one before">◀</button><select aria-label="Which years light up">${mine ? "" : '<option value="" selected>My own years</option>'}${[...new Set(list.map(q => q.g))].map(g => `<optgroup label="${g}">${list.filter(q => q.g === g).map(q => opt(q.key, q === mine, q.name)).join("")}</optgroup>`).join("")}</select><button data-go="1" aria-label="The next one" title="The next one">▶</button><button class="tc-dice" data-go="0" title="Any of them">Surprise me</button><p>${mine ? mine.tip : "Click any year to switch it on or off"}</p></div><div class="tc-chips">${ys.slice().reverse().map(chip).join("")}</div>`;
        if (boom) { boom = false; const lit = [...yearBox.querySelectorAll('.tc-chips [aria-pressed="true"]')], gap = Math.min(70, 900 / lit.length); lit.forEach((b, i) => { b.classList.add("boom"); b.style.animationDelay = Math.round(i * gap) + "ms"; }); }
        if (on.length === 1 && on[0] === cur && range !== "jan" && range !== "near") whole = draw(box, s, s.data, range, zoom); else whole = drawYears(box, s, s.data, on, range, held, zoom);
        return;
      }
      if (range === "picture") box.innerHTML = `<img src="${enc(c.picture[1])}" alt="${c.picture[0]}" loading="lazy">`; else whole = draw(box, s, s.data, range, zoom);
    };
    // from another part of the page (sheets.js): these years, in this series
    let want = null; const use = () => { if (!want || !good.length) return; const i = good.findIndex(q => q.name.toLowerCase() === want.name.toLowerCase()); if (i >= 0) now = i; sel = want.years; want = null; last = ""; range = "jan"; zoom = [0, 1]; focus = null; boom = true; show(); };
    el.light = (years, name) => { want = { years, name }; if (place && place !== places_[0]) go(places_[0]); else use(); };
    const keep = () => { try { localStorage.setItem(store, JSON.stringify(sel)); } catch (e) { /* not kept */ } }, year = () => { const p = good[now].data.pts; return new Date(p[p.length - 1][0]).getUTCFullYear(); };
    // the ready-made choices: from the list, one further with the arrows, or any of them. The years light up one after the other (Freegrass, 24 December 2026: "like a christmas tree")
    const light = q => { last = q.key; sel = [year(), ...q.years]; boom = true; keep(); show(); };
    el.addEventListener("click", e => { const b = e.target.closest("button[data-y], button[data-go]"); if (!b) return;
      if (b.dataset.y) { const y = +b.dataset.y; sel = sel.includes(y) ? sel.filter(q => q !== y) : [...sel, y]; keep(); return show(); }
      const list = choices(good[now].data, "warm" in good[now] ? good[now].warm : c.warm), at = list.findIndex(q => q.key === last), step = +b.dataset.go; let n = step ? (at < 0 ? (step > 0 ? 0 : list.length - 1) : (at + step + list.length) % list.length) : at; while (!step && n === at) n = Math.floor(Math.random() * (list.length - 1));
      light(list[n]); const again = el.querySelector(`[data-go="${step}"]`); if (again) again.focus({ preventScroll: true }); });
    yearBox.addEventListener("change", e => { const q = choices(good[now].data, "warm" in good[now] ? good[now].warm : c.warm).find(q => q.key === e.target.value); if (q) light(q); });
    el.querySelector(".tc-menu").addEventListener("change", e => { const v = e.target.value, m = e.target.dataset.m; if (m === "p") return go(v); if (m === "i") { now = +v; if (range === "picture") range = c.start; } else range = v; zoom = [0, 1]; focus = null; show(); });
    // only what has its file; nothing at all: the chart is left out, the pictures around it stay
    const get = list => Promise.all(list.map(s => read(s).then(data => data.pts.length > 1 ? Object.assign(s, { data, place }) : null).catch(() => null))).then(all => all.filter(Boolean));
    const load = () => get(c.regions ? c.regions[place] : c.series).then(all => { good = loaded[place] = all; good.length ? show() : el.remove(); use(); });
    // another region: the same source and period stay chosen where that region has them
    const go = to => { if (to === place) return; const was = good[now] && good[now].name; place = to; box.style.opacity = .4;
      const mine = place; (loaded[mine] ? Promise.resolve(loaded[mine]) : get(c.regions[mine])).then(all => { if (mine !== place) return; box.style.opacity = "";
        if (!all.length) { good = []; box.innerHTML = '<p class="tc-note">These numbers could not be loaded. Try again later.</p>'; return; }
        loaded[mine] = good = all; now = Math.max(0, all.findIndex(s => s.name === was)); zoom = [0, 1]; focus = null; show(); use(); }); };
    if ("IntersectionObserver" in window) { const o = new IntersectionObserver(x => { if (x.some(q => q.isIntersecting)) { o.disconnect(); load(); } }, { rootMargin: "400px" }); o.observe(el); } else load();
    let w = window.innerWidth; window.addEventListener("resize", () => { if (Math.abs(window.innerWidth - w) > 60) { w = window.innerWidth; show(); } });
  };
  document.querySelectorAll(".timechart[data-chart]").forEach(el => { const c = CHARTS[el.dataset.chart]; if (c) start(el, c, el.dataset.chart); });
})();
