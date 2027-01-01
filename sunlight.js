// Extra sunlight per sea (regional.html): from charts/sunlight/sunlight.json (scripts/sunlight.py, which explains the sum).
// A line per sea for the chosen year; under it a table, where a click opens every year of that sea.
(() => {
  const box = document.getElementById("sunlight"); if (!box) return;
  fetch("charts/sunlight/sunlight.json", { cache: "no-store" }).then(r => { if (!r.ok) throw new Error("sunlight"); return r.json(); }).then(d => {
    const years = Object.keys(d.seas[0].sum).map(Number).sort((a, b) => b - a), sign = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(Math.round(v)).toLocaleString("en-GB"), first = Date.UTC(2001, 2, 20); let year = d.year, only = null, more = false;
    const chart = () => {
      const phone = innerWidth < 700, W = phone ? 400 : 900, H = phone ? 380 : 440, L = 42, R = W - (phone ? 112 : 176), T = 10, B = H - 26, lines = d.seas.map(s => ({ s, v: s.sum[year] || [] })), all = lines.flatMap(l => l.v), lo = Math.min(-20, ...all), hi = Math.max(20, ...all), step = [25, 50, 100, 200].find(q => (hi - lo) / q <= 9) || 400;
      const y0 = Math.floor(lo / step) * step, y1 = Math.ceil(hi / step) * step, x = i => L + i * d.step / (d.days - 1) * (R - L), y = v => B - (v - y0) / (y1 - y0) * (B - T); let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#f7fafc"/>`;
      for (let v = y0; v <= y1; v += step) g += `<line x1="${L}" x2="${R}" y1="${y(v)}" y2="${y(v)}" stroke="${v ? "#c0d2df" : "#0e2233"}"${v ? ' stroke-dasharray="3 4" opacity=".7"' : ' stroke-width="1.5"'}/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v ? sign(v) : 0}</text>`;
      for (let m = 3; m < 9; m++) { const i = (Date.UTC(2001, m, 1) - first) / 864e5 / d.step; g += `<line x1="${x(i)}" x2="${x(i)}" y1="${T}" y2="${B}" stroke="#c0d2df" stroke-dasharray="3 4" opacity=".6"/><text x="${x(i)}" y="${H - 8}" text-anchor="middle">${new Date(Date.UTC(2001, m, 1)).toLocaleDateString("en-GB", { month: "short", timeZone: "UTC" })}</text>`; }
      const ends = lines.filter(l => l.v.length).map(l => ({ s: l.s, v: l.v[l.v.length - 1], y: y(l.v[l.v.length - 1]) })).sort((a, b) => a.y - b.y), gap = phone ? 16 : 17;
      for (let r = 0; r < 200; r++) for (let i = 1; i < ends.length; i++) { const n = gap - (ends[i].y - ends[i - 1].y); if (n > .1) { ends[i].y += n / 2; ends[i - 1].y -= n / 2; } }
      const under = Math.max(0, ends[ends.length - 1].y - (H - 6)); ends.forEach(e => e.y -= under);
      const faint = s => only && only !== s.name ? ' opacity=".18"' : "";
      g += lines.map(l => `<path fill="none" stroke="${l.s.colour}" stroke-width="${only === l.s.name ? 4 : 2.4}"${faint(l.s)} d="${l.v.map((v, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1)).join("")}"/>`).join("");
      g += ends.map(e => `<text class="end" data-sea="${e.s.name}" x="${R + 6}" y="${e.y + 4}" style="fill:${e.s.colour};cursor:pointer"${faint(e.s)}>${phone ? e.s.name.replace("Canadian Archipelago", "Can. Arch.").replace("East Siberian Sea", "E. Siberian").replace(/ Sea$|^Sea of /, "") : e.s.name}${phone ? "" : " " + sign(e.s.end[year])}</text>`).join("");
      return `<svg class="df-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Extra sunlight per sea in ${year}">${g}</svg>`; };
    const show = () => {
      const rows = d.seas.map((s, i) => { const v = s.end[year], list = Object.values(s.end), rank = list.filter(q => q > v).length + 1; return { s, i, v, rank, of: list.length }; }).sort((a, b) => b.v - a.v), total = d.total[year], place = Object.values(d.total).filter(v => v > total).length + 1;
      box.innerHTML = `<div class="tabs">${years.filter(y => more || y >= d.year - 6 || [2016, 2012, 2007].includes(y) || y === year).map(y => `<button class="tab" data-y="${y}" aria-selected="${y === year}">${y}</button>`).join("")}${more ? "" : `<button class="tab" data-more>All years</button>`}</div>
        <div class="card"><div class="sun-chart">${chart()}</div>
          <p class="feed-src">Extra sun taken in since 20 March, in megajoules per square metre of sea. Zero is the mean of ${d.base[0]}-${d.base[1]}. Point at a name to see one sea.</p>
          <p class="df-lead"><b>All seas together in ${year}: ${sign(total)} exajoules</b>, number ${place} of the ${Object.keys(d.total).length} years since 1979. ${total > 0 ? "That is" : "That is a shortage of"} about ${(Math.abs(total) / 620).toFixed(1)} times the energy that the whole world uses in a year.</p>
          <div class="table-wrap"><table class="data plain"><thead><tr><th>Sea</th><th class="num">Extra sun<span class="sub">MJ per m²</span></th><th class="num">Could melt<span class="sub">metres of ice</span></th><th class="num">Place<span class="sub">1 is the most sun</span></th></tr></thead><tbody>${rows.map(r => `<tr class="pick" data-i="${r.i}" tabindex="0" title="Click for every year"><td><i class="sun-dot" style="background:${r.s.colour}"></i><b>${r.s.name}</b></td><td class="num">${sign(r.v)}</td><td class="num">${r.v > 0 ? (r.v * d.melt).toFixed(1) : "–"}</td><td class="num">${r.rank} <span class="sub">of ${r.of}</span></td></tr>`).join("")}</tbody></table></div>
          <div class="cta-buttons"><a class="btn ghost" href="charts/sunlight/Extra%20sunlight.png" target="_blank">${d.year} as a picture, for the forum</a></div></div>`;
      openRows(box.querySelector("table"), r => { const s = d.seas[r.dataset.i], p = Object.entries(s.end).map(([y, v]) => [+y, v]), top = [...p].sort((a, b) => b[1] - a[1]), m = (a, b) => { const q = p.filter(z => z[0] >= a && z[0] <= b); return q.reduce((t, z) => t + z[1], 0) / q.length; };
        return `<p class="df-lead"><b>${s.name}, every summer since ${p[0][0]}.</b> Most extra sun: ${top.slice(0, 3).map(q => `${q[0]} (${sign(q[1])})`).join(", ")}. On average ${sign(m(1980, 1989))} in the 1980s and ${sign(m(2020, d.year))} since 2020.</p>${yearChart([{ name: "", points: p.map(q => [q[0], Math.round(q[1])]), colour: "#0e2233" }], { unit: "MJ per m²", zero: 1, now: year, label: s.name + ", extra sun every year" })}<p class="note">Red: ${year}. Up to 22 September.</p>`; }); };
    box.addEventListener("click", e => { if (e.target.closest("[data-more]")) { more = true; return show(); } const b = e.target.closest("[data-y]"); if (b) { year = +b.dataset.y; only = null; show(); } });
    const point = n => { if (n === only) return; only = n; box.querySelector(".sun-chart").innerHTML = chart(); };
    box.addEventListener("pointermove", e => { const t = e.target.closest(".sun-chart [data-sea]"); if (t) point(t.dataset.sea); else if (only && !e.target.closest(".sun-chart text")) point(null); });
    show();
  }).catch(e => { console.error(e); box.innerHTML = '<p class="intro">This chart is being made. Check back soon.</p>'; });
})();
