# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Research code for a manuscript (HESS submission, under revision) evaluating daily gridded precipitation products against ANA rain-gauge stations in the Peruvian Andes, 2005-01-01 to 2018-12-31. Not a package: there is no build, lint, or test suite. Work is done by running individual Python scripts (Spyder/VS Code style, often cell-by-cell). Environment is conda; pinned deps are in `requirements.txt`, but scripts also need `seaborn`, `scipy`, and `pyarrow`, which it doesn't list.

Run a figure script from the repo root:

```powershell
python final_graphs/fig_3_taylor.py
```

## Products and naming (important)

Five simulated products are compared to the observed gauge series. Internal codes are used as `Station` attribute names **and** as GeoParquet column suffixes, so never rename them:

| Code | Display name | Meaning |
|---|---|---|
| `rawGPM` | GPM-IMERGF | raw GPM IMERG |
| `gwrGPM` | GPM-GWR | GPM downscaled, geographically weighted regression |
| `expGPM` | GPM-EXP | GPM downscaled, exponential (NDVI) regression |
| `rain4pe` | Rain4PE | |
| `PISCO` | PISCO | |

Observed gauge data is the attribute `data` (column `Precipitation`); simulated products use column `precipitationCal`. `final_graphs/configurations.py` is the single source of truth for display names, plot order, Okabe-Ito colors, markers, metric lists, and the GeoParquet column scheme. Figure scripts must import from it, not hardcode names or colors.

## Data pipeline

1. `precipitation_core.py`: defines `Station` (parses ANA `.xlsx` files and holds lat/lon/alt, `data`, and one DataFrame per product) plus metric methods: `_performance` (PBIAS, MAE, RMSE, r, KGE), `_detection_capability` (FBI, FAR, POD, ACC at a threshold), `_extreme_indices` (ETCCDI-style CDD, CWD, R10, R20, R95p, R99p). Stations are kept in a `dict[name -> Station]`.
2. `loader/load_datasets.py`: extracts the nearest grid cell per station from each product's NetCDF and attaches it to the Station objects. Source NetCDFs live outside the repo.
3. Pickles in `datasets/` hold the whole station dict. Loading them requires `precipitation_core` to be importable (figure scripts add the repo root to `sys.path` for this). Lineage: `data_locked_loaded.pkl` → `negative_values_clip.py` (clips negatives to 0) → `data_locked_loaded_clipped.pkl` → `sensitivity/pisco_fix_dates.py` (rebuilds PISCO with the corrected date index) → **`data_locked_loaded_clipped_fixed.pkl`, the current canonical dataset** (the only one committed).
4. `analysis_class.py`: `Generator(load_data_path, min_range, max_range, min_threshold)` loads a pickle and computes per-station stats for every product into `stats<code>_dict` / `extremeIndices<code>` attributes; `join_stats`, `geo_summary`, etc. build DataFrames from them. `core_analysis.py` is an exploratory driver around it.
5. `sensitivity/analysis_to_geoparquet.py` runs `Generator` on the canonical pickle with a unified 1.0 mm/day threshold and writes **`outputs/station_metrics_1mm_clipped.parquet`**: one row per station, columns `{metric}_{code}`, plus `{index}_Observed` for extreme indices, `station`, `lat`, `lon`, `alt`, `geometry`.
6. `final_graphs/fig_*.py` produce the manuscript figures into `graphs/` (figure number in filename = manuscript figure). They read either the parquet (metrics, maps, boxplots, elevation) or the pickle directly (Taylor diagram, extreme indices and time series).

`sensitivity/` holds reviewer-response analyses (1.0 vs 2.5 mm threshold sweep, PISCO lag diagnostics, peak/false-alarm/totals tests, etc.).

## Gotchas

- **Two diverging copies of the core modules.** `sensitivity/analysis_class.py` has the `wet_threshold` patch (CDD/CWD use the same threshold as the detection stats); the root `analysis_class.py` does not. Scripts in `sensitivity/` do `from analysis_class import *` and pick up whichever copy is on the path. The parquet must be built with the patched copy. `sensitivity/precipitation_core.py` duplicates the root one.
- Docstrings claim a "symmetric threshold" fix in `_detection_capability`, but both copies still classify observed rain as `obs > 0` and apply the threshold only to the simulated series. Check before relying on that claim.
- **Hardcoded absolute paths.** Older scripts (`loader/`, `negative_values_clip.py`, `final_plots.py`, most of `sensitivity/`, and the non-`fig_*` scripts in `final_graphs/`) set `wkDir` to a collaborator's machine (`C:\Users\jvila\...` or `C:\Users\joset\...`) and often `os.chdir` into it. The newer `final_graphs/fig_*.py` scripts resolve paths from `Path(__file__).parents[1]`; follow that pattern when editing or adding scripts.
- `final_graphs/*.py` import `configurations` as a top-level module, which works because the script's own directory is on `sys.path` when run directly.
- Date indexes in the pickles are not always `DatetimeIndex`; code re-parses them with `pd.to_datetime(..., format='%Y-%m-%d %H:%M:%S', errors='coerce')` before slicing.
- `.gitignore` excludes `*.csv`, `*.xlsx`, and the intermediate pickles, so raw ANA station files and CSV outputs are not in the repo.
