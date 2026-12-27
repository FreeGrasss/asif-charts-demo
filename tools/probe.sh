curl -s -m 30 https://dap.ceda.ac.uk/robots.txt | head -20; echo "== data"; curl -s -m 30 https://data.ceda.ac.uk/robots.txt | head -20
for p in badc/ar6_wg1/data/spm badc/ar6_wg1/data/spm/spm_05 badc/ar6_wg1/data/spm/spm_06 badc/ar6_wg1/data/ch_04 badc/ar6_wg1/data/ch_04/ch4_fig19; do echo "== $p"; curl -s -L -m 60 "https://data.ceda.ac.uk/$p?json" | head -c 1800; echo; done
