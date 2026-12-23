// The weather films (made four times a day in the FreeGrasss/asif-gifs repository, flow/flow.py): one large, the others as small previews that take its place with
// a click. <div id="weather-anim"></div><div id="weather-list"></div>, on the front page and on the weather page; antarctica.html has its own, with only its three.
(() => {
  const GIFS = "https://freegrasss.github.io/asif-gifs/", box = document.getElementById("weather-anim"), list = document.getElementById("weather-list"); if (!box || !list) return;
  const SAY = { "Temperature and wind": "The lines are bits of air that travel with the wind, at the speed of the clock. Pink: the edge of the ice.", "Wind": "Close pressure lines mean strong wind.", "Sea level pressure": "A letter glides along with its storm; at its deepest or highest point it stops and the pressure pops out.", "Snow and rain": "Snow in blue and white, rain in green and yellow.", "Water vapour": "Long plumes from the south bring warmth, cloud and snow onto the ice.", "Temperature at 1.5 km (850 hPa)": "Clear of the surface: here you see where warm and cold air really are.",
    "Ice thickness and wind": "The ice of the US Navy's HYCOM model under the wind.", "Leads and wind": "Where storms tear the ice open: yellow and white is opening, purple is pushed together. These are the leads in the US Navy's model.", "Leads and the sea floor": "How deep the sea is, with the leads in yellow and the drift of the ice in white, ten times as fast as the clock.",
    "Jet stream (250 hPa, about 10 km)": "The river of wind where the airliners fly. Big bends let warm air into the Arctic, and cold air out.", "Wind at 5.5 km (500 hPa)": "The colours show how high you must climb before half of the air is below you: low where the air is cold. These waves steer the storms.", "Lower vortex, wind at 70 hPa (about 18 km)": "The lower part of the polar vortex.", "Polar vortex, wind at 10 hPa (about 30 km)": "A strong round ring keeps the cold locked in. When it breaks, winter can come south weeks later.", "Polar vortex, temperature at 10 hPa": "A sudden warming up here is the first sign that the vortex breaks." };
  fetch(GIFS + "index.json", { cache: "no-store" }).then(r => r.ok ? r.json() : Promise.reject()).then(d => {
    const esc = t => String(t || "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])), items = (d.items || []).filter(a => a.video && a.still); if (!items.length) return;
    const src = (f, a) => GIFS + f.split("/").map(encodeURIComponent).join("/") + "?v=" + encodeURIComponent(a.updated || ""), short = a => a.name.replace(/^Antarctica: /, "").replace(/^Polar vortex, (.*?) at 10 hPa.*/, "Vortex: $1, 30 km").replace(/^Lower vortex.*/, "Vortex: wind, 18 km").replace(/ \(.*\)/, "").replace(/^./, c => c.toUpperCase());
    const day = x => new Date(x + "T00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" }), period = a => { const p = (a.period || "").match(/\d{4}-\d\d-\d\d/g); return p && p.length === 2 ? `${day(p[0])} to ${day(p[1])}` : a.period || ""; };
    const large = (a, play) => { box.innerHTML = `
      <figure class="card anim" style="margin:0" data-frames="${a.frames || 0}" data-fps="${a.fps || ""}">
        <video src="${src(a.video, a)}" poster="${src(a.still, a)}" width="${a.video_width || 1600}" height="${a.video_height || 900}" muted playsinline preload="none"></video>
        <figcaption><strong>${esc(a.name)}</strong> · ${esc(period(a))}${SAY[a.name] ? `<br>${esc(SAY[a.name])}` : ""}<br><button class="linkbtn" data-step="-3">◀ hour</button> · <button class="linkbtn" data-step="3">hour ▶</button> ·
          <button class="linkbtn" data-speed>speed 1×</button> · <a href="${src(a.file, a)}">GIF for the forum (${a.mb} MB)</a></figcaption></figure>`;
      const fig = box.firstElementChild; animPlayer(fig); if (play) fig.querySelector("video").play().catch(() => {});
      list.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", items[b.dataset.n] === a)); };
    const groups = [...new Set(items.map(a => a.group))];
    list.innerHTML = groups.map(g => `<h3 class="anim-group">${esc(g)}</h3><div class="wx-small">${items.map((a, n) => a.group === g ? `<button data-n="${n}" title="${esc(a.name)}"><img src="${src(a.thumb || a.still, a)}" alt="" loading="lazy" width="320" height="180"><span>${esc(short(a))}</span></button>` : "").join("")}</div>`).join("");
    list.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; large(items[b.dataset.n], true); const q = box.getBoundingClientRect(); if (q.top < 0) box.scrollIntoView({ behavior: "smooth" }); });
    large(items.find(a => a.name === "Temperature and wind") || items[0], false);
    const head = document.getElementById("weather-head"); if (head) head.hidden = false; document.querySelectorAll(".films-hide").forEach(x => x.hidden = false);
  }).catch(() => {});
})();
