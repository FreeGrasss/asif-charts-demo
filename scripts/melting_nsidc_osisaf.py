#!/usr/bin/env python3
"""
Arctic Sea Ice Master Multi-Engine Generator (MELTING SEASON EDITION)
Developed by Gerontocrat, Freegrass Edition
========================================================================
- Fetches latest data for NSIDC (Extent & Area) and OSI SAF (Extent & Area).
- Updates local CSV databases enforcing strict ISO date formatting.
- Computes daily numbers and daily melt/loss rates.
- Generates deep-dive text reports with the mobile-safe header format.
- Outputs perfectly sequenced, uniquely prefixed images for easy forum posting.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker
from matplotlib.colors import to_rgba
from matplotlib.patches import Rectangle
import datetime
import urllib.request
import os
import traceback

# ============================================================
# GLOBAL STYLING & PALETTE
# ============================================================
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'Helvetica', 'DejaVu Sans']

HEADER_GRADIENT = '#A7D8E8'   
ROW_LIGHT       = '#EAF4F8'   
HIGHLIGHT       = '#B8E3E6'   
TEXT_COLOR      = '#333333'   
POSITIVE_COLOR  = '#3C9A5F'   
NEGATIVE_COLOR  = '#C94C4C'   
WHITE           = '#FFFFFF'
GRID_COLOR      = '#8FB8C4'   

N_RECORD_LOW_YEARS = 5
LOOKBACK_YEARS = 15
MIN_TINT = to_rgba(POSITIVE_COLOR, 0.18)
MAX_TINT = to_rgba(NEGATIVE_COLOR, 0.18)

PREV_YEAR_COLOR = '#D9A441'          
RECORD_LOW_PALETTE = ['#6B5B95', '#9C4F6E', '#4A7A96', '#8C6E4A', '#3E7C5A']
DECADE_COLORS = ['#BEE3EA', '#8FC7D6', '#5FA8BC', '#2E7D8C', '#1B4B57']  
CHART_BG = ROW_LIGHT
HEADER_GRADIENT_LINE = '#1B6B85'     

NSIDC_CSV_URL = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/data/N_seaice_extent_daily_v4.0.csv"
NSIDC_AREA_EXCEL = "https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/N_Sea_Ice_Index_Regional_Daily_Data_G02135_v4.0.xlsx"

OSI_SAF_ENDPOINTS = {
    "Extent": [
        "https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/nh/ice_extent_nh_sii-v3p0_daily.txt",
        "ftp://osisaf.met.no/prod/ice/index/v3p0/timeseries/nh/ice_extent_nh_sii-v3p0_daily.txt"
    ],
    "Area": [
        "https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/nh/ice_area_nh_sii-v3p0_daily.txt",
        "ftp://osisaf.met.no/prod/ice/index/v3p0/timeseries/nh/ice_area_nh_sii-v3p0_daily.txt"
    ]
}

def _style_common(cell, text_color=TEXT_COLOR):
    cell.set_edgecolor(GRID_COLOR)
    cell.get_text().set_color(text_color)

def get_ordinal(n):
    if 11 <= (n % 100) <= 13:
        return str(n) + 'th'
    return str(n) + {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')

def get_record_low_years(df, current_year, n=N_RECORD_LOW_YEARS, lookback=LOOKBACK_YEARS):
    start_year = current_year - lookback
    df_melt = df[(df['month'] >= 8) & (df['month'] <= 10) &
                 (df['year'] >= start_year) & (df['year'] < current_year)]
    if df_melt.empty:
        return set()
    annual_min = df_melt.groupby('year')['val_daily'].min()
    return set(annual_min.nsmallest(n).index.astype(int))

# ============================================================
# DATA FETCHING & PREPARATION
# ============================================================
def fetch_nsidc_data():
    print(f"\n[NSIDC Extent] -> Fetching fresh NSIDC Extent data from servers...")
    try:
        df_raw = pd.read_csv(NSIDC_CSV_URL, skiprows=[1])
        df_raw.columns = df_raw.columns.str.strip()
        print("  ✅ Successfully downloaded fresh NSIDC data.")
    except Exception as e:
        raise ConnectionError(f"Could not connect to NSIDC servers. Error: {e}")

    clean_data = []
    for _, row in df_raw.iterrows():
        try:
            year, month, day = int(row['Year']), int(row['Month']), int(row['Day'])
            metric_raw = float(row['Extent']) * 1_000_000
            
            if 1970 <= year <= 2050 and metric_raw > -100:  
                clean_data.append({
                    'date': f"{year:04d}-{month:02d}-{day:02d}", 
                    'year': year,
                    'month': month,
                    'day': day,
                    'extent_raw': metric_raw
                })
        except ValueError:
            continue

    df = pd.DataFrame(clean_data)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
    
    df['doy'] = df['date'].dt.dayofyear
    df['val_daily'] = df['extent_raw']
    
    # STRICT 1-DAY CHECK TO PREVENT GAP LEAKAGE
    df['daily_change'] = df['val_daily'].diff()
    df.loc[df['date'].diff().dt.days != 1, 'daily_change'] = np.nan
    
    df['metric_val'] = df['val_daily'] 
    
    df = df.dropna(subset=['val_daily']).copy()
    
    iso_today = datetime.datetime.now().strftime('%Y-%m-%d')
    csv_filename = f"NSIDC_Extent_{iso_today}.csv"
    
    df_export = df[['date', 'extent_raw']]
    df_export.rename(columns={'extent_raw': 'extent'}).to_csv(csv_filename, index=False)
    print(f"[NSIDC Extent] ✅ Local database updated and saved as: {csv_filename}")
    
    return df, iso_today

def pole_hole(y, m, d):
    """The hole around the Pole in km2, as NSIDC gives it (Sea Ice Index user guide, version 4, table 8): SMMR, SSM/I, SSMIS, AMSR2.
    The data show that SSM/I took over on 21 August 1987. The area is a 5-day trailing average, so the hole is averaged over the same five days."""
    try:
        day = datetime.date(y, m, d)
    except ValueError:                       # the workbook has a 29 February in every year
        return 0
    size = lambda t: 1190000 if t < datetime.date(1987, 8, 21) else 310770 if t.year < 2008 else 29234 if t.year < 2025 else 63779
    return sum(size(day - datetime.timedelta(days=k)) for k in range(5)) / 5

def fetch_nsidc_area_data():
    print(f"\n[NSIDC Area] -> Fetching fresh Regional Excel data (this takes a moment)...")
    try:
        xls = pd.read_excel(NSIDC_AREA_EXCEL, sheet_name=None, engine='openpyxl')
        print("  ✅ Successfully downloaded fresh NSIDC Area data.")
    except Exception as e:
        raise ConnectionError(f"Could not connect to NSIDC Excel servers. Error: {e}")

    area_sheets = [name for name in xls.keys() if name.endswith("-Area-km^2")]
    all_regions_data = []
    
    for sheet_name in area_sheets:
        df_sheet = xls[sheet_name].copy()
        df_sheet['month'] = df_sheet['month'].ffill()
        df_melted = df_sheet.melt(id_vars=['month', 'day'], var_name='year', value_name='area_raw')
        df_melted['year'] = pd.to_numeric(df_melted['year'], errors='coerce')
        df_melted = df_melted.dropna(subset=['year', 'area_raw'])
        df_melted['year'] = df_melted['year'].astype(int)
        all_regions_data.append(df_melted)

    df_all = pd.concat(all_regions_data)
    df_total = df_all.groupby(['year', 'month', 'day'])['area_raw'].sum().reset_index()

    month_map = {
        'january': 1, 'february': 2, 'march': 3, 'april': 4,
        'may': 5, 'june': 6, 'july': 7, 'august': 8,
        'september': 9, 'october': 10, 'november': 11, 'december': 12
    }

    clean_data = []
    for _, row in df_total.iterrows():
        m_str = str(row['month']).strip().lower()
        if m_str not in month_map:
            continue
            
        try:
            y = int(row['year'])
            m = month_map[m_str]  
            d = int(row['day'])
        except ValueError:
            continue

        area_val = float(row['area_raw'])
        if area_val < 1000 and area_val > 0:
            area_val = area_val * 1_000_000
            
        if area_val > 0:
            # the hole around the Pole that the satellite does not see (see pole_hole)
            area_val += pole_hole(y, m, d)
            
            clean_data.append({
                'date': f"{y:04d}-{m:02d}-{d:02d}",
                'year': y,
                'month': m,
                'day': d,
                'area_raw': area_val
            })

    df = pd.DataFrame(clean_data)
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df = df.dropna(subset=['date']).sort_values('date').reset_index(drop=True)

    df['doy'] = df['date'].dt.dayofyear
    df['val_daily'] = df['area_raw']
    
    # STRICT 1-DAY CHECK TO PREVENT GAP LEAKAGE
    df['daily_change'] = df['val_daily'].diff()
    df.loc[df['date'].diff().dt.days != 1, 'daily_change'] = np.nan
    
    df['metric_val'] = df['val_daily']
    
    df = df.dropna(subset=['val_daily']).copy()

    iso_today = datetime.datetime.now().strftime('%Y-%m-%d')
    csv_filename = f"NSIDC_Area_{iso_today}.csv"
    
    df_export = df[['date', 'area_raw']]
    df_export.rename(columns={'area_raw': 'area'}).to_csv(csv_filename, index=False)
    print(f"[NSIDC Area] ✅ Local database updated and saved as: {csv_filename}")
    
    return df, iso_today

def fetch_osisaf_data(metric):
    print(f"\n[OSI SAF {metric}] -> Fetching fresh data from EUMETSAT...")
    raw_text = None
    for url in OSI_SAF_ENDPOINTS[metric]:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15) as response:
                raw_text = response.read().decode('utf-8')
            print(f"  ✅ Successfully downloaded fresh OSI SAF {metric} data.")
            break
        except Exception:
            continue
            
    if not raw_text:
        raise ConnectionError(f"Could not connect to EUMETSAT servers for OSI SAF {metric}.")

    clean_data = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        
        parts = line.split()
        if len(parts) >= 5:
            try:
                year, month, day = int(parts[1]), int(parts[2]), int(parts[3])
                metric_raw = float(parts[4])
                
                if 1970 <= year <= 2050 and metric_raw > -100:  
                    clean_data.append({
                        'date': f"{year:04d}-{month:02d}-{day:02d}", 
                        'year': year,
                        'month': month,
                        'day': day,
                        f'{metric.lower()}_raw': metric_raw
                    })
            except ValueError:
                continue

    df = pd.DataFrame(clean_data)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
    
    df['doy'] = df['date'].dt.dayofyear
    df['val_daily'] = df[f'{metric.lower()}_raw']
    
    # STRICT 1-DAY CHECK TO PREVENT GAP LEAKAGE
    df['daily_change'] = df['val_daily'].diff()
    df.loc[df['date'].diff().dt.days != 1, 'daily_change'] = np.nan
    
    df['metric_val'] = df['val_daily'] 
    
    df = df.dropna(subset=['val_daily']).copy()
    
    iso_today = datetime.datetime.now().strftime('%Y-%m-%d')
    csv_filename = f"OSI_SAF_{metric}_{iso_today}.csv"
    
    df_export = df[['date', f'{metric.lower()}_raw']]
    df_export.rename(columns={f'{metric.lower()}_raw': metric.lower()}).to_csv(csv_filename, index=False)
    print(f"[OSI SAF {metric}] ✅ Local database updated and saved as: {csv_filename}")
    
    return df, iso_today

# ============================================================
# DEEP-DIVE TEXT REPORT
# ============================================================
def generate_text_report(df, iso_today, source_name, metric):
    print(f"[{source_name} {metric}] -> Generating Text Report...")
    latest = df.iloc[-1]
    curr_date = latest['date']
    current_year = curr_date.year
    curr_val = latest['val_daily']
    curr_change = latest['daily_change'] if pd.notna(latest['daily_change']) else 0
    
    total_years_record = df.loc[(df['month'] == curr_date.month) & (df['day'] == curr_date.day), 'year'].nunique()      # the years that have a value for this date (from 3 December 1987 to 12 January 1988 there are none)
    
    yearly_stats = {}
    for y in df['year'].unique():
        df_y = df[df['year'] == y]
        y_max = df_y[(df_y['month'] <= 5)]['val_daily'].max()
        
        df_min_window = df_y[(df_y['month'] >= 8) & (df_y['month'] <= 10)]
        y_min = df_min_window['val_daily'].min()
        y_min_doy = df_min_window.loc[df_min_window['val_daily'].idxmin(), 'doy'] if not df_min_window.empty and pd.notna(y_min) else None
        
        y_val_today_row = df_y[(df_y['month'] == curr_date.month) & (df_y['day'] == curr_date.day)]
        y_val_today = y_val_today_row['val_daily'].iloc[0] if not y_val_today_row.empty else None
        
        if pd.notna(y_max):
            yearly_stats[y] = {'max': y_max, 'min': y_min, 'min_doy': y_min_doy, 'val_today': y_val_today}

    curr_max = yearly_stats.get(current_year, {}).get('max', curr_val)
    curr_loss_to_date = curr_max - curr_val if curr_max else 0

    last_10 = [y for y in range(current_year - 10, current_year) if y in yearly_stats]

    loss_today_terms = [yearly_stats[y]['max'] - yearly_stats[y]['val_today'] for y in last_10 if yearly_stats[y]['val_today']]
    avg_loss_today_10yr = sum(loss_today_terms) / len(loss_today_terms) if loss_today_terms else 0

    total_loss_terms = [yearly_stats[y]['max'] - yearly_stats[y]['min'] for y in last_10 if yearly_stats[y]['min']]
    avg_total_loss_10yr = sum(total_loss_terms) / len(total_loss_terms) if total_loss_terms else 0

    min_doy_terms = [yearly_stats[y]['min_doy'] for y in last_10 if yearly_stats[y]['min_doy']]
    avg_min_doy = sum(min_doy_terms) / len(min_doy_terms) if min_doy_terms else curr_date.dayofyear
    
    pct_season_done = (curr_loss_to_date / avg_total_loss_10yr) * 100 if avg_total_loss_10yr else 0
    days_to_min = round(avg_min_doy) - curr_date.dayofyear
    
    avg_rem_loss_10yr = avg_total_loss_10yr - avg_loss_today_10yr
    proj_min = curr_val - avg_rem_loss_10yr

    all_mins = [(y, yearly_stats[y]['min']) for y in yearly_stats if y < current_year and pd.notna(yearly_stats[y]['min'])]
    all_mins.sort(key=lambda x: x[1])
    record_min_year, record_min_val = all_mins[0]

    proj_rank = 1
    for y, m_val in all_mins:
        if proj_min > m_val:
            proj_rank += 1

    df_today = df[(df['month'] == curr_date.month) & (df['day'] == curr_date.day)].copy()
    last_10_years_today = df_today[(df_today['year'] >= current_year - 10) & (df_today['year'] < current_year)]
    
    avg_change_10yr = last_10_years_today['daily_change'].mean()
    avg_change_10yr = avg_change_10yr if pd.notna(avg_change_10yr) else 0  
    
    # FIXED TIES LOGIC TO MATCH RANKING TABLE
    df_today['rank'] = df_today['val_daily'].rank(ascending=True, method='min')
    curr_rank = int(df_today[df_today['year'] == current_year]['rank'].iloc[0])

    df_curr = df[df['year'] == current_year]
    days_lowest = 0
    for _, row in df_curr.iterrows():
        hist = df[(df['month'] == row['month']) & (df['day'] == row['day'])]
        if not hist.empty:
            rk = hist['val_daily'].rank(ascending=True, method='min')
            cy_rk = rk[hist['year'] == current_year]
            if not cy_rk.empty and cy_rk.iloc[0] == 1:
                days_lowest += 1

    avg_1980s = df_today[(df_today['year'] >= 1980) & (df_today['year'] <= 1989)]['val_daily'].mean()
    avg_1980s = avg_1980s if pd.notna(avg_1980s) else curr_val  
    
    avg_2010s = df_today[(df_today['year'] >= 2010) & (df_today['year'] <= 2019)]['val_daily'].mean()
    avg_2010s = avg_2010s if pd.notna(avg_2010s) else curr_val  
    
    avg_2020s = df_today[(df_today['year'] >= 2020) & (df_today['year'] < curr_date.year)]['val_daily'].mean()
    avg_2020s = avg_2020s if pd.notna(avg_2020s) else curr_val  

    record_low_years = get_record_low_years(df, current_year)
    compare_years = sorted({current_year - 1, current_year - 2, current_year - 3} | record_low_years, reverse=True)
    comparisons = {}
    for y in compare_years:
        hist_row = df_today[df_today['year'] == y]
        if not hist_row.empty:
            comparisons[y] = curr_val - hist_row['val_daily'].iloc[0]

    date_str = curr_date.strftime('%d-%b-%Y')
    
    report = []
    report.append("=" * 24)
    report.append(f"[b]{source_name.upper()} ARCTIC SEA ICE {metric.upper()}[/b]")
    
    if source_name == "NSIDC" and metric == "Area":
        report.append("(5-Day Trailing Average)")
        
    report.append(f"[b]{curr_val:,.0f} KM2 as at {date_str}[/b]")
    report.append("=" * 24)
    report.append("")
    
    curr_change_type = "loss" if curr_change < 0 else "gain"
    avg_change_type = "loss" if avg_change_10yr < 0 else "gain"
    
    diff_change = abs(curr_change - avg_change_10yr)
    
    if curr_change_type == avg_change_type:
        more_less = "less" if abs(curr_change) < abs(avg_change_10yr) else "more"
    else:
        more_less = "more" if curr_change > avg_change_10yr else "less"
        
    report.append(f"* {metric} {curr_change_type} on this day {abs(curr_change)/1000:,.0f}k, which is {diff_change/1000:,.0f} k {more_less} than the average {avg_change_type} on this day (of the last 10 years) of {abs(avg_change_10yr)/1000:,.0f}k,")
    
    diff_loss_to_date = abs(curr_loss_to_date - avg_loss_today_10yr)
    pct_diff_loss = (diff_loss_to_date / avg_loss_today_10yr) * 100 if avg_loss_today_10yr else 0
    more_less_loss = "less" if curr_loss_to_date < avg_loss_today_10yr else "more"
    report.append(f"* {metric} loss from maximum on this date is {curr_loss_to_date/1000:,.0f} k, which is {diff_loss_to_date/1000:,.0f} k, {pct_diff_loss:.1f}% {more_less_loss} than the 10 year average of {avg_loss_today_10yr/1000:,.0f} k.")
    report.append("")
    
    days_low_str = f" {metric} has been lowest for {days_lowest} days so far this year." if days_lowest > 0 else ""
    report.append(f"* {metric} is {get_ordinal(curr_rank)} lowest of the {total_years_record} years with a number for this date.{days_low_str}")
    report.append("")
    
    for yr, diff in comparisons.items():
        comp_word = "MORE" if diff > 0 else "LESS"
        report.append(f"* {metric} is  {abs(diff)/1000:,.0f} k {comp_word} than {yr},")
        
    word_1980s = "MORE" if curr_val > avg_1980s else "LESS"
    word_2010s = "MORE" if curr_val > avg_2010s else "LESS"
    word_2020s = "MORE" if curr_val > avg_2020s else "LESS"
    
    report.append(f"* {metric} is  {abs(curr_val - avg_1980s)/1000:,.0f} k {word_1980s} than the 1980's Average")
    report.append(f"* {metric} is  {abs(curr_val - avg_2010s)/1000:,.0f} k {word_2010s} than the 2010's Average")
    report.append(f"* {metric} is  {abs(curr_val - avg_2020s)/1000:,.0f} k {word_2020s} than the 2020-{curr_date.year - 1} Average.")
    report.append("")
    
    report.append(f"On average {pct_season_done:.1f}% of {metric} losses from maximum to minimum done, and {days_to_min} days to the average date of the minimum.")
    report.append("")
    report.append("Projections. (See Table 4)")
    report.append("")
    
    below_above = "below" if proj_min < record_min_val else "above"
    report.append(f"Average remaining {metric} loss (of the last 10 years) would produce a minimum in September {current_year} of {proj_min/1e6:.2f} million km2, {abs(proj_min - record_min_val)/1e6:.2f} million km2 {below_above} the September {record_min_year} record low minimum of {record_min_val/1e6:.2f} million km2, and {get_ordinal(proj_rank)} lowest of the {total_years_record} years with a number for this date.")
    
    text_output = "\n".join(report)
    print("\n" + text_output + "\n")
    
    txt_filename = f"{source_name}_{metric}_Text_Report_{iso_today}.txt"
    with open(txt_filename, 'w', encoding='utf-8') as f:
        f.write(text_output)
    print(f"[{source_name} {metric}] ✅ Text report saved to: {txt_filename}")

# ============================================================
# CHARTS GENERATION
# ============================================================
def generate_charts(df, source_name, metric):
    curr_date = df.iloc[-1]['date']
    current_year = curr_date.year
    date_formatted = curr_date.strftime('%d-%b-%Y')
    
    title_suffix = " (5-Day Trailing Average)" if source_name == "NSIDC" and metric == "Area" else ""

    df['day_of_year_dt'] = pd.to_datetime('2024-' + df['date'].dt.strftime('%m-%d'), format='%Y-%m-%d', errors='coerce')
    base_dates = pd.date_range("2024-01-01", "2024-12-31")

    # --- DYNAMIC ROLLING WINDOW LOGIC ---
    curr_plot_date = datetime.date(2024, curr_date.month, curr_date.day)
    start_window = curr_plot_date - datetime.timedelta(days=60)
    end_window = curr_plot_date + datetime.timedelta(days=60)

    def decadal_mean(sub_df, value_col):
        avg_series = sub_df.groupby('day_of_year_dt')[value_col].mean()
        avg_df = pd.DataFrame({'date_dt': base_dates}).merge(
            avg_series.rename('val'), left_on='date_dt', right_index=True, how='left')
        return avg_df

    decades = {
        "1980's Average": (1980, 1989, DECADE_COLORS[0]),
        "1990's Average": (1990, 1999, DECADE_COLORS[1]),
        "2000's Average": (2000, 2009, DECADE_COLORS[2]),
        "2010's Average": (2010, 2019, DECADE_COLORS[3]),
        f"2020-{curr_date.year - 1} Average": (2020, curr_date.year - 1, DECADE_COLORS[4]),
    }
    decadal_series = {}
    for label, (start_y, end_y, color) in decades.items():
        dec_df = df[(df['year'] >= start_y) & (df['year'] <= end_y)]
        avg_df = decadal_mean(dec_df, 'val_daily')
        decadal_series[label] = (avg_df['date_dt'], avg_df['val'], color)

    record_low_years = get_record_low_years(df, current_year)
    prev_year = current_year - 1
    key_years = {}
    for i, y in enumerate(sorted(record_low_years)):
        key_years[y] = (RECORD_LOW_PALETTE[i % len(RECORD_LOW_PALETTE)], ':')
    if prev_year not in key_years:
        key_years[prev_year] = (PREV_YEAR_COLOR, '-')

    curr_data = df[df['year'] == current_year].sort_values('day_of_year_dt')

    # --------------------------------------------------------
    # [IMAGE 1] Daily Gain/Loss Waveform
    # --------------------------------------------------------
    print(f"[{source_name} {metric}] -> Generating Image 1: Waveform...")
    plt.figure(figsize=(12, 8))
    ax = plt.gca()
    ax.set_facecolor(CHART_BG)
    
    # Apply dynamic window here
    ax.set_xlim([start_window, end_window])

    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15])); ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))  # same ticks on every chart: 1st and 15th
    avg_df = decadal_mean(df[(df['year'] >= current_year - 10) & (df['year'] < current_year)], 'daily_change')
    plt.plot(avg_df['date_dt'], avg_df['val'], label="Average Daily Change of Last 10 years", color=HEADER_GRADIENT_LINE, linewidth=3)

    # the trend of what the chart shows (60 days either side), not of the whole year: over a year the gains and losses cancel out and the line lies at zero
    valid_avg = avg_df[(avg_df['date_dt'] >= pd.Timestamp(start_window)) & (avg_df['date_dt'] <= pd.Timestamp(end_window))].dropna().copy()
    if len(valid_avg) > 1:
        x_numeric = (valid_avg['date_dt'] - valid_avg['date_dt'].min()).dt.days
        z = np.polyfit(x_numeric, valid_avg['val'], 1)
        p = np.poly1d(z)
        plt.plot(valid_avg['date_dt'], p(x_numeric), label="Trend - Average daily change", color=HEADER_GRADIENT_LINE, linewidth=1, linestyle='--')

    for y, (color, style) in key_years.items():
        year_data = df[df['year'] == y].sort_values('day_of_year_dt')
        if not year_data.empty:
            plt.plot(year_data['day_of_year_dt'], year_data['daily_change'], label=f"Daily Change {y}", color=color, linestyle=style, linewidth=2)

    plt.plot(curr_data['day_of_year_dt'], curr_data['daily_change'], label=f"Daily Change {current_year}", color=NEGATIVE_COLOR, linewidth=3.5, zorder=10)

    plt.axhline(0, color=TEXT_COLOR, linestyle='-', linewidth=1)

    plt.title(f"{source_name} - Arctic Sea Ice {metric}{title_suffix} Daily Gain(+) & Loss(-) in km² | As at {date_formatted}", fontsize=11.5, fontweight='bold', pad=15, color=TEXT_COLOR)
    plt.ylabel("Daily Change (km²)", fontsize=11, color=TEXT_COLOR)

    def plus_minus_format(x, pos):
        if x > 0: return f"+{int(x):,}"
        return f"{int(x):,}"
    plt.gca().yaxis.set_major_formatter(ticker.FuncFormatter(plus_minus_format))
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
    plt.xticks(rotation=45)
    plt.grid(True, linestyle='--', color=GRID_COLOR, alpha=0.6)
    for spine in ax.spines.values():
        spine.set_color(GRID_COLOR)

    plt.legend(loc='lower center', bbox_to_anchor=(0.5, -0.22), ncol=4, fontsize=9, frameon=False, labelcolor=TEXT_COLOR)
    plt.tight_layout()

    fig = plt.gcf()
    fig.canvas.draw()
    for tick in ax.yaxis.get_major_ticks():
        if tick.get_loc() < 0:
            tick.label1.set_color(NEGATIVE_COLOR)

    chart1_filename = f"{source_name} {metric} 1.png"
    plt.savefig(chart1_filename, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"[{source_name} {metric}] ✅ Saved: {chart1_filename}")

    # --------------------------------------------------------
    # [IMAGE 2] Melt Season Decadal Overlay
    # --------------------------------------------------------
    print(f"[{source_name} {metric}] -> Generating Image 2: Seasonal Overlay...")
    plt.figure(figsize=(12, 8))
    ax = plt.gca()
    ax.set_facecolor(CHART_BG)
    
    # Apply dynamic window here as well
    ax.set_xlim([start_window, end_window])

    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15])); ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))  # same ticks on every chart: 1st and 15th
    for label, (x_dates, y_vals, color) in decadal_series.items():
        plt.plot(x_dates, y_vals, label=label, color=color, linewidth=2.5)

    for y, (color, style) in key_years.items():
        year_data = df[df['year'] == y].sort_values('day_of_year_dt')
        if not year_data.empty:
            plt.plot(year_data['day_of_year_dt'], year_data['val_daily'], label=str(y), color=color, linestyle=style, linewidth=2)

    # Range shadow: lowest and highest of every earlier year, day by day (added at Freegrass's request, 21 Dec 2026)
    _past = df[df['year'] < current_year].groupby('day_of_year_dt')['val_daily'].agg(['min', 'max']).sort_index()
    _past['min'] = _past['min'].rolling(7, center=True, min_periods=1).min()
    _past['max'] = _past['max'].rolling(7, center=True, min_periods=1).max()
    plt.fill_between(_past.index, _past['min'], _past['max'], color="#c7e3ef", linewidth=0, zorder=0, label="Range of all earlier years")
    plt.plot(curr_data['day_of_year_dt'], curr_data['val_daily'], label=f"{current_year}", color=NEGATIVE_COLOR, linewidth=3.5, zorder=10)

    plt.title(f"{source_name} Arctic Sea Ice {metric}{title_suffix} in km² | As at {date_formatted}", fontsize=12, fontweight='bold', pad=15, color=TEXT_COLOR)
    plt.ylabel(f"{metric} (km²)", fontsize=12, color=TEXT_COLOR)
    plt.gca().yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, p: format(int(x), ',')))
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
    plt.gca().xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15]))
    plt.grid(True, linestyle='--', color=GRID_COLOR, alpha=0.6)
    for spine in ax.spines.values():
        spine.set_color(GRID_COLOR)

    plt.legend(loc='lower center', bbox_to_anchor=(0.5, -0.22), ncol=5, fontsize=9, frameon=False, labelcolor=TEXT_COLOR)
    plt.tight_layout()

    chart2_filename = f"{source_name} {metric} 2.png"
    plt.savefig(chart2_filename, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"[{source_name} {metric}] ✅ Saved: {chart2_filename}")

# ============================================================
# TABLE 1: ARCTIC RANKING TABLE [IMAGE 3]
# ============================================================
def generate_ranking_table(df, source_name, metric):
    print(f"[{source_name} {metric}] -> Generating Image 3: Ranking Table...")
    curr_date = df.iloc[-1]['date']
    df_today = df[(df['month'] == curr_date.month) & (df['day'] == curr_date.day)].copy()
    df_today = df_today.sort_values('year').reset_index(drop=True)
    df_today['rank'] = df_today['metric_val'].rank(ascending=True, method='min').astype(int)
    
    title_suffix = " (5-Day Trailing Average)" if source_name == "NSIDC" and metric == "Area" else ""

    curr_row = df_today[df_today['year'] == curr_date.year]
    if curr_row.empty:
        print(f"[{source_name} {metric}] [!] Warning: no data for today's date in the current year -- skipping ranking table.")
        return
    curr_val = curr_row['metric_val'].iloc[0]
    curr_rk = int(curr_row['rank'].iloc[0])
    
    decades = [
        ("1980's Average", 1980, 1989),
        ("1990's Average", 1990, 1999),
        ("2000's Average", 2000, 2009),
        ("2010's Average", 2010, 2019),
        (f"2020-{curr_date.year - 1} Average", 2020, curr_date.year - 1),
    ]
    
    table_data = []
    table_data.append([f"{metric} at {curr_date.strftime('%d %b %Y')}", f"{curr_val:,.0f}", "", "", str(curr_rk)])
    
    n_decade_rows = 0
    for label, start_y, end_y in decades:
        dec_df = df_today[(df_today['year'] >= start_y) & (df_today['year'] <= end_y)]
        if not dec_df.empty:
            avg_val = dec_df['metric_val'].mean()
            if pd.isna(avg_val): continue
            diff = curr_val - avg_val
            diff_pct = (diff / avg_val) * 100 if avg_val != 0 else 0
            table_data.append([label, f"{avg_val:,.0f}", f"{diff:+,.0f}", f"{diff_pct:+.1f}%", ""])
            n_decade_rows += 1

    for _, row in df_today[df_today['year'] >= 2000].iterrows():
        yr = int(row['year'])
        val = row['metric_val']
        diff = curr_val - val
        diff_pct = (diff / val) * 100 if val != 0 else 0
        rk = int(row['rank'])
        
        diff_str = f"{diff:+,.0f}" if yr != curr_date.year else ""
        pct_str = f"{diff_pct:+.1f}%" if yr != curr_date.year else ""
        table_data.append([str(yr), f"{val:,.0f}", diff_str, pct_str, str(rk)])

    n_rows = len(table_data)            
    fig_w = 11.5
    row_h_in = 0.305                    
    header_h_in = 0.62                  
    title_h_in = 0.55                   
    fig_h = title_h_in + header_h_in + n_rows * row_h_in + 0.15  

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.axis('off')
    fig.patch.set_facecolor('white')
    top_frac = 1 - (title_h_in / fig_h)
    fig.subplots_adjust(left=0.01, right=0.99, top=top_frac, bottom=0.01)

    title_text = f"{source_name} Arctic Sea Ice {metric}{title_suffix} as at {curr_date.strftime('%d %b %Y')} in KM2: {curr_val:,.0f}"
    
    col_labels = [
        "Year(s)", 
        f"{metric} that year\non that date\n(km²)", 
        "Current Year greater (+)\nor less (-) than previous\n(km²)", 
        "Percent (%)\nVariation", 
        "RANK\n(1 = lowest)"
    ]
    
    col_widths = [0.22, 0.19, 0.30, 0.15, 0.14]
    
    tb = ax.table(cellText=table_data, colLabels=col_labels, colWidths=col_widths,
                  loc='center', cellLoc='center', bbox=[0, 0, 1, 1])
    tb.auto_set_font_size(False)
    tb.set_fontsize(10)

    header_h_frac = header_h_in / fig_h / top_frac  

    for (row_idx, col_idx), cell in tb.get_celld().items():
        _style_common(cell)
        cell_text = cell.get_text().get_text().strip()
        
        if row_idx == 0:
            cell.set_facecolor(HEADER_GRADIENT)
            cell.set_text_props(weight='bold', color=TEXT_COLOR, fontsize=10.5)
            cell.set_height(header_h_frac)   
            continue

        cell.set_facecolor(WHITE if row_idx % 2 == 1 else ROW_LIGHT)

        if row_idx == 1:
            cell.set_facecolor(HIGHLIGHT)
            cell.set_text_props(weight='bold')
        elif 2 <= row_idx <= 1 + n_decade_rows:
            cell.set_facecolor(ROW_LIGHT)
            
        if row_idx > 0 and table_data[row_idx - 1][0] == str(curr_date.year):
            cell.set_facecolor(HIGHLIGHT)
            cell.set_text_props(weight='bold')
            
        if col_idx in [2, 3] and row_idx > 0:
            if cell_text.startswith('-'):
                cell.get_text().set_color(NEGATIVE_COLOR)
            elif cell_text.startswith('+') and cell_text not in ('+0', '+0.0%'):
                cell.get_text().set_color(POSITIVE_COLOR)

    fig.suptitle(title_text, fontsize=13, fontweight='bold', y=0.985,
                 backgroundcolor=HIGHLIGHT, color=TEXT_COLOR)
    
    
    out_img = f"{source_name} {metric} 3.png"
    fig.text(0.98, 0.985, "By Gerontocrat", ha='right', va='top', fontsize=9, style='italic', color=TEXT_COLOR, bbox=dict(facecolor='white', edgecolor='none', alpha=0.75, pad=3))
    plt.savefig(out_img, dpi=200, bbox_inches='tight', pad_inches=0.15, facecolor='white')
    plt.close()
    print(f"[{source_name} {metric}] ✅ Saved: {out_img}")

# ============================================================
# TABLE 2: ARCTIC PROJECTION TABLE [IMAGE 4]
# ============================================================
def generate_projection_table(df, source_name, metric):
    print(f"[{source_name} {metric}] -> Generating Image 4: Projection Table...")
    curr_date = df.iloc[-1]['date']
    current_year = curr_date.year
    title_suffix = " (5-Day Trailing Average)" if source_name == "NSIDC" and metric == "Area" else ""

    curr_row = df[(df['month'] == curr_date.month) & (df['day'] == curr_date.day) & (df['year'] == current_year)]
    if curr_row.empty:
        print(f"[{source_name} {metric}] [!] Warning: no data for today's date in the current year -- skipping projection table.")
        return
        
    curr_area_m = curr_row['metric_val'].iloc[0] / 1e6
    hist_records = []
    
    for y in range(current_year - 15, current_year):
        df_y = df[df['year'] == y].copy()
        if df_y.empty:
            continue
            
        max_area_m = df_y['metric_val'].max() / 1e6
        df_melt = df_y[(df_y['month'] >= 8) & (df_y['month'] <= 10)]
        if df_melt.empty:
            continue
            
        min_row = df_melt.loc[df_melt['metric_val'].idxmin()]
        min_area_m = min_row['metric_val'] / 1e6
        min_date = min_row['date']
        
        hist_today_row = df_y[(df_y['month'] == curr_date.month) & (df_y['day'] == curr_date.day)]
        if hist_today_row.empty:
            continue
            
        hist_today_area_m = hist_today_row['metric_val'].iloc[0] / 1e6
        remaining_loss = hist_today_area_m - min_area_m
        area_loss_to_date = max_area_m - hist_today_area_m
        days_to_min = (min_date - hist_today_row['date'].iloc[0]).days      # the real days of that year
        
        hist_records.append({
            'year': f"{y}", 'rem_loss': remaining_loss, 'hist_today_area': hist_today_area_m,
            'min_area': min_area_m, 'max_area': max_area_m, 'loss_to_date': area_loss_to_date,
            'min_date': min_date.strftime('%d-%b'), 'days_to_min': days_to_min, 'doy': min_date.dayofyear
        })

    df_proj = pd.DataFrame(hist_records)
    if df_proj.empty:
        return
        
    avg_10yr_loss = df_proj.tail(10)['rem_loss'].mean()
    avg_5yr_loss = df_proj.tail(5)['rem_loss'].mean()
    avg_10yr_loss_to_date = df_proj.tail(10)['loss_to_date'].mean()
    record_low_years = set(df_proj.nsmallest(N_RECORD_LOW_YEARS, 'min_area')['year'])
    
    table_rows = []

    def usual(rows):
        """The average date of the minimum, and the days until then, the same way as in the report."""
        n = round(rows['doy'].mean())
        return [(datetime.date(curr_date.year, 1, 1) + datetime.timedelta(days=n - 1)).strftime('%d-%b'), f"{n - curr_date.dayofyear}"]
    
    res_2026_min = curr_area_m - avg_10yr_loss
    table_rows.append([
        "Last 10 Years Average", f"- {avg_10yr_loss:.2f}", "+ 0.0%", f"{res_2026_min:.2f}",
        f"- {avg_10yr_loss_to_date:.2f}", f"{curr_area_m:.2f}", f"{df_proj.tail(10)['min_area'].mean():.2f}",
        *usual(df_proj.tail(10))
    ])
    
    var_5yr = ((avg_5yr_loss - avg_10yr_loss) / avg_10yr_loss) * 100 if avg_10yr_loss != 0 else 0
    res_2026_min_5yr = curr_area_m - avg_5yr_loss
    table_rows.append([
        "Last 5 Years Average", f"- {avg_5yr_loss:.2f}", f"{var_5yr:+.1f}%", f"{res_2026_min_5yr:.2f}",
        f"- {df_proj.tail(5)['loss_to_date'].mean():.2f}", f"{curr_area_m:.2f}", f"{df_proj.tail(5)['min_area'].mean():.2f}",
        *usual(df_proj.tail(5))
    ])
    
    for _, r in df_proj.iterrows():
        rem_l = r['rem_loss']
        var_pct = ((rem_l - avg_10yr_loss) / avg_10yr_loss) * 100 if avg_10yr_loss != 0 else 0
        table_rows.append([
            r['year'], f"- {rem_l:.2f}", f"{var_pct:+.1f}%", f"{curr_area_m - rem_l:.2f}",
            f"- {r['loss_to_date']:.2f}", f"{r['hist_today_area']:.2f}", f"{r['min_area']:.2f}", r['min_date'], f"{r['days_to_min']}"
        ])

    table_rows.append([f"{current_year} Season", "", "", "", "", f"{curr_area_m:.2f}", "", "", ""])

    last_10 = df_proj.tail(10)
    min_loss_row = last_10.loc[last_10['rem_loss'].idxmin()]
    max_loss_row = last_10.loc[last_10['rem_loss'].idxmax()]
    
    table_rows.append([
        "Smallest loss (10 years)", f"- {min_loss_row['rem_loss']:.2f}", "Min Loss", f"{curr_area_m - min_loss_row['rem_loss']:.2f}",
        f"- {min_loss_row['loss_to_date']:.2f}", f"{min_loss_row['hist_today_area']:.2f}", f"{min_loss_row['min_area']:.2f}", min_loss_row['min_date'], f"{min_loss_row['days_to_min']}"
    ])
    table_rows.append([
        "Largest loss (10 years)", f"- {max_loss_row['rem_loss']:.2f}", "Max Loss", f"{curr_area_m - max_loss_row['rem_loss']:.2f}",
        f"- {max_loss_row['loss_to_date']:.2f}", f"{max_loss_row['hist_today_area']:.2f}", f"{max_loss_row['min_area']:.2f}", max_loss_row['min_date'], f"{max_loss_row['days_to_min']}"
    ])

    n_rows = len(table_rows)
    fig_w = 15.5
    row_h_in = 0.34
    header_h_in = 0.62
    bar_pad_in = 0.05
    banner_bar1_h_in = 0.42   
    banner_bar2_h_in = 0.42   
    title_h_in = bar_pad_in * 3 + banner_bar1_h_in + banner_bar2_h_in
    fig_h = title_h_in + header_h_in + n_rows * row_h_in + 0.15

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.axis('off')
    fig.patch.set_facecolor('white')
    top_frac = 1 - (title_h_in / fig_h)
    fig.subplots_adjust(left=0.01, right=0.99, top=top_frac, bottom=0.01)
    
    date_formatted = curr_date.strftime('%d-%b-%Y')
    banner_title = f"{source_name} - Arctic Sea Ice{title_suffix} - projections of the September {current_year} Minimum - in km2 million"
    sub_title = f"{metric} As at {date_formatted}: {curr_area_m:.2f} M km2 | Average melt to date: {avg_10yr_loss_to_date:.2f} M km2"
    
    col_labels = [
        "Outcomes\nfrom last 10\nyears", 
        "Remaining\nLoss\n(M km²)", 
        "% Variation\nfrom 10 yr\naverage", 
        f"Resulting\n{current_year} min\n(M km²)", 
        f"{metric} Loss\nto date\n(M km²)", 
        f"{metric} as at\n{curr_date.strftime('%d-%b')}\n(M km²)", 
        "Minimum that\nyear\n(M km²)", 
        "Date of\nMinimum", 
        "Days to\nMinimum"
    ]
    
    col_widths = [0.16, 0.10, 0.11, 0.12, 0.10, 0.10, 0.10, 0.075, 0.075]
    
    tb = ax.table(cellText=table_rows, colLabels=col_labels, colWidths=col_widths,
                  loc='center', cellLoc='center', bbox=[0, 0, 1, 1])
    tb.auto_set_font_size(False)
    tb.set_fontsize(10)

    header_h_frac = header_h_in / fig_h / top_frac

    for (row_idx, col_idx), cell in tb.get_celld().items():
        _style_common(cell)
        cell_text = cell.get_text().get_text().strip()
        
        if row_idx == 0:
            cell.set_facecolor(HEADER_GRADIENT)
            cell.set_text_props(weight='bold', color=TEXT_COLOR, fontsize=10.5)
            cell.set_height(header_h_frac)
            continue

        cell.set_facecolor(WHITE if row_idx % 2 == 1 else ROW_LIGHT)
        row_label = table_rows[row_idx - 1][0]

        if row_label in record_low_years:
            cell.set_facecolor(HIGHLIGHT)
        elif "Smallest" in row_label:
            cell.set_facecolor(MIN_TINT)
        elif "Largest" in row_label:
            cell.set_facecolor(MAX_TINT)
        elif "Season" in row_label:
            cell.set_facecolor(HIGHLIGHT)
            cell.set_text_props(weight='bold')
                
        if col_idx == 2 and row_idx > 0:
            if cell_text.startswith('-'):
                cell.get_text().set_color(NEGATIVE_COLOR)
            elif cell_text.startswith('+') and cell_text != '+ 0.0%':
                cell.get_text().set_color(POSITIVE_COLOR)

    def _y_frac(inches):
        return inches / fig_h

    bar1_bottom_in = fig_h - bar_pad_in - banner_bar1_h_in
    bar2_bottom_in = bar1_bottom_in - bar_pad_in - banner_bar2_h_in

    fig.add_artist(Rectangle((0.01, _y_frac(bar1_bottom_in)), 0.98, _y_frac(banner_bar1_h_in),
                              transform=fig.transFigure, facecolor=HEADER_GRADIENT,
                              edgecolor='none', zorder=1))
    fig.text(0.5, _y_frac(bar1_bottom_in + banner_bar1_h_in / 2), banner_title,
             ha='center', va='center', fontsize=12, fontweight='bold', color=TEXT_COLOR, zorder=2)

    fig.add_artist(Rectangle((0.01, _y_frac(bar2_bottom_in)), 0.98, _y_frac(banner_bar2_h_in),
                              transform=fig.transFigure, facecolor=HIGHLIGHT,
                              edgecolor='none', zorder=1))
    fig.text(0.5, _y_frac(bar2_bottom_in + banner_bar2_h_in / 2), sub_title,
             ha='center', va='center', fontsize=12, fontweight='bold', color=TEXT_COLOR, zorder=2)
    

    out_img = f"{source_name} {metric} 4.png"
    fig.text(0.98, 0.985, "By Gerontocrat", ha='right', va='top', fontsize=9, style='italic', color=TEXT_COLOR, bbox=dict(facecolor='white', edgecolor='none', alpha=0.75, pad=3))
    plt.savefig(out_img, dpi=200, bbox_inches='tight', pad_inches=0.15, facecolor='white')
    plt.close()
    print(f"[{source_name} {metric}] ✅ Saved: {out_img}")

# ============================================================
# MASTER EXECUTION
# ============================================================
def main():
    print("=" * 60)
    print("  ARCTIC SEA ICE MASTER MULTI-ENGINE GENERATOR (MELT EDITION)")
    print("=" * 60)
    
    # 1. Process NSIDC Extent
    df_nsidc, iso_today_nsidc = fetch_nsidc_data()
    print(f"[NSIDC Extent] -> Target Date in Database: {df_nsidc.iloc[-1]['date'].strftime('%Y-%m-%d')}\n")
    generate_text_report(df_nsidc, iso_today_nsidc, "NSIDC", "Extent")
    generate_charts(df_nsidc, "NSIDC", "Extent")
    generate_ranking_table(df_nsidc, "NSIDC", "Extent")
    generate_projection_table(df_nsidc, "NSIDC", "Extent")
    print("-" * 60)

    # 2. Process NSIDC Area
    df_nsidc_area, iso_today_nsidc_area = fetch_nsidc_area_data()
    print(f"[NSIDC Area] -> Target Date in Database: {df_nsidc_area.iloc[-1]['date'].strftime('%Y-%m-%d')}\n")
    generate_text_report(df_nsidc_area, iso_today_nsidc_area, "NSIDC", "Area")
    generate_charts(df_nsidc_area, "NSIDC", "Area")
    generate_ranking_table(df_nsidc_area, "NSIDC", "Area")
    generate_projection_table(df_nsidc_area, "NSIDC", "Area")
    print("-" * 60)

    # 3. Process OSI SAF Extent & Area
    for metric in ["Extent", "Area"]:
        df_os, iso_today_os = fetch_osisaf_data(metric)
        print(f"[OSI SAF {metric}] -> Target Date in Database: {df_os.iloc[-1]['date'].strftime('%Y-%m-%d')}\n")
        generate_text_report(df_os, iso_today_os, "OSI SAF", metric)
        generate_charts(df_os, "OSI SAF", metric)
        generate_ranking_table(df_os, "OSI SAF", metric)
        generate_projection_table(df_os, "OSI SAF", metric)
        print("-" * 60)
        
    print("✅ ALL TASKS COMPLETED SUCCESSFULLY FOR ALL SOURCES & METRICS.")
    print("=" * 60)

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print("\n[!] AN UNEXPECTED FATAL ERROR OCCURRED:")
        traceback.print_exc()