python3 - <<'P'
import ftplib,re,collections
f=ftplib.FTP("ftp.awi.de",timeout=60); f.login()
for y,m in ((2026,9),(2026,10),(2026,11),(2026,12),(2013,1),(2012,8),(2019,3)):
    N=[x.split("/")[-1] for x in f.nlst(f"/sea_ice/product/amsr2/v110/nh/{y}/{m:02d}")]; k=collections.Counter(re.sub(r"\d{8}","D",x) for x in N); print(y,m,len(N),dict(k)); 
    a={re.findall(r"(\d{8})12_",x)[0] for x in N if "SIC-LEADS_" in x and re.findall(r"(\d{8})12_",x)}; b={re.findall(r"(\d{8})00_",x)[0] for x in N if "SIC-LEADS_" in x and re.findall(r"(\d{8})00_",x)}; print("  12:",len(a),"00:",len(b),"00 without 12:",sorted(b-a))
    if (y,m)==(2026,10): print(N[:6])
P
