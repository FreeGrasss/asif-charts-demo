// How fresh the season charts are, on the front page and on charts.html: the newest day of every series on its tab, and a line with
// the newest day of the open one and when the charts were made. The day comes from the report of the series (second line), the time
// from charts/season_updated.txt, which every update writes. arrivals(): the table of when the institutes bring out new data, from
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
    tab: (button, url) => read(url).then(d => { if (d) button.insertAdjacentHTML("beforeend", `<small>${d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" })}</small>`); }),
    line: (el, url, name) => Promise.all([read(url), made, log]).then(([d, u, a]) => { if (!el) return; const out = [];
      if (d) out.push(`Newest data: <b>${day(d)}</b>`);
      if (u && !isNaN(u)) { const m = (Date.now() - u) / 6e4, same = u.toDateString() === new Date().toDateString(); out.push(`charts made ${same ? "today" : "on " + u.toLocaleDateString("en-GB", { day: "numeric", month: "long" })} at ${u.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })} your time, ${ago(m)}`); }
      const src = a && Object.keys(a).find(k => name.startsWith(k)), m = src && usual(a[src]);
      if (d && m) { const next = +d + 864e5, due = next + 864e5 + m * 6e4, late = Date.now() - due > 3 * 36e5, what = new Date(next).toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" });
        out.push(late ? `<b class="late">${what} is not here yet</b>, it usually comes out around ${clock(due)}` : `${what} is expected ${new Date(due).toDateString() === new Date().toDateString() ? "today" : "tomorrow"} around ${clock(due)}`); }
      el.innerHTML = out.join(" · ") + ` · <a href="charts.html#arrivals">When does new data come out?</a>`; }),
    arrivals: el => log.then(a => { if (!a || !el) return;
      const rows = Object.entries(a).map(([k, v]) => { const m = usual(v), last = v[v.length - 1], day = Date.parse(last.day), v45 = v.slice(-45), late = v45.filter(x => (Date.parse(x.out) - Date.parse(x.day)) / 6e4 - 1440 > m + 60);
        return `<tr class="open" data-k="${k}"><td><b>${k}</b></td><td>around ${clock(day + 864e5 + m * 6e4)}</td><td>${short(day)}</td><td>${short(last.out)}, ${clock(last.out)}</td><td>${v45.length < 7 ? `watched since ${short(v[0].out)}` : `${late.length} of the last ${v45.length} days`}</td></tr>
          <tr class="more" hidden><td colspan="5"><ul>${v.slice(-30).reverse().map(x => { const w = (Date.parse(x.out) - Date.parse(x.day)) / 6e4 - 1440 - m; return `<li><b>${short(x.day)}</b> came out ${short(x.out)}, ${clock(x.out)}${w > 60 ? ` <span class="late">${w > 1440 ? Math.round(w / 1440) + " days" : Math.round(w / 60) + " hours"} later than usual</span>` : ""}</li>`; }).join("")}</ul></td></tr>`; });
      el.innerHTML = `<table class="data"><thead><tr><th>Source</th><th>Usually out</th><th>Newest day</th><th>Came out</th><th>More than an hour late</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
      el.querySelectorAll("tr.open").forEach(r => r.onclick = () => { r.nextElementSibling.hidden = !r.nextElementSibling.hidden; }); })
  };
})();
