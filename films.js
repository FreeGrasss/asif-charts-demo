// The weather films behind the weather map (moving.js): what the map can't do itself yet. The levels high in the sky, the ice of the US Navy's model with the wind, and looking back a month.
// They play in the box of the map (Freegrass, 24 December 2026: "I want one super chart"). Made in FreeGrasss/asif-gifs four times a day (flow/flow.py), those of the last thirty days once a
// day in FreeGrasss/asif-past. weatherFilms() gives { of(name, region, back), url(file, film) }: back is true for the last thirty days.
window.weatherFilms = async () => {
  const GIFS = "https://freegrasss.github.io/asif-gifs/", PAST = "https://freegrasss.github.io/asif-past/", get = u => fetch(u + "index.json", { cache: "no-store" }).then(r => r.ok ? r.json() : Promise.reject(new Error(u))).then(d => (d.items || []).filter(a => a.video && a.still)).catch(() => []);
  const [now, old] = await Promise.all([get(GIFS), get(PAST)]), pole = a => a.region || (/^Antarctica/.test(a.name) ? "Antarctic" : "Arctic"), plain = a => a.name.replace(/^Antarctica: /, "").replace(/^./, c => c.toUpperCase());
  return { now, old, of: (name, region, back) => (back ? old : now).find(a => plain(a) === name && pole(a) === region), url: (f, a) => (old.includes(a) ? PAST : GIFS) + f.split("/").map(encodeURIComponent).join("/") + "?v=" + encodeURIComponent(a.updated || ""), zero: a => a.zero ? Date.parse(a.zero + "Z") : Date.parse(a.period.slice(0, 10) + "T12:00Z") + 48 * 36e5 };
};
