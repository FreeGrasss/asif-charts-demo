// "Post on the forum": prepares a forum post for a news article (link, source, the publisher's own
// summary as a quote), suggests the best ASIF thread, copies the text and opens that thread's reply page.
(function () {
  // The publisher's summary is cut at a fixed length: stop after the last whole sentence, or at a whole word with dots.
  // Some summaries also miss the space between two sentences ("report.The").
  const whole = text => {
    const t = text.trim().replace(/([a-z0-9)”"][.!?])(?=[A-Z])/g, "$1 ");
    if (/[.!?…]["”’']?$/.test(t)) return t;
    const ends = [...t.matchAll(/[a-z0-9)%][.!?]["”’']?(?=\s)/g)], last = ends.length ? ends[ends.length - 1].index + ends[ends.length - 1][0].length : 0;
    return last >= 80 ? t.slice(0, last) : t.length < 280 ? t : t.replace(/\s+\S*$/, "") + "…";
  };
  const FORUM = "https://forum.arctic-sea-ice.net/index.php";
  // [words in the title or summary, thread name to look for in data/threads.json]
  const RULES = [
    [/thwaites/i, /thwaites/i], [/pine island/i, /pine island/i], [/antarctic sea ice/i, /antarctic sea ice/i],
    [/nares/i, /nares/i], [/tara polar|tara station/i, /tara polar/i],
    [/hydrogen/i, /hydrogen/i], [/wind (farm|turbine|power)|offshore wind/i, /wind turbine/i], [/nuclear/i, /nuclear/i],
    [/\b(ev|evs|electric (car|vehicle)s?|car ?maker|tesla|byd)\b/i, /cars/i],
    [/\b(grid|battery|batteries|storage|transmission|solar)\b/i, /electric grid/i],
    [/geoengineer|solar radiation management|cloud brightening/i, /geoengineering/i],
    [/data cent(er|re)/i, /data center/i], [/\b(ai|artificial intelligence|robot)/i, /robots and ai/i],
    [/extinct|biodiversity|species loss/i, /holocene extinction/i],
    [/(hottest|warmest|temperature record|record heat)/i, /temperature records/i],
    [/epa|trump administration|rollback/i, /assaults on science/i],
    [/sea ice|arctic ice|ice extent/i, /arctic (freezing|melting) season/i],
    [/satellite|launch|orbit/i, /satellite news/i],
  ];
  let threads = null;
  const load = () => threads ? Promise.resolve(threads) :
    fetch("data/threads.json", { cache: "no-store" }).then(r => r.json()).then(t => (threads = t)).catch(() => (threads = {}));
  const esc = t => String(t || "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function suggest(text, topic) {
    const list = Object.entries(threads).map(([id, t]) => ({ id, ...t }));
    const find = re => list.filter(t => re.test(t.name)).sort((a, b) => b.id - a.id)[0];
    for (const [words, name] of RULES) if (words.test(text)) { const t = find(name); if (t) return t.id; }
    if (topic === "tara") { const t = find(/tara polar/i); if (t) return t.id; }
    if (topic === "news") { const t = find(/arctic (freezing|melting) season/i); if (t) return t.id; }
    return "";
  }

  function bbcode(it) {
    const url = it.final || it.url;
    let s = `[url=${url}][b]${it.title}[/b][/url]\n[i]${it.source || ""}${it.date ? ", " + it.date : ""}[/i]\n`;
    if (it.summary) s += `[quote]${whole(it.summary)}[/quote]\n`;
    return s;
  }

  function open(it) {
    load().then(() => {
      let dlg = document.getElementById("forum-post");
      if (!dlg) { dlg = document.createElement("dialog"); dlg.id = "forum-post"; dlg.className = "forum-post"; document.body.appendChild(dlg); }
      const sel = suggest(`${it.title} ${it.summary || ""}`, it.topic);
      const boards = {};
      for (const [id, t] of Object.entries(threads)) (boards[t.board || "Other"] ||= []).push([id, t.name]);
      const options = Object.keys(boards).sort().map(b => `<optgroup label="${esc(b)}">` +
        boards[b].sort((x, y) => x[1].localeCompare(y[1])).map(([id, n]) => `<option value="${id}"${id === sel ? " selected" : ""}>${esc(n)}</option>`).join("") +
        "</optgroup>").join("");
      dlg.innerHTML = `<form method="dialog">
        <h3>Post this on the forum</h3>
        <label>The post <small>(edit freely: add your own comment above the quote)</small>
          <textarea rows="8">${esc(bbcode(it))}</textarea></label>
        ${it.summary ? "" : '<p class="fp-note">No summary available for this article: the post has the link only. You can paste the intro yourself.</p>'}
        <label>Thread <select><option value="">Choose a thread…</option>${options}</select></label>
        <p class="fp-note">"Copy and open" copies the post and opens the reply page of the thread. Paste it there (Ctrl+V) and press Post.</p>
        <div class="fp-actions"><button class="btn" value="go">Copy and open the thread</button>
          <button class="tab" value="copy">Copy only</button><button class="tab" value="cancel">Close</button></div></form>`;
      const ta = dlg.querySelector("textarea"), pick = dlg.querySelector("select");
      dlg.onclose = () => {
        if (dlg.returnValue === "go" || dlg.returnValue === "copy") navigator.clipboard.writeText(ta.value).catch(() => {});
        if (dlg.returnValue === "go") {
          const id = pick.value;
          window.open(id ? `${FORUM}?action=post;topic=${id}.0` : `${FORUM}?action=recent`, "_blank", "noopener");
        }
      };
      dlg.showModal();
    });
  }
  window.forumPost = open;
  window.wholeText = whole;
  // how fresh it is: "20 min ago", "3 hours ago", "yesterday", then the date. Without a time of publication: today, yesterday or the date
  window.howOld = (time, date) => {
    const show = d => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
    if (time) { const m = Math.max(1, Math.round((Date.now() - new Date(time)) / 6e4)), h = Math.round(m / 60), at = new Date(time).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
      return `<span title="${at}" style="display:inline">${m < 60 ? m + " min ago" : h < 24 ? h + (h === 1 ? " hour ago" : " hours ago") : h < 48 ? "yesterday" : show(time)}</span>`; }
    if (!date) return "";
    const days = Math.round((new Date(new Date().toDateString()) - new Date(date + "T00:00:00")) / 864e5); return days <= 0 ? "today" : days === 1 ? "yesterday" : show(date + "T00:00:00"); };

  // forumButton(article): the words "Post on the forum" for under an article, or a link to the post when a member shared it already
  const items = [], plain = u => String(u || "").toLowerCase().replace(/^https?:\/\/(www\.|dx\.)?/, "").replace(/[?#].*$/, "").replace(/\/$/, "");
  let shared = {};
  const link = a => `<a href="${esc(a.post)}">Shared on the forum: ${esc(a.topic)} →</a>`;
  fetch("data/shared.json", { cache: "no-store" }).then(r => r.json()).then(list => {
    list.forEach(a => { shared[plain(a.url)] = a; if (a.final) shared[plain(a.final)] = a; });
    document.querySelectorAll("button[data-fp]").forEach(b => { const a = known(items[b.dataset.fp]); if (a) b.outerHTML = link(a); });
  }).catch(() => {});
  const known = it => shared[plain(it.final)] || shared[plain(it.url)];
  window.forumButton = it => { const a = known(it); return a ? link(a) : `<button class="linkbtn" data-fp="${items.push(it) - 1}">Post on the forum</button>`; };
  document.addEventListener("click", e => { const b = e.target.closest("button[data-fp]"); if (b) open(items[b.dataset.fp]); });
})();
