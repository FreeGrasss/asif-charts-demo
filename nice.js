// "2026-12-24 11:27 UTC" as "24 Dec 2026, 11:27 UTC". In the head of every page, because the first answers can be there before the scripts at the bottom are.
window.niceTime = t => String(t).trim().replace(/(\d{4})-(\d\d)-(\d\d)( (\d\d:\d\d))?/g, (_, y, m, d, x, h) => `${+d} ${"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ")[m - 1]} ${y}${h ? ", " + h : ""}`);
