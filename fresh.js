// How fresh the season charts are, on the front page and on charts.html: the newest day of every series on its tab, and a line with
// the newest day of the open one and when the charts were made. The day comes from the report of the series (second line), the time
// from charts/updated.txt, which every update writes.
window.freshness = (() => {
  const day = d => d.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
  const get = u => fetch(u, { cache: "no-store" }).then(r => r.ok ? r.text() : Promise.reject());
  const ago = m => m < 2 ? "just now" : m < 90 ? `${Math.round(m)} minutes ago` : m < 36 * 60 ? `${Math.round(m / 60)} hours ago` : `${Math.round(m / 1440)} days ago`;
  const made = get("charts/updated.txt").then(t => new Date(t.trim().replace(" UTC", "Z").replace(" ", "T"))).catch(() => null);
  const newest = {};
  const read = url => newest[url] = newest[url] || get(url).then(t => { const m = t.match(/(\d{1,2} [A-Z][a-z]+ \d{4})/), d = m && new Date(m[1] + " UTC"); return d && !isNaN(d) ? d : null; }).catch(() => null);
  return {
    tab: (button, url) => read(url).then(d => { if (d) button.insertAdjacentHTML("beforeend", `<small>${d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" })}</small>`); }),
    line: (el, url) => Promise.all([read(url), made]).then(([d, u]) => { if (!el) return; const out = [];
      if (d) out.push(`Newest data: <b>${day(d)}</b>`);
      if (u && !isNaN(u)) { const m = (Date.now() - u) / 6e4, same = u.toDateString() === new Date().toDateString(); out.push(`charts made ${same ? "today" : "on " + u.toLocaleDateString("en-GB", { day: "numeric", month: "long" })} at ${u.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })} your time, ${ago(m)}`); }
      el.innerHTML = out.join(" · "); })
  };
})();
