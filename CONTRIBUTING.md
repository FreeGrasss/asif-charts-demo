# Contributing to ASIF Charts

Thanks for helping! The plain-language version is on the site: https://freegrasss.github.io/asif-charts-demo/contribute.html

**Ask, share or discuss:** in the ASIG thread on the Arctic Sea Ice Forum: https://forum.arctic-sea-ice.net/index.php/topic,1841.0.html

**Working on the code with an AI assistant:** connect it to this repository and let it read `CLAUDE.md` first. That file has the rules for charts, pages, credits and copyright.

**The short version of the rules**
- The forum comes first: every page leads back to it.
- Every chart names its data source; contributors are named on the page that shows their work. Contributors' scripts are not changed without their OK.
- No images without the owner's permission.
- One change per pull request, with a clear description. Another maintainer reviews it before it goes live.

**Where are the charts?** Not in this branch. `main` holds the pages and the scripts; the charts that the scripts make are in the branch `site`. `bash tools/site.sh get` puts them in your folder. After a change in `main` the website follows by itself, in a minute or two.
