// Rows that open with a click, for the whole site.
// openRows(table, row => html): a row with class "pick" opens the text under it, one at a time. The html may be a promise.
// yearChart(lines, options): a small line chart over the years, drawn in the page.
// The small round cross: every open row (tr.detail) and every open <details> in the page gets one, in its top right corner. It stays in
// view as long as a part of the open text is. Escape closes too.
window.openRows = (table, html) => {
  const shut = () => { table.querySelectorAll("tr.detail").forEach(x => x.remove()); table.querySelectorAll("tr.pick.open").forEach(x => { x.classList.remove("open"); x.setAttribute("aria-expanded", "false"); }); };
  const toggle = row => {
    const was = row.classList.contains("open"); shut(); if (was) return;
    row.classList.add("open"); row.setAttribute("aria-expanded", "true");
    row.insertAdjacentHTML("afterend", `<tr class="detail"><td colspan="${[...row.cells].reduce((n, c) => n + c.colSpan, 0)}"><div class="row-more"></div></td></tr>`);
    const box = row.nextElementSibling.querySelector(".row-more"), wrap = row.closest(".table-wrap"), fit = document.createElement("div"); box.append(fit);
    if (wrap && wrap.scrollWidth > wrap.clientWidth + 1) fit.style.maxWidth = wrap.clientWidth - 72 + "px";      // a wide table on a phone: the text keeps to the screen
    Promise.resolve(html(row)).then(x => { fit.innerHTML = x; }).catch(e => { console.error(e); fit.innerHTML = '<p class="note">This could not be loaded.</p>'; });
  };
  table.addEventListener("click", e => { const row = e.target.closest("tr.pick"); if (row && table.contains(row) && !e.target.closest("a, button")) toggle(row); });
  table.addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("tr.pick")) { e.preventDefault(); toggle(e.target); } });
};

// lines: [{ name, points: [[year, value]], colour, dash, dots }]; options: unit, zero (draw the zero line), trend (a straight line through the first), now (year in red), label
window.yearChart = (lines, o = {}) => {
  if (window.asifUnits?.us && o.unit === "°C") { lines = lines.map(l => ({ ...l, points: l.points.map(p => [p[0], p[1] == null ? null : Math.round((o.zero ? asifUnits.dT : asifUnits.T)(p[1]) * 10) / 10]) })); o = { ...o, unit: "°F" }; }      // units.js
  const phone = innerWidth < 700, W = phone ? 400 : 620, H = phone ? 250 : 270, L = 44, R = W - (lines.length > 1 ? o.right || 82 : 12), T = 22, B = H - 24;
  const all = lines.flatMap(l => l.points).filter(p => p[1] != null), xs = all.map(p => p[0]), ys = all.map(p => p[1]).concat(o.zero || o.floor ? [0] : []);
  if (!all.length) return "";
  const x0 = Math.min(...xs), x1 = Math.max(...xs), span = Math.max(...ys) - Math.min(...ys) || 1, step = [.05, .1, .2, .25, .5, 1, 2, 5, 10, 20, 50, 100].find(s => span / s <= 6) || 200;
  const y0 = o.floor ? 0 : Math.max(Math.min(...ys) >= 0 ? 0 : -1 / 0, Math.floor((Math.min(...ys) - span * .04) / step) * step), y1 = Math.ceil((Math.max(...ys) + span * .04) / step) * step, x = v => L + 8 + (v - x0) / (x1 - x0 || 1) * (R - L - 16), y = v => B - (v - y0) / (y1 - y0) * (B - T), dec = step < .1 || step === .25 ? 2 : step < 1 ? 1 : 0;
  let g = `<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="#f7fafc"/>${o.unit ? `<text x="${L}" y="14">${o.unit}</text>` : ""}`;
  for (let v = y0; v <= y1 + step / 9; v += step) { const zero = o.zero && Math.abs(v) < step / 9; g += `<line x1="${L}" x2="${R}" y1="${y(v)}" y2="${y(v)}" stroke="${zero ? "#0e2233" : "#c0d2df"}"${zero ? ' stroke-width="1.5"' : ' stroke-dasharray="3 4" opacity=".7"'}/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${zero ? "0" : (o.zero && v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(dec)}</text>`; }
  const every = [1, 2, 5, 10, 20].find(s => (x1 - x0) / s <= (phone ? 5 : 9)) || 50;
  for (let v = Math.ceil(x0 / every) * every; v <= x1; v += every) g += `<text x="${x(v)}" y="${H - 7}" text-anchor="middle">${v}</text>`;
  if (o.trend) { const p = lines[0].points.filter(q => q[1] != null), n = p.length, mx = p.reduce((s, q) => s + q[0], 0) / n, my = p.reduce((s, q) => s + q[1], 0) / n, b = p.reduce((s, q) => s + (q[0] - mx) * (q[1] - my), 0) / p.reduce((s, q) => s + (q[0] - mx) ** 2, 0); g += `<line x1="${x(x0)}" x2="${x(x1)}" y1="${y(my + b * (x0 - mx))}" y2="${y(my + b * (x1 - mx))}" stroke="#41566a" stroke-width="1.6" stroke-dasharray="7 5"/>`; }
  lines.forEach(l => { let d = "", up = true; l.points.forEach(p => { if (p[1] == null) { up = true; return; } d += (up ? "M" : "L") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1); up = false; });
    g += `<path d="${d}" fill="none" stroke="${l.colour || "#0e2233"}" stroke-width="2.2"${l.dash ? ` stroke-dasharray="${l.dash}"` : ""}/>`;
    g += l.points.filter(p => p[1] != null).map(p => `<circle cx="${x(p[0]).toFixed(1)}" cy="${y(p[1]).toFixed(1)}" r="${p[0] === o.now ? 5 : 3}" fill="${p[0] === o.now ? "#f0502d" : l.colour || "#0e2233"}"><title>${l.name ? l.name + ", " : ""}${p[0]}: ${p[1]}</title></circle>`).join(""); });
  if (lines.length > 1) { const ends = lines.map(l => { const p = l.points.filter(q => q[1] != null).pop(); return { l, y: y(p[1]) }; }).sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 16); for (let i = ends.length - 1, low = H - 8; i >= 0; i--, low -= 16) ends[i].y = Math.min(ends[i].y, low); g += ends.map(e => `<text class="end" x="${R + 6}" y="${e.y + 4}" style="fill:${e.l.colour}">${e.l.name}</text>`).join(""); }
  return `<svg class="df-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${o.label || ""}">${g}</svg>`;
};

(() => {
  const main = document.querySelector("main"); if (!main) return;
  const crosses = new Map(); let asked = false;
  const boxes = () => [...main.querySelectorAll("tr.detail, details[open]")].filter(b => b.offsetParent !== null || b.getClientRects().length);
  const close = b => {
    const row = b.matches("details") ? b.querySelector("summary") : b.previousElementSibling; if (!row) return;
    if (b.matches("details")) b.open = false; else row.click();
    const q = row.getBoundingClientRect(); if (q.top < 0 || q.bottom > innerHeight) row.scrollIntoView({ block: "center" });      // back to where it was opened
  };
  const place = () => { asked = false; const now = boxes();
    crosses.forEach((c, b) => { if (!now.includes(b)) { c.remove(); crosses.delete(b); } });
    now.forEach(b => { let c = crosses.get(b); if (!c) { c = document.createElement("button"); c.className = "row-x"; c.type = "button"; c.textContent = "✕"; c.title = "Close (Esc)"; c.setAttribute("aria-label", "Close"); c.onclick = () => close(b); document.body.append(c); crosses.set(b, c); }
      const q = b.getBoundingClientRect(), s = b.matches("details") && b.querySelector("summary"), wrap = b.closest(".table-wrap"), top = s ? s.getBoundingClientRect().bottom : q.top, right = Math.min(q.right, wrap ? wrap.getBoundingClientRect().right : innerWidth);
      const y = Math.max(top + 6, 10), out = y > q.bottom - 30 || top > innerHeight - 34; c.hidden = out; if (!out) { c.style.top = y + "px"; c.style.left = Math.min(right, innerWidth) - 38 + "px"; } }); };
  const ask = () => { if (!asked) { asked = true; requestAnimationFrame(place); } };
  new MutationObserver(ask).observe(main, { childList: true, subtree: true, attributes: true, attributeFilter: ["open"] });
  new ResizeObserver(ask).observe(main); addEventListener("scroll", ask, { passive: true }); addEventListener("resize", ask); ask();
  document.addEventListener("keydown", e => { if (e.key !== "Escape" || document.fullscreenElement || document.querySelector(".zoom.open")) return; const b = [...crosses].filter(([, c]) => !c.hidden).pop(); if (b) close(b[0]); });
})();
