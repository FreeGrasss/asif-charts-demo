// Downloads of the station records: NOAA's long daily record (charts/stations/full/<code>.csv) with the newest days,
// worked out from the hourly reports (charts/stations/daily.csv), added at the end. Used by data.html and stations.html.
window.stationData = (() => {
  const DIR = "charts/stations/", text = f => fetch(DIR + f, { cache: "no-store" }).then(r => { if (!r.ok) throw new Error(f); return r.text(); });
  const HEAD = "date,min_C,max_C,mean_C,precipitation_mm,snow_depth_cm,source";
  let newest = null;
  const own = () => newest = newest || text("daily.csv").then(t => {
    const by = {}; t.trim().split("\n").slice(1).forEach(l => { const [id, day, mean, from] = l.trim().split(","); (by[id] = by[id] || []).push([day, mean, from || "hourly reports"]); }); return by; }).catch(e => { newest = null; throw e; });
  // the lines of one station, oldest first; a day that has a mean in NOAA's record keeps that one
  const lines = s => Promise.all([s.file === null ? "" : text("full/" + s.icao + ".csv"), own()]).then(([full, extra]) => {
    const old = full.trim().split("\n").slice(1).map(l => l.trim()), has = new Set(old.filter(l => l.split(",")[3] !== "").map(l => l.slice(0, 10)));
    const add = (extra[s.icao] || []).filter(x => !has.has(x[0])), late = new Set(add.map(x => x[0]));
    return old.filter(l => !late.has(l.slice(0, 10))).concat(add.map(([day, mean, from]) => {
      const o = old.find(l => l.startsWith(day)), p = o ? o.split(",") : ["", "", "", "", "", ""];
      return [day, p[1], p[2], mean, p[4], p[5], o ? p[6] + "; mean: " + from : from].join(","); })).sort(); });
  const save = (name, csv) => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" })); a.download = name;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); };
  const plain = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ø/g, "o").replace(/[^A-Za-z]+/g, "_").replace(/^_|_$/g, "");
  const busy = (button, work) => { const was = button.textContent; button.disabled = true; button.textContent = "Getting the data…";
    return work().then(() => { button.textContent = was; }).catch(e => { console.error(e); button.textContent = "That did not work, try again"; }).finally(() => { button.disabled = false; }); };
  return {
    text: s => lines(s).then(l => HEAD + "\n" + l.join("\n")),
    one: (button, s) => busy(button, () => lines(s).then(l => save(plain(s.name) + "_daily.csv", HEAD + "\n" + l.join("\n") + "\n"))),
    all: (button, list) => busy(button, async () => {
      const out = ["station,code,latitude,longitude," + HEAD];
      for (const s of list) for (const l of await lines(s)) out.push(`"${s.name}",${s.icao},${s.lat},${s.lon},${l}`);
      save("ASIF_weather_stations_daily.csv", out.join("\n") + "\n"); }),
  };
})();
