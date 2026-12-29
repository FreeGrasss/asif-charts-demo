pip install -q copernicusmarine 2>&1 | tail -1; echo "${COPERNICUSMARINE_SERVICE_USERNAME:+have}"
python3 - <<'P'
import copernicusmarine as cm
for q in ("GLOBAL_ANALYSISFORECAST_PHY_001_024","SEAICE_GLO_SEAICE_L4_NRT_OBSERVATIONS_011_006","SEAICE_ARC_SEAICE_L4_NRT_OBSERVATIONS_011_007","SEAICE_GLO_PHY_L4_NRT_011_014"):
    for p in cm.describe(product_id=q).products:
        print("##",p.title)
        for d in p.datasets:
            v=d.versions[-1].parts[-1]; print(d.dataset_id,"|",d.dataset_name,"|",[s.service_name for s in v.services]); s=[s for s in v.services if s.variables]; 
            if s and ("si" in d.dataset_id or "SEAICE" in q or "phy_" in d.dataset_id):
                for a in s[0].variables[:14]: print("    ",a.short_name,a.units,[(c.coordinate_id,c.minimum_value,c.maximum_value,c.step,len(c.values or [])) for c in a.coordinates][:4] if a is s[0].variables[0] else "")
P
