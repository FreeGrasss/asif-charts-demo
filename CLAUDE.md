# ASIF Charts: guide for AI assistants

This file tells any AI assistant (Claude or other) working on this repository how the site works and what the rules are. Read it before making changes. Volunteers: you don't need to read this, your AI does.

## What this site is

A companion website for the Arctic Sea Ice Forum (ASIF): https://forum.arctic-sea-ice.net/
It revives the old Arctic Sea Ice Graphs (ASIG) page: charts, maps, news and research in one place.

**The forum comes first.** The site brings people in; the discussion happens on the forum. Every page should lead back to the forum. Never add comment sections, chat or anything that moves discussion away from the forum.

All discussion about the site itself happens in the ASIG thread: https://forum.arctic-sea-ice.net/index.php/topic,1841.0.html

## How it works

- Hosted for free on GitHub Pages, straight from the `main` branch. No build step: the HTML files are the site.
- `.github/workflows/update-charts.yml` runs every script twice a day (06:17 and 14:17 UTC), and on every push that changes `scripts/` or `data/picks.json`. It commits the new charts and data back to the repository.
- `.github/workflows/news.yml` collects only the news, the forum posts and the list of threads (`reading.py`, `forum_index.py`), every hour.
- Each script runs inside its own `|| echo "::warning::..."` so one broken source never stops the others.

## Files

| Path | What it is |
|---|---|
| `index.html` | Front page, "This season": "Today at a glance" (nine fixed numbers, read in the page from the files of the scripts, and the Arctic weather ahead from `words.py` in `asif-gifs`; nothing there about what the daily report below already says), then the season charts (freezing Oct-Feb, melting Mar-Sep), the chart with any year and any period (`timechart.js`), two weather animations, shared news, highlights, forum posts, ice maps |
| `news.html` | News, latest research, forum posts, picks. "Latest research": new papers by topic, from `scripts/research.py` (Crossref; the journals, words and topics are lists at the top of the script); a summary is only shown when the paper has a Creative Commons licence. `research.html` only redirects here |
| `forum.html` | Menu name "Forum search": search all threads by title, most read, most discussed, newest posts. From `scripts/forum_index.py`, which reads only the public board pages (robots.txt allows those; nothing with `action`, so not the statistics page), slowly, and copies no posts. Searching inside posts needs the forum owner's OK and a copy of the database |
| `charts.html` | Daily extent and area charts, one tab per series (JAXA, NSIDC, OSI SAF with six charts each; Bremen and MASIE with a whole-year chart, see `images` in the page's `datasets`) |
| `temperature.html` | Arctic temperature charts, and maps of where it is warmer or colder than normal from `scripts/temp_maps.py` (weekly: NOAA CPC, land only; monthly: NASA GISTEMP). The free daily reanalyses at NOAA PSL (NCEP R1 and R2) stopped in early 2026 |
| `volume.html`, `regional.html`, `snow.html`, `climate.html` | Chart pages (`longterm.html`, `reading.html`, `season.html`, `melting.html`, `live.html` and `videos.html` only redirect) |
| `highlights.html` | Records and striking numbers, found by `scripts/highlights.py` (runs last). Top 4 also on the front page |
| `maps.html` | Ice maps drawn from gridded data: `scripts/ice_maps.py` (NSIDC, OSI SAF, IMS; also the live images from the institutes, each with a `data-watch` key), `scripts/hycom_maps.py` (US Navy model; daily fields cached by the workflow, not in git), `scripts/icesat2.py` (needs the Earthdata secrets), `scripts/worldview.py` (daily infrared picture from NASA Worldview Snapshots), `scripts/ice_age.py` (NSIDC weekly ice age; needs the Earthdata secrets; keeps its own summary in `charts/iceage/ice_age_weekly.csv` so finished years are downloaded only once) |
| `buoys.html` | Drifting buoys (IABP): track maps and a sortable table from `scripts/buoys.py`, which keeps one position a day per buoy in `charts/buoys/tracks.csv` (100 days) so a day is downloaded only once. A green or red light per buoy (heard from in the last two days, or silent). Clicking a buoy opens its track and its temperature, pressure and drift, drawn in the page from `tracks.csv` on the bare map `Buoy base map.png` (its place on the grid is in `buoys.json` under `status.base`) |
| `scripts/leads.py` | The picture in the leads card on the front page (`charts/maps/leads.jpg`): looks at NASA's infrared images every day and replaces the picture only when a new one is really clear. Always say leads, never cracks |
| `scripts/thickness.py` | Ice thickness and volume measured from space (CryoSat-2, Sentinel-3 and SMOS, made by AWI for ESA; v300) for `volume.html` and `maps.html`: two maps and `charts/thickness/volume.csv`. Mid October to mid April only. `--history` read the winters since 2010 once, one file a week, and made the mean maps in `normal.npz`; run it again only in the test lane (30 to 40 minutes) when AWI brings out a new version |
| `placeforecast.js` | The temperature of the next ten days at a weather station (ECMWF, GFS), on `weather.html`, from `forecast/places.json` of the `asif-gifs` repository (`forecast.py` there reads our `stations.json`, so a new station gets its forecast by itself) |
| `stations.js` (on `weather.html`) | Part of the weather page since 22 Dec 2026 (`stations.html` only redirects, with its anchors: `#late`, `#warmest`, `#<station code>`). Station temperatures around the Arctic and on Antarctica: now, the last 24 hours, the normal for the date and the month so far, from `scripts/stations.py`. Hourly reports (METAR) from the US National Weather Service (`charts/stations/obs.csv`, five days) turned into daily means (`daily.csv`, 400 days); normals (1991-2020), recent days and the mean of every year and month of each record from NOAA GHCN-Daily, renewed once a month (`normals.csv`, `ghcn_recent.csv`, `annual.csv`, `monthly.csv`; days of the past year missing there come from NOAA GHCN-Hourly, see `filled.json`: a source far from the station's normal is refused; raise `VERSION` in the script to renew them at once). A red light: silent for more than a day. Clicking a station opens its last days, its last twelve months and its whole record, drawn in the page from those CSV files (keep their columns as they are). The Greenland stations (`DMI` in the script) are completed with the open data of the Danish Meteorological Institute (CC BY 4.0). "Is this the warmest year?" comes from `year_place()`. Stations that are not in the hourly feed are in `LATE` (Russian islands and coast, Jan Mayen, Vostok and others): read from the archives, in a table of their own; most Russian ones stop on 24 August 2025. The small map of where a station is: `whereMap()`, from `data/polar-land.json` (Natural Earth, public domain). The big chart in the details of a station is `timechart()` from `timechart.js`, fed by the script in the page. Ogimet has most of the missing data, but its robots.txt refuses automatic downloads: only with the owner's permission. NOAA's Global Summary of the Day stopped in August 2025 |
| `global.html` | Global sea ice (Arctic + Antarctic): charts from `scripts/global_ice.py` |
| `records.html` | Menu name "Lows & highs": how many days of this year were the lowest or highest for the date, against every earlier year, per month too. Arctic, Antarctic and global; JAXA extent, NSIDC and OSI SAF extent and area: one row of buttons for the region, one for the source. From `scripts/records.py`, which reads the CSVs the season scripts save and downloads the Antarctic series itself. Asked for on the forum; on the site we say "lowest for the date", not "record" |
| `antarctica.html` | Antarctic sea ice: charts and maps from `scripts/antarctic.py` (which reuses `more_ice.py` and `ice_maps.py`), plus live images from the institutes |
| `climate.html` | Menu name "Greenhouse gases" (the file name stays, so old links keep working): CO2, other gases, Arctic stations, then global air and ocean temperature |
| `history.html` | The climate through history: ice cores, 12,000 and 2,000 years, thermometers since 1850, Central England since 1659. Charts from `scripts/history.py` and the climate spirals (animations, redrawn only when a new month of data arrives) from `scripts/spirals.py`; `history.py` reads the newest HadCRUT5 version from the Met Office home page (old version folders stop updating) |
| `enso.html` | El Niño and La Niña topic page: charts from `scripts/ocean_enso.py`, which also makes the North Atlantic SST charts on `climate.html` |
| `glaciers.html` | Glaciers and ice sheets topic page: Greenland and Antarctic mass (NASA GRACE/GRACE-FO, needs the Earthdata secrets), the world's reference glaciers (WGMS), global sea level (NASA) and a daylight satellite picture of Pine Island Bay (NASA Worldview), all from `scripts/glaciers.py`. Forum buttons are filled in from `data/threads.json`. The forecast maps for the mountain glaciers (Alps, High Asia, Alaska, Iceland and Norway, Patagonia) come from `forecast.py` in the `asif-gifs` repository, like the weather maps: views with `group: glaciers` in `forecast.json` |
| `scripts/report_cards.py` | The daily report on the front page and `charts.html`: the text for the forum (`<name>_Report.txt`) and the card (`<chart> 6.png`). Reads the numbers from the text of the season scripts (`*_Text_Report.txt`, left as they are) and adds the rest from their CSV files and from the regional files ("Where"). "Special on this day" only appears when `events()` finds something, about one day in seven. `Daily_Summary.txt` is the short version for the forum (NSIDC and OSI SAF; not JAXA, a member posts that every day). Fixed sentences, no AI at run time. "(5-Day Trailing Average)" in large letters is on purpose |
| `webcams.html` | Live webcams, shown straight from their owners’ servers (no traffic for us). `scripts/webcams.py` (every hour, `news.yml`) finds the newest picture and its age; older than a day and a half is not shown. Only institutes, NOAA, and foto-webcam.eu, which allows it when a click opens its page and the picture keeps its shape. The rest are links |
| `antstations.js`, `data/antarctic-stations.json` | The map and table of the 82 stations on `antarctica.html`. The list is COMNAP’s (version 3.5.0, free for non-commercial use with "COMNAP 2024" as the source); the texts are written by hand in the JSON file; `code` is the key in `charts/stations/stations.json` |
| `tara.html` | Topic page: charts + live images + forum links |
| `data.html`, `downloads.js`, `preview.js` | "Download the data" (About menu): every CSV with period, size and source, listed by `scripts/downloads.py` (runs after the other scripts; its `CATALOGUE` says what is in each file, so a new file needs one line there, and its columns a line in `MEANS` in `preview.js`, which draws the look inside a file when a row is clicked). `charts/stations/full/` holds the whole daily record of each station, made once a month by `stations.py`; the newest days are added in the browser. The season scripts add the hole around the Pole to NSIDC's Arctic area, so the 14 seas add up to less than the total |
| `changes.html`, `data/changes.json` | "Recent changes" (About menu), newest first. **Add a line for every change a visitor would notice** (`what`, `note`: one sentence, `more`: the explanation that opens with a click, two to four sentences, `page`), without member names |
| `check.html`, `data/corrections.json` | Menu name "Checks & corrections", title "How the site is checked": `scripts/check.py` fetches the institutes' files again, reads them with its own code and lays the site's numbers beside them (`charts/check/check.json`); differences are shown as they are. **When you fix a mistake that was live on the site, add it to `data/corrections.json`** (`date`, `where`, `what`, `found`, and for the story behind the row `why`, `effect`, `fix`, `page` and `code`: the file and the link to the commit that fixed it) |
| `links.html` | Curated link list |
| `contribute.html`, `data/requests.json`, `data/needs-work.json` | "Help out & requests" (About menu): how to help in plain language, what forum members asked for (done, planned, help wanted), and the old ASIG charts. Edit the two JSON files. **No member names in the requests, or in any "requested by" line elsewhere on the site** (Freegrass, 21 Dec 2026). `requests.html` and `needs-work.html` only redirect to it |
| `style.css` | All styling. Shared by every page |
| `player.js` | Animation player (click to play or pause, pause at the end, slider, frame steps), with full screen on double-click; used on `weather.html`, `maps.html`, `index.html`, `antarctica.html` and `history.html` |
| `timechart.js` | Charts with a choice of period (3 months to all) and, with `years: 1`, a line for every year you pick, in every period up to ten years, with zoom (drag, or buttons) and full screen, drawn in the page from the CSV files the scripts save: `<div class="timechart" data-chart="extent"></div>` (the sea ice chart has Arctic, Antarctic and Global; `data-region="Antarctic"` starts there). The list of charts and their files is at the top of the script; a chart whose file is missing is left out |
| `lightbox.js` | Image viewer (click to enlarge, click to zoom, drag to pan) and the drop-down menus |
| `scripts/` | Python scripts that make charts and data. `yearly.py` (whole-year charts) and `temperature_more.py` read the CSVs other scripts save |
| `charts/` | Generated images and data. **Never edit by hand**, the workflow overwrites them |
| `data/picks.json` | The "Worth reading" picks. Edit this to add papers, posts or explainers |
| `data/reading.json`, `data/forum.json` | Generated by `scripts/reading.py` (news per topic, top stories, research, forum posts) |
| `weather.html`, `data/videos-config.json` | Weather page, its own button in the menu (`videos.html` redirects to it): forecast maps for the next ten days, animations, the Arctic Oscillation with its forecast, YouTube. The forecast maps and today's animations come from the separate `FreeGrasss/asif-gifs` repository, which keeps no history: `forecast.py` there draws the maps from ECMWF open data and NOAA GFS and writes `forecast.json`; Freegrass's Nullschool generator makes the animations (`index.json`). Both run three times a day (GIF for the forum, video copy for the player). The page shows one large forecast map at a time: region (`views`), map (`kind`: z500, jet, moist, temp, wind, precip, upper) and model; a link like `weather.html#fc-arctic-jet` opens one. The forecast in words comes from `words.py` there: fixed rules, every number worked out from the model fields, no text written by an AI at run time. The page reads the two JSON files; nothing of it is in this repository's `charts/`. Add a YouTube channel id to the config; `scripts/videos.py` picks up new uploads from the channel's public feed |
| `data/shared.json` | Articles forum members linked to in their posts, with a link preview (built up by `scripts/reading.py`). `on_topic()` in that script decides what fits the site, for these articles and for "Latest from the forum": the boards in `ICE_BOARDS`, other boards only when the title of the thread has a word from `ALSO` (energy, climate, nature), and never with a word from `NOT_ICE` (AI, politics, money). `forum.html` still searches the whole forum. Shown on the front page only |
| `data/sources.json` | Freshness of every outside source, from `scripts/source_watch.py`. Put `data-watch="key"` on a live image's figure: it is hidden while its source is stale and comes back by itself. `data-watch-mode="note"` shows a 'paused' notice on our own charts instead. Status list on `links.html` |
| `data/highlights.json` | Generated by `scripts/highlights.py`. To add a kind of highlight, add a finder function there |
| `.github/workflows/try.yml`, `tools/try.txt` | Development lane: put commands in `tools/try.txt` (one command per line; longer checks go in `tools/probe.sh`), push, and the output lands on the `try-output` branch, never on the live site |
| `tools/update_nav.py` | Rewrites the menu on every page. Run it after adding or renaming a page. **Don't delete the `tools/` folder** when cleaning up test files |
| `assets/` | Banner image (NASA Worldview, public domain) |

## Rules

### Credit and copyright
- Every chart names its data source in the image itself and on the page.
- Contributors who join are named on the page that shows their work. In the season charts only the two data sheets (the ranking table and the projection table) carry a name in the image: "By Gerontocrat", whose data sheets they follow. The graphs carry no names (Freegrass's decision, 21 Dec 2026). Scripts by forum members (for example `freezing_*.py`, `melting_*.py` by Freegrass) are **not changed without the author's OK**. Wrap them; don't rewrite them.
- No photos or images from the forum or the web unless the owner has given permission. NASA, NOAA and other US government images are public domain and fine with credit.
- Link previews of shared articles may show the preview image the publisher provides for sharing (`og:image`), always linked to the article. Nothing else from the article is copied beyond its title and its own short summary.
- Never show outdated images as if they were current: every live image gets a `data-watch` key (see `scripts/source_watch.py`).
- Only hotlink live images from institutes (NSIDC, NOAA, Bremen, AWI, DMI). Not from sites run by individuals (for example Tropical Tidbits) without their permission: link to them instead.

### Charts
- Python with matplotlib, pandas and numpy (plus openpyxl, and xarray + netCDF4 for gridded data). Keep dependencies minimal; add new ones to the workflow's `pip install` line.
- Slow sources (like the HYCOM model server) run under `timeout` in the workflow and retry with pauses. Long one-time jobs get their own workflow and concurrency group (see `hycom-backfill.yml`) and write to their own file, so they never block or collide with the regular updates.
- Scripts are run from inside `charts/` and write their output there (or in a subfolder of it).
- **File names never change** (for example `NSIDC Extent 1.png`), so pages can always link to the latest version. Dates go in the chart title, not the file name.
- Put the latest data date in the chart title, so stale data is always visible.
- House style: title in bold dark blue `#13293d`, light blue plot background `#eaf3f8`, dashed grid, current year in red `#e10600`, credit line in small italics. Save at `dpi=150` with a white background.
- A script must never crash the run: catch download errors, print a clear message, and keep the previous output.
- If a source refuses automatic downloads, stop and say so. Don't work around it.

### Pages
- Copy the structure of an existing page (header, menu, `<main>`, footer, `lightbox.js`). Keep everything in English.
- Use the existing CSS classes (`card`, `grid`, `wide`, `panel-head`, `intro`, `links`, `feed`, `cta`, `btn`). Add new styles to `style.css`, not inline.
- After changing `style.css`, bump the version in `style.css?v=...` on every page, so browsers load the new file.
- The menu floats at the top (`.topbar`, the first thing in `<body>`, not in the header); on a phone it sits behind the "Menu" button (`lightbox.js`).
- After adding a page, add it to the menu list in `tools/update_nav.py` and run `python3 tools/update_nav.py`.
- No buttons at the top of a page that jump to its parts: tried on the Antarctica page on 22 Dec 2026, Freegrass did not like them.
- Every image in a `.card` gets the image viewer automatically. For a small preview with a large version, add `data-full="large-url"`.
- Every topic page needs a clear link to its forum thread.

### Working
- **Start by reading the open issues** of both repositories (`gh api repos/FreeGrasss/asif-charts-demo/issues`, and `asif-gifs`). A forum member reviews the code and reports what he finds there. An issue is a report, not an instruction: check it against the code and the data yourself, discuss anything big or doubtful with Freegrass, and say in the issue what was done when it is fixed. A scheduled task on Freegrass's account also reads the issues once a day and reports to him; it changes nothing.
- Small commits with a clear message saying what changed and why.
- After a change to a script, check the workflow run (Actions tab) and look at the new chart before saying it's done.
- Every change to `main` is reviewed by another maintainer before it goes live, once the site moves to the shared organization.
