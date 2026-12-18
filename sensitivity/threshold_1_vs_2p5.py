# -*- coding: utf-8 -*-
"""
Detection skill (CSI, POD, FAR, FBI) at 1.0 vs 2.5 mm/day, for the reviewer
request: "report the size of the changes ... ranges of changes in CSI, POD,
FAR and FBI; a small supplementary table comparing results under 1 and 2.5".

Two contingency-table definitions are computed:
  - 'station_class': the definition in Station._detection_capability, which
    produced outputs/station_metrics_1mm_clipped.parquet (gauge rain = obs > 0,
    threshold applied to the product only). Checked against the parquet below.
  - 'symmetric': threshold applied to both gauge and product
    (rain day = P >= threshold), as written in the revised methods text.

Outputs (repo/outputs/):
  threshold_1_vs_2p5_per_station.csv   one row per station x product x definition x threshold
  threshold_1_vs_2p5_summary.csv       network median (IQR) per product + change 1.0 -> 2.5
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

repoDir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repoDir))   # the pickle needs precipitation_core

data_pklFN = repoDir / 'datasets/data_locked_loaded_clipped_fixed.pkl'
parquetFN = repoDir / 'outputs/station_metrics_1mm_clipped.parquet'
outDir = repoDir / 'outputs'

PRODUCTS = ['rawGPM', 'gwrGPM', 'expGPM', 'rain4pe', 'PISCO']
DISPLAY = {'rawGPM': 'GPM-IMERGF', 'gwrGPM': 'GPM-GWR', 'expGPM': 'GPM-EXP',
           'rain4pe': 'Rain4PE', 'PISCO': 'PISCO'}
THRESHOLDS = [1.0, 2.5]
START, END = '2005-01-01', '2018-12-31'
METRICS = ['csi', 'pod', 'far', 'fbi']


def prep_series(df, col):
    df = df.copy()
    df.index = pd.to_datetime(df.index, format='%Y-%m-%d %H:%M:%S', errors='coerce')
    return df.loc[START:END, col]


def contingency(obs, sim, thr, definition):
    if definition == 'station_class':
        # Exactly as Station._detection_capability (no NaN masking there either:
        # NaN comparisons are False, so NaN days fall out of every category)
        h = ((obs > 0) & (sim >= thr)).sum()
        f = ((obs == 0) & (sim >= thr)).sum()
        m = ((obs > 0) & (sim <= thr)).sum()
    else:
        mask = obs.notna() & sim.notna()
        o, s = obs[mask], sim[mask]
        h = ((o >= thr) & (s >= thr)).sum()
        f = ((o < thr) & (s >= thr)).sum()
        m = ((o >= thr) & (s < thr)).sum()
    return h, f, m


def scores(h, f, m):
    pod = h / (h + m) if (h + m) else np.nan
    far = f / (h + f) if (h + f) else np.nan
    fbi = (h + f) / (h + m) if (h + m) else np.nan
    csi = h / (h + f + m) if (h + f + m) else np.nan
    return dict(csi=csi, pod=pod, far=far, fbi=fbi)


with open(data_pklFN, 'rb') as fh:
    final_data = pickle.load(fh)

rows = []
for name, st in final_data.items():
    obs = prep_series(st.data, 'Precipitation')
    for prod in PRODUCTS:
        sim = prep_series(getattr(st, prod), 'precipitationCal')
        for definition in ('station_class', 'symmetric'):
            for thr in THRESHOLDS:
                rows.append(dict(station=name, product=prod, definition=definition,
                                 threshold=thr, **scores(*contingency(obs, sim, thr, definition))))
res = pd.DataFrame(rows)
res.to_csv(outDir / 'threshold_1_vs_2p5_per_station.csv', index=False)

# --- Which definition reproduces the manuscript parquet at 1.0 mm? ---
try:
    import geopandas as gpd
    pq = gpd.read_parquet(parquetFN).set_index('station')
    print('Max |difference| vs parquet at 1.0 mm (POD/FAR/FBI):')
    for definition in ('station_class', 'symmetric'):
        sub = res[(res.definition == definition) & (res.threshold == 1.0)]
        diffs = []
        for prod in PRODUCTS:
            s = sub[sub['product'] == prod].set_index('station')
            for met in ('pod', 'far', 'fbi'):
                diffs.append((s[met] - pq.loc[s.index, f'{met}_{prod}']).abs().max())
        print(f'  {definition:14s}: {np.nanmax(diffs):.2e}')
except Exception as e:  # parquet check is a sanity check only
    print(f'Parquet check skipped: {e}')

# --- Summary: network median [IQR] per threshold and per-station change ---
wide = res.pivot_table(index=['definition', 'product', 'station'], columns='threshold', values=METRICS)
summary = []
for (definition, prod), g in wide.groupby(level=[0, 1]):
    row = dict(definition=definition, product=DISPLAY[prod])
    for met in METRICS:
        a, b = g[(met, 1.0)], g[(met, 2.5)]
        d = b - a
        row[f'{met}_1.0_median'] = a.median()
        row[f'{met}_2.5_median'] = b.median()
        row[f'{met}_delta_median'] = d.median()
        row[f'{met}_delta_min'] = d.min()
        row[f'{met}_delta_max'] = d.max()
    summary.append(row)
summary = pd.DataFrame(summary)
order = {DISPLAY[p]: i for i, p in enumerate(PRODUCTS)}
summary = summary.sort_values(['definition', 'product'], key=lambda c: c.map(order) if c.name == 'product' else c)
summary.to_csv(outDir / 'threshold_1_vs_2p5_summary.csv', index=False)

pd.set_option('display.width', 250, 'display.max_columns', 50)
for definition in ('station_class', 'symmetric'):
    print(f'\n=== {definition}: network median at 1.0 -> 2.5 mm (median change; station range of change) ===')
    s = summary[summary.definition == definition]
    for _, r in s.iterrows():
        txt = '  '.join(f"{m.upper()} {r[f'{m}_1.0_median']:.2f}->{r[f'{m}_2.5_median']:.2f} "
                        f"({r[f'{m}_delta_median']:+.2f}; {r[f'{m}_delta_min']:+.2f}..{r[f'{m}_delta_max']:+.2f})"
                        for m in METRICS)
        print(f"{r['product']:11s} {txt}")
