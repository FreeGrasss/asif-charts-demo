// How fresh the season charts are, on the front page and on charts.html: a line above them with
// the newest day of the open one and when the charts were made. The day comes from the report of the series (second line), the time
// from "made" in data/arrivals.json: when that day was in our charts for the first time (if it is not known, charts/season_updated.txt). arrivals(): the table of when the institutes bring out new data, from
// data/arrivals.json (scripts/arrivals.py).
window.freshness = (() => {
  const day = d => d.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
  const get = u => fetch(u, { cache: "no-store" }).then(r => r.ok ? r.text() : Promise.reject());
  const ago = m => m < 2 ? "just now" : m < 90 ? `${Math.round(m)} minutes ago` : m < 36 * 60 ? `${Math.round(m / 60)} hours ago` : `${Math.round(m / 1440)} days ago`;
  const made = get("charts/season_updated.txt").then(t => new Date(t.trim().replace(" UTC", "Z").replace(" ", "T"))).catch(() => null);
  const log = get("data/arrivals.json").then(JSON.parse).catch(() => null);
  // the usual moment of a source, from its last 45 days: minutes after the end of the day that the data are about (UTC)
  const usual = a => { const m = a.slice(-45).map(x => (Date.parse(x.out) - Date.parse(x.day)) / 6e4 - 1440).filter(v => v > 0).sort((p, q) => p - q); return m.length ? m[m.length >> 1] : null; };
  const clock = t => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  const short = t => new Date(t).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
  const newest = {};
  const read = url => newest[url] = newest[url] || get(url).then(t => { const m = t.match(/(\d{1,2} [A-Z][a-z]+ \d{4})/), d = m && new Date(m[1] + " UTC"); return d && !isNaN(d) ? d : null; }).catch(() => null);
  return {
    // the head of the open series: which source it is, its newest day, when the charts were made, the next day, and how punctual it is
    line: (el, url, name, source) => Promise.all([read(url), made, log]).then(([d, u, a]) => { if (!el) return; const facts = [], fact = (n, v, s, late) => facts.push(`<div${late ? ' class="late"' : ""}><dt>${n}</dt><dd><b>${v}</b><span>${s}</span></dd></div>`);
      const when = t => { const x = new Date(t), now = new Date(), away = Math.round((new Date(x.toDateString()) - new Date(now.toDateString())) / 864e5); return away === 0 ? "today" : away === -1 ? "yesterday" : away === 1 ? "tomorrow" : "on " + short(t); };
      const src = a && Object.keys(a).find(k => name.startsWith(k)), v = src && a[src], m = v && usual(v), wd = x => new Date(x).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
      if (d) { const e = v && v.find(x => x.day === new Date(d).toISOString().slice(0, 10)); fact("Newest day", wd(d), e ? `came out ${when(e.out)} at ${clock(e.out)}` : "in these charts"); }
      const has = d && v && v.find(x => x.day === new Date(d).toISOString().slice(0, 10)); if (has && has.made) u = new Date(has.made);      // when we had this day for the first time, not when the picture was last drawn again
      if (u && !isNaN(u)) fact("Charts made", `${when(u).replace(/^on /, "").replace(/^./, c => c.toUpperCase())}, ${clock(u)}`, ago((Date.now() - u) / 6e4));
      const f = has && has.fixed, km = q => (q / 1e6).toFixed(3); let note = "";
      if (f && f.length) { const one = f[f.length - 1], old = one[0].slice(0, 4) !== new Date(d).toISOString().slice(0, 4) && Date.parse(has.day) - Date.parse(one[0]) > 60 * 864e5, dm = x => new Date(x).toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" }), what = old ? `${f.length === 1 ? dm(one[0]) : `${f.length} days between ${dm(f[0][0])}${f[0][0].slice(0, 4) === one[0].slice(0, 4) ? "" : " " + f[0][0].slice(0, 4)} and ${dm(one[0])}`} ${one[0].slice(0, 4)}` : f.length === 1 ? `${wd(one[0])}, from ${km(one[1])} to ${km(one[2])} million km²` : `${f.length} days, the last one ${wd(one[0])}`; note = `Corrected by ${src}: ${what}. `;
        if (has.fixed_at && Date.parse(has.fixed_at) - Date.parse(has.made) > 6e5) fact("Updated", `${when(has.fixed_at).replace(/^on /, "").replace(/^./, c => c.toUpperCase())}, ${clock(has.fixed_at)}`, `${src} corrected ${f.length === 1 ? "a day" : f.length + " days"}`); }
      if (d && m) { const next = +d + 864e5, due = next + 864e5 + m * 6e4, late = Date.now() - due > 3 * 36e5; fact("Next day", wd(next), late ? `is late: usually out around ${clock(due)}` : `expected ${when(due)} around ${clock(due)}`, late);
        const l = v.slice(-45), n = l.filter(x => (Date.parse(x.out) - Date.parse(x.day)) / 6e4 - 1440 > m + 60).length; fact("On time?", l.length < 7 ? "Not known yet" : n ? `${l.length - n} of ${l.length} days` : "Always", l.length < 7 ? `we watch ${src} since ${short(v[0].out).replace(/^\w+,? /, "")}` : n ? `${n} more than an hour late` : `the last ${l.length} days`); }
      el.innerHTML = `<div class="fresh-name"><h3>${name}</h3><p>${source || ""}</p></div><dl>${facts.join("")}</dl><p class="fresh-foot">${note}Times are in your own time zone. <a href="charts.html#arrivals">When does new data come out?</a></p>`; }),
    arrivals: el => log.then(a => { if (!a || !el) return;
      const rows = Object.entries(a).map(([k, v]) => { const m = usual(v), last = v[v.length - 1], day = Date.parse(last.day), v45 = v.slice(-45), late = v45.filter(x => (Date.parse(x.out) - Date.parse(x.day)) / 6e4 - 1440 > m + 60);
        return `<tr class="pick" data-k="${k}" tabindex="0" title="Click for the last days"><td><b>${k}</b></td><td>around ${clock(day + 864e5 + m * 6e4)}</td><td>${short(day)}</td><td>${short(last.out)}, ${clock(last.out)}</td><td>${v45.length < 7 ? `watched since ${short(v[0].out)}` : `${late.length} of the last ${v45.length} days`}</td></tr>`; });
      el.innerHTML = `<table class="data"><thead><tr><th>Source</th><th>Usually out</th><th>Newest day</th><th>Came out</th><th>More than an hour late</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
      openRows(el.querySelector("table"), r => { const v = a[r.dataset.k], m = usual(v); return `<ul>${v.slice(-30).reverse().map(x => { const w = (Date.parse(x.out) - Date.parse(x.day)) / 6e4 - 1440 - m; return `<li><b>${short(x.day)}</b> came out ${short(x.out)}, ${clock(x.out)}${w > 60 ? ` <span class="late">${w > 1440 ? Math.round(w / 1440) + " days" : Math.round(w / 60) + " hours"} later than usual</span>` : ""}</li>`; }).join("")}</ul>`; }); })
  };
})();
