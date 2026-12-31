import ftplib, re, sys, datetime as D; from pathlib import Path
W=Path("work_move/n"); W.mkdir(parents=True,exist_ok=True); f=ftplib.FTP("ftp.awi.de",timeout=90); f.login(); L=[]
t=D.datetime.now(D.timezone.utc)
for m in {f"{(t-D.timedelta(days=k)):%Y/%m}" for k in (0,13)}:
    try: L+=[l for l in f.nlst(f"/sea_ice/product/amsr2/v110/nh/{m}") if re.search(r"SIC-LEADS_\d{8}12_\d+\.tiff$",l)]
    except Exception as e: print(m,e)
N={re.search(r"_(\d{8})12_",l)[1]:l for l in L}
for d in sorted(N)[-12:]: f.retrbinary("RETR "+N[d],(W/f"{d}.tiff").open("wb").write); print(d)
