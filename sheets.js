// The two data sheets of Gerontocrat as live tables: "Where does it stand?" (one date in every year) and "Where will it end?"
// (this year's ice, followed by what every earlier year still did after the same date). Worked out in the page from the daily CSV files.
// iceSheet(box, { file, label, name, word, unit5, pictures: [ranking, projection] }) · name: the name of the series in timechart.js, for "Light up"
(() => {
  const D = 864e5, M = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], F = "#f0502d", INK = "#0e2233", BLUE = "#2f7fb3", GOLD = "#d99a00", files = {};
  const day = (y, m, d) => Math.round(Date.UTC(y, m, d) / D), parts = n => { const t = new Date(n * D); return [t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate()]; }, iso = n => new Date(n * D).toISOString().slice(0, 10);
  const long = n => { const [y, m, d] = parts(n); return `${d} ${M[m]} ${y}`; }, short = n => { const [, m, d] = parts(n); return `${d} ${M[m].slice(0, 3)}`; }, md = n => { const [, m, d] = parts(n); return `${d} ${M[m]}`; };
  const num = (v, n = 2) => v.toFixed(n), sign = (v, n = 2) => { const t = Math.abs(v).toFixed(n); return (+t === 0 ? "" : v > 0 ? "+" : "−") + t; }, nth = n => n + (n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th"), mean = a => a.reduce((s, v) => s + v, 0) / a.length;
  const read = file => files[file] = files[file] || fetch("charts/" + file, { cache: "no-cache" }).then(r => r.ok ? r.text() : Promise.reject(new Error(file))).then(t => {
    const v = new Map(); let last = null, first = null;
    for (const l of t.trim().split("\n").slice(1)) { const [a, b] = l.split(","), n = Math.round(Date.parse(a) / D), q = parseFloat(b) / 1e6; if (!(q > 0) || isNaN(n)) continue;
      if (last != null && n - last > 1 && n - last <= 4) { const p = v.get(last); for (let i = last + 1; i < n; i++) v.set(i, p + (q - p) * (i - last) / (n - last)); }       // until 1987 there was a map every second day
      v.set(n, q); last = n; if (first == null) first = n; }
    return { v, first, last };
  });
  // the same date in another year (29 February: the 28th)
  const same = (n, y) => { const [, m, d] = parts(n); return day(y, m, m === 1 && d === 29 && new Date(Date.UTC(y, 1, 29)).getUTCMonth() !== 1 ? 28 : d); };
  // the season a date belongs to: from October to February the ice goes to its maximum in March, from March to September to its minimum in September
  const season = n => { const [y, m] = parts(n), up = m >= 9 || m < 2, s = m >= 9 ? y + 1 : y; return { up, s, back: m >= 9 ? 1 : 0, end: t => up ? day(t, 3, 30) : day(t, 9, 31), from: t => up ? day(t, 1, 1) : day(t, 7, 1), start: t => up ? day(t - 1, 8, 1) : day(t, 1, 1), what: up ? "maximum" : "minimum", name: t => up ? `${t - 1}-${String(t).slice(2)}` : String(t) }; };
  const best = (v, a, b, up) => { let r = null, k = 0; for (let i = a; i <= b; i++) { const q = v.get(i); if (q == null) continue; k++; if (!r || (up ? q > r[1] : q < r[1])) r = [i, q]; } return r && k > (b - a) * .8 ? r : null; };

  window.iceSheet = (box, o) => {
    let data, at, view = "now", all = false, sort = ["rank", 1], span = 10, pace = 100;
    box.className = "card sheet"; box.innerHTML = '<p class="tc-note">Loading…</p>';
    const go = n => { at = Math.max(data.first + 370, Math.min(data.last, n)); while (!data.v.has(at) && at > data.first) at--; pace = 100; draw(); };
    const lightUp = years => { const t = document.querySelector('.timechart[data-chart="extent"]'); if (t && t.light) { t.light(years, o.name); t.scrollIntoView({ behavior: "smooth", block: "start" }); } };

    // ---- one date in every year
    const standing = () => {
      const v = data.v, x = v.get(at), Y = parts(at)[0], s = season(at), y0 = parts(data.first)[0], rows = [];
      for (let y = y0; y <= Y; y++) { const n = same(at, y), q = v.get(n); if (q == null) continue; const w = v.get(n - 7), t = y + s.back, e = y < Y ? best(v, s.from(t), Math.min(s.end(t), at - 1), s.up) : null;
        let pass = null; if (y < Y) for (let k = 1; k < 120 && pass == null; k++) for (const g of [-k, k]) { const a = v.get(n + g); if (a != null && (q > x ? a <= x : a >= x)) { pass = g; break; } }       // how many days earlier or later that year had as much ice as now
        rows.push({ y, n, q, diff: x - q, week: w == null ? null : q - w, pass: Math.abs(x - q) < .0005 && y < Y ? 0 : pass, end: e }); }
      rows.forEach(r => r.rank = 1 + rows.filter(q => q.q < r.q - 1e-9).length); return { x, Y, s, rows };
    };
    const COL = [["rank", "Rank", "1 = lowest"], ["y", "Year", ""], ["q", "On this date", "million km²"], ["diff", "", "million km²"], ["pass", "", ""], ["week", "Last 7 days", "million km²"], ["end", "", ""]];
    const passed = r => r.pass == null ? "" : r.pass === 0 ? "the same day" : `${Math.abs(r.pass)} day${Math.abs(r.pass) > 1 ? "s" : ""} ${r.pass < 0 ? "earlier" : "later"}`;
    const nowView = () => {
      const { x, Y, s, rows } = standing(), me = rows.find(r => r.y === Y), tied = rows.filter(r => r.y !== Y && Math.abs(r.q - x) < 1e-9).map(r => r.y), high = 1 + rows.filter(q => q.q > x + 1e-9).length, top = Math.max(.01, ...rows.map(r => Math.abs(r.diff)));
      const val = (r, k) => k === "end" ? r.end ? r.end[1] : null : r[k]; const list = rows.slice().sort((a, b) => { const p = val(a, sort[0]), q = val(b, sort[0]); return p == null ? 1 : q == null ? -1 : (p - q) * sort[1] || b.y - a.y; });
      const shown = all ? list : list.slice(0, 12), extra = !all && !shown.includes(me);
      const row = r => `<tr class="pick${r.y === Y ? " now" : ""}" data-y="${r.y}" tabindex="0" aria-expanded="false"><td class="num">${r.rank}</td><td>${r.y}</td><td class="num">${num(r.q)}</td><td class="sh-bar">${r.y === Y ? "" : `<b>${sign(r.diff)}</b><i style="--w:${(Math.abs(r.diff) / top).toFixed(3)}" class="${r.diff < 0 ? "less" : "more"}"></i>`}</td><td>${passed(r)}</td><td class="num">${r.week == null ? "" : sign(r.week)}</td><td class="num">${r.end ? `${num(r.end[1])} <span class="sh-d">${short(r.end[0])}</span>` : ""}</td></tr>`;
      const av = []; for (let d = 1980; d <= Y; d += 10) { const g = rows.filter(r => r.y >= d && r.y < d + 10 && r.y < Y); if (g.length > 2) av.push([d + 9 < Y ? `The ${d}s${g.length < 10 ? ` (${g.length} years)` : ""}` : `${g[0].y} to ${g[g.length - 1].y}`, mean(g.map(r => r.q))]); }
      const place = me.rank === 1 ? "the lowest" : high === 1 ? "the highest" : me.rank <= rows.length / 2 ? `the ${nth(me.rank)} lowest` : `the ${nth(high)} highest`;
      return `<p class="sh-say">On ${long(at)} ${o.label} stood at <b>${num(x)}</b> million km²: <b>${place}</b> of ${rows.length} years for the date${tied.length ? `, together with ${tied.join(" and ")}` : ""}.</p>
        <div class="table-wrap"><table class="data sh-now"><thead><tr>${COL.map(([k, t, u]) => `<th data-k="${k}"${/rank|q|week|end/.test(k) ? ' class="num"' : ""}${sort[0] === k ? ` aria-sort="${sort[1] > 0 ? "ascending" : "descending"}"` : ""}>${k === "end" ? `The ${s.what} after it` : k === "diff" ? `${Y} against that year` : k === "pass" ? `As much as in ${Y}` : t}${sort[0] === k ? (sort[1] > 0 ? " ▲" : " ▼") : ""}${u ? `<span class="sub">${u}</span>` : ""}</th>`).join("")}</tr></thead>
        <tbody>${shown.map(row).join("")}${extra ? row(me) : ""}</tbody>
        <tbody class="sh-av">${av.map(([t, q]) => `<tr><td></td><td>${t}</td><td class="num">${num(q)}</td><td class="sh-bar"><b>${sign(x - q)}</b><i style="--w:${Math.min(1, Math.abs(x - q) / top).toFixed(3)}" class="${x < q ? "less" : "more"}"></i></td><td colspan="3">average</td></tr>`).join("")}</tbody></table></div>
        ${list.length > 12 ? `<p class="sh-foot"><button class="linkbtn" data-a="all">${all ? "Show fewer years" : `Show all ${list.length} years`}</button></p>` : ""}`;
    };
    // a year opens: its line against the line of now, two months back and five months on
    const more = tr => { const y = +tr.dataset.y, { x, Y, s } = standing(), v = data.v, n = same(at, y), q = v.get(n), a = -60, b = y === Y ? 0 : 150;
      const lines = [{ from: n, c: BLUE, w: 2.4, t: String(y) }, { from: at, c: F, w: 3, t: String(Y) }]; if (y === Y) lines.shift();
      const say = y === Y ? `This is the year of the date you chose.` : `On ${md(n)} ${y} there was ${Math.abs(x - q) < .005 ? "just as much ice" : `${num(Math.abs(x - q))} million km² ${x < q ? "more" : "less"} ice than on ${long(at)}`}.`;
      return `<p>${say}</p>${chart(lines.map(l => ({ ...l, pts: seq(l.from, a, l.c === F ? Math.min(b, data.last - at) : b) })), a, y === Y ? Math.min(150, data.last - at) : b, [])}<p><button class="sh-btn" data-a="light" data-y="${y}">Light up ${y} in the big chart</button></p>`; };
    const seq = (from, a, b) => { const r = []; for (let i = a; i <= b; i++) { const q = data.v.get(from + i); if (q != null) r.push([i, q]); } return r; };

    // ---- where will it end? The change of every earlier year after this date, added to the ice of now
    const ending = () => {
      const v = data.v, x = v.get(at), s = season(at), T = s.s, past = [], ends = [];
      for (let t = parts(data.first)[0]; t < T; t++) { const e = best(v, s.from(t), s.end(t), s.up); if (e) ends.push({ t, n: e[0], q: e[1] }); }
      const own = best(v, s.from(T) > at ? at : s.from(T), at, s.up), far = own ? own[1] : x;       // the end may already be behind us
      for (const e of ends) { const n = same(at, e.t - s.back), q = v.get(n), r = best(v, n, s.end(e.t), s.up); if (q == null || !r) continue; const to = x + r[1] - q; past.push({ t: e.t, n, base: q, gain: r[1] - q, day: r[0] - n, to: s.up ? Math.max(far, to) : Math.min(far, to), real: e }); }
      const truth = data.last >= s.end(T) ? best(v, s.from(T), s.end(T), s.up) : null;
      const rank = q => 1 + ends.filter(e => e.q < q - 1e-9).length; return { x, s, T, past, ends, truth, rank, own, far };
    };
    const endView = () => {
      const { x, s, T, past, ends, truth, rank, own, far } = ending(), use = span ? past.slice(-span) : past; if (use.length < 3) return "<p>There are not enough years before this date.</p>";
      const cut = q => s.up ? Math.max(far, q) : Math.min(far, q), avg = mean(use.map(r => r.gain)), to = cut(x + avg * pace / 100), lo = Math.min(...use.map(r => r.to)), hi = Math.max(...use.map(r => r.to)), low = ends.reduce((a, b) => b.q < a.q ? b : a), n1 = use.filter(r => rank(r.to) === 1).length, mid = Math.round(mean(use.map(r => r.day))), up = s.up;
      const place = q => rank(q) === 1 ? `the lowest since ${ends[0].t}` : `${nth(rank(q))} lowest`, few = innerWidth < 700;
      const lines = use.map(r => { const p = seq(r.n, 0, r.day).map(([i, q]) => [i, x + q - r.base]); return { pts: p, c: BLUE, w: 1.4, o: .5, dot: 1, t: `Like ${s.name(r.t)}: ${num(r.to)}` }; });
      const path = []; for (let i = 0; i <= mid; i++) { const g = use.map(r => { const k = Math.round(i / (mid || 1) * r.day), q = data.v.get(r.n + k); return q == null ? null : q - r.base; }).filter(q => q != null); if (g.length) path.push([i, x + mean(g) * pace / 100]); }
      lines.push({ pts: path, c: GOLD, w: 3, dot: 1, t: `${pace === 100 ? "The average" : pace + "% of the average"}: ${num(to)}` });
      lines.push({ pts: seq(at, -50, 0), c: F, w: 3, t: s.name(T) }); if (truth) lines.push({ pts: seq(at, 0, truth[0] - at), c: F, w: 2.4, dash: "5 4", dot: 1, t: `What really happened: ${num(truth[1])}` });
      const lim = Math.max(...use.map(r => r.day), truth ? truth[0] - at : 0, 10) + 6;
      const verb = up ? "gained" : "lost", list = use.slice().sort((a, b) => a.to - b.to);
      return `<p class="sh-say">${avg === 0 ? "" : `If the ice does what it did in the ${span && use.length === span ? `last ${span}` : use.length} ${up ? "winters" : "summers"} after ${md(at)}, the ${s.what} of ${T} ${hi - lo < .005 ? `stays at <b>${num(far)}</b> million km², reached on ${md(own[0])}. ` : `ends at <b>${num(cut(x + avg))}</b> million km², somewhere between ${num(lo)} and ${num(hi)}. `}`}In <b>${n1 === use.length ? "all" : n1 || "none"} of the ${use.length}</b> cases that is the lowest ${s.what} since ${ends[0].t} (so far ${num(low.q)}, in ${low.t}).${truth ? ` <b>What really happened: ${num(truth[1])}</b> on ${md(truth[0])}.` : ""}</p>
        <div class="wx-bar"><span class="sh-lab">Compare with</span><div class="tabs">${[[10, "Last 10 years"], [20, "20 years"], [0, "All years"]].map(([k, t]) => `<button class="tab" data-span="${k}" aria-selected="${k === span}">${t}</button>`).join("")}</div>
        <label class="sh-pace"><span class="sh-lab">What if it ${up ? "grows" : "melts"} slower or faster?</span><input type="range" min="50" max="150" step="5" value="${pace}"><output>${pace}%</output></label></div>
        <div class="sh-fan">${chart(lines, -50, lim, [[low.q, `Lowest ${s.what} so far: ${num(low.q)} (${low.t})`]], s.name(T))}</div>
        <p class="sh-out">With ${pace === 100 ? `the average ${up ? "growth" : "melt"} of these years` : `${pace}% of the average ${up ? "growth" : "melt"}`}: <b>${num(to)}</b> million km², ${place(to)}.</p>
        <details><summary>The table: ${use.length} ${up ? "winters" : "summers"}, one by one</summary><div class="table-wrap"><table class="data plain sh-end"><thead><tr><th>If it goes like</th><th class="num">Still ${verb}<span class="sub">million km²</span></th><th class="num">We would end at<span class="sub">million km²</span></th><th>That would be</th><th class="num">${up ? "That winter" : "That summer"} itself<span class="sub">ended at</span></th><th>On</th><th class="num">Days to go</th></tr></thead>
        <tbody>${list.map(r => `<tr><td><b>${s.name(r.t)}</b></td><td class="num">${sign(r.gain)}</td><td class="num"><b>${num(r.to)}</b></td><td>${place(r.to)}</td><td class="num">${num(r.real.q)}</td><td>${short(r.real.n)}</td><td class="num">${r.day}</td></tr>`).join("")}</tbody></table></div></details>`;
    };

    // a small chart in days from the chosen date
    const chart = (lines, a, b, marks, labels) => {
      const few = innerWidth < 700, W = few ? 420 : 1000, H = few ? 300 : 340, L = 40, R = W - 12, T = 14, B = H - 24, ys = lines.flatMap(l => l.pts.map(p => p[1])).concat(marks.map(m => m[0])), lo = Math.min(...ys), hi = Math.max(...ys), step = [.2, .5, 1, 2].find(q => (hi - lo) / q <= 6) || 3, y0 = Math.floor((lo - .1) / step) * step, y1 = Math.ceil((hi + .1) / step) * step;
      const x = i => L + (i - a) / (b - a || 1) * (R - L), y = q => B - (q - y0) / (y1 - y0) * (B - T); let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#f7fafc"/>`;
      for (let q = y0; q <= y1 + step / 9; q += step) g += `<line x1="${L}" x2="${R}" y1="${y(q)}" y2="${y(q)}" stroke="#c0d2df" stroke-dasharray="3 4" opacity=".7"/><text x="${L - 6}" y="${y(q) + 4}" text-anchor="end">${q.toFixed(step < 1 ? 1 : 0)}</text>`;
      let lastX = -99; for (let i = a; i <= b; i++) { const [, m, d] = parts(at + i); if (d !== 1) continue; g += `<line x1="${x(i)}" x2="${x(i)}" y1="${T}" y2="${B}" stroke="#c0d2df" opacity=".45"/>`; if (x(i) - lastX > 34 && x(i) < R - 14) { g += `<text x="${x(i)}" y="${H - 7}" text-anchor="middle">${M[m].slice(0, 3)}</text>`; lastX = x(i); } }
      for (const [q, t] of marks) g += `<line x1="${L}" x2="${R}" y1="${y(q)}" y2="${y(q)}" stroke="${INK}" stroke-width="1.2" stroke-dasharray="7 4"/><text x="${L + 8}" y="${y(q) - 6}" style="fill:${INK};font-weight:600">${t}</text>`;
      for (const l of lines) { if (!l.pts.length) continue; const d = l.pts.map((p, i) => (i && p[0] - l.pts[i - 1][0] < 9 ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1)).join(""), e = l.pts[l.pts.length - 1];
        g += `<g class="sh-line"><path d="${d}" fill="none" stroke="${l.c}" stroke-width="${l.w}" opacity="${l.o || 1}"${l.dash ? ` stroke-dasharray="${l.dash}"` : ""}/>${l.dot ? `<circle cx="${x(e[0])}" cy="${y(e[1])}" r="${l.w > 2 ? 5 : 3.5}" fill="${l.c}"/>` : ""}<path d="${d}" fill="none" stroke="transparent" stroke-width="12"/><title>${l.t}</title></g>`; }
      const key = labels ? [[labels, F], ["Like every earlier year", BLUE], [pace === 100 ? "Their average" : pace + "% of their average", GOLD]] : lines.map(l => [l.t, l.c]);
      return `<svg class="df-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Sea ice in million km²">${g}</svg><p class="sh-key">${key.map(([t, c]) => `<span><i style="background:${c}"></i>${t}</span>`).join("")}</p>`;
    };

    // ---- the same table as text, for a post on the forum
    const forum = () => { const pad = (t, n) => String(t).padStart(n); let t;
      if (view === "now") { const { x, Y, rows } = standing(), l = rows.slice().sort((a, b) => a.rank - b.rank || b.y - a.y).filter((r, i) => i < 12 || r.y === Y); t = `${o.label}, ${long(at)}: ${num(x)} million km²\n\n[code]Rank  Year  Extent  ${Y} against it  As much as in ${Y}\n`.replace("Extent", o.word === "area" ? "  Area" : "Extent") + l.map(r => `${pad(r.rank, 4)}  ${r.y}  ${pad(num(r.q), 6)}  ${pad(r.y === Y ? "" : sign(r.diff), 14)}  ${passed(r)}`.trimEnd()).join("\n") + "[/code]"; }
      else { const { x, s, T, past, rank, far } = ending(), use = span ? past.slice(-span) : past, avg = mean(use.map(r => r.gain)); t = `${o.label}, ${long(at)}: ${num(x)} million km²\nWith the average ${s.up ? "gain" : "loss"} of the last ${use.length} years the ${s.what} of ${T} ends at ${num(s.up ? Math.max(far, x + avg) : Math.min(far, x + avg))}.\n\n[code]If it goes like  Still to come  We end at  Place (1 = lowest)\n` + use.slice().sort((a, b) => a.to - b.to).map(r => `${s.name(r.t).padEnd(14)}  ${pad(sign(r.gain), 13)}  ${pad(num(r.to), 9)}  ${pad(rank(r.to), 5)}`).join("\n") + "[/code]"; }
      return t + "\n" + location.href.split(/[?#]/)[0] + "#sheets"; };

    const draw = () => {
      const pic = o.pictures && o.pictures[view === "now" ? 0 : 1];
      box.innerHTML = `<div class="wx-bar"><div class="tabs"><button class="tab" data-v="now" aria-selected="${view === "now"}">Where does it stand?</button><button class="tab" data-v="end" aria-selected="${view === "end"}">Where will it end?</button></div>
        <div class="sh-date"><span class="sh-lab">Date</span><button data-d="-1" aria-label="A day earlier" title="A day earlier"${at <= data.first + 370 ? " disabled" : ""}>◀</button><input type="date" aria-label="Date" min="${iso(data.first + 370)}" max="${iso(data.last)}" value="${iso(at)}"><button data-d="1" aria-label="A day later" title="A day later"${at >= data.last ? " disabled" : ""}>▶</button>${at < data.last ? '<button class="linkbtn" data-a="today">Back to the newest day</button>' : ""}</div></div>
        <div class="sh-body">${view === "now" ? nowView() : endView()}</div>
        <p class="sh-foot"><button class="linkbtn" data-a="copy">Copy for the forum</button>${pic ? ` · <a href="${pic}" target="_blank" rel="noopener">The data sheet as a picture</a>` : ""} · After the data sheets of Gerontocrat on the forum · Source: ${o.source}${o.file.includes("masie") ? "" : ". Until 1987 there was a map every second day; the days between are filled in here, so this table can count a few years more than the daily report"}</p>`;
      const t = box.querySelector(".sh-now"); if (t) openRows(t, more);
    };
    box.onclick = e => { const b = e.target.closest("button, th[data-k]"); if (!b) return; const q = b.dataset;
      if (q.v) { view = q.v; draw(); } else if (q.d) { go(at + +q.d); const k = box.querySelector(`[data-d="${q.d}"]`); if (k) k.focus({ preventScroll: true }); } else if (q.span != null) { span = +q.span; draw(); }
      else if (q.k) { sort = sort[0] === q.k ? [q.k, -sort[1]] : [q.k, 1]; draw(); }
      else if (q.a === "all") { all = !all; draw(); if (!all) box.scrollIntoView({ block: "start" }); } else if (q.a === "today") go(data.last); else if (q.a === "light") lightUp([+q.y, parts(at)[0]]);
      else if (q.a === "copy") navigator.clipboard.writeText(forum()).then(() => { b.textContent = "Copied"; setTimeout(() => b.textContent = "Copy for the forum", 1800); }).catch(() => { b.textContent = "Copying did not work"; }); };
    box.onchange = e => { if (e.target.type === "date" && e.target.value) go(Math.round(Date.parse(e.target.value) / D)); };
    box.oninput = e => { if (e.target.type !== "range") return; pace = +e.target.value; const open = box.querySelector("details").open, tmp = document.createElement("div"); tmp.innerHTML = endView(); for (const c of [".sh-fan", ".sh-out"]) box.querySelector(c).replaceWith(tmp.querySelector(c)); box.querySelector("output").textContent = pace + "%"; };
    return read(o.file).then(d => { if (!box.isConnected) return; data = d; go(d.last); }).catch(e => { console.error(e); box.innerHTML = '<p class="tc-note">These numbers could not be loaded. Try again later.</p>'; });
  };
})();
