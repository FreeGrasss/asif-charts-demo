// node tools/tests/projections.mjs: every projection there and back again, for points all over the ball
import "../../projections.js";
for (const [k, p] of Object.entries(asifProjections)) { let worst = 0, lost = 0, n = 0, bx = [9, 9, -9, -9];
  for (let i = 0; i < 20000; i++) { const z = Math.random() * 2 - 1, a = Math.random() * 6.283185, s = Math.sqrt(1 - z * z), v = [s * Math.cos(a), z, s * Math.sin(a)]; const [x, y, , vis] = p.f(...v); if (!vis) continue; n++; bx = [Math.min(bx[0], x), Math.min(bx[1], y), Math.max(bx[2], x), Math.max(bx[3], y)]; const w = p.i(x, y); if (!w) { lost++; continue; } worst = Math.max(worst, Math.hypot(...w.map((c, j) => c - v[j]))); }
  console.log(k.padEnd(3), p.n.padEnd(15), "points", n, "lost", lost, "worst", worst.toExponential(1), "box", p.box ? p.box.map(q => +q.toFixed(3)).join(" ") : "none", "| seen", bx.map(q => q.toFixed(3)).join(" ")); }
