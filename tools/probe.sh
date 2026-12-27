cp ../tools/gl1.py .; python gl1.py 2>&1 | tail -20; python - <<P
import sys; sys.path.insert(0,"../scripts")
import glaciers; r=glaciers.ice_sheet("GREENLAND_MASS_TELLUS_MASCON_CRI_TIME_SERIES_RL06.3_V4") if 0 else None
P
