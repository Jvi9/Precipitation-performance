# Evaluation of NDVI-Based Downscaled Precipitation Datasets in the Peruvian Andes

This repository holds the code and processed data for the manuscript:

> **Evaluation of NDVI-Based downscaled precipitation datasets in the Peruvian Andes**
> Jose P. Terán<sup>1,\*</sup>, Jhon Vila<sup>2,\*</sup>, Juan García-Quijano<sup>3</sup>, Anne Gobin<sup>2</sup>
>
> <sup>1</sup> Department of Water and Climate, Vrije Universiteit Brussel, Brussels, 1050, Belgium
> <sup>2</sup> Department of Earth and Environmental Sciences, KU Leuven, Leuven, 3000, Belgium
> <sup>3</sup> Hydrology and Water Management, WSP, Miraflores, Lima, Perú
>
> <sup>\*</sup> These authors contributed equally.

The study compares five daily gridded precipitation products with ANA rain-gauge stations in the Peruvian Andes from 2005-01-01 to 2018-12-31. It looks at continuous statistics, rain/no-rain detection skill, ETCCDI-style extreme indices, and how performance changes with elevation.

## Datasets

| Code (in scripts) | Name in figures | Description |
|---|---|---|
| `data` | Observed | ANA (Autoridad Nacional del Agua) rain-gauge stations |
| `rawGPM` | GPM-IMERGF | NASA GPM IMERG Final Run, raw |
| `gwrGPM` | GPM-GWR | GPM IMERG downscaled with geographically weighted regression |
| `expGPM` | GPM-EXP | GPM IMERG downscaled with exponential (NDVI) regression |
| `rain4pe` | Rain4PE | Rainfall estimates for Peru |
| `PISCO` | PISCO | Peruvian Interpolated data of SENAMHI's Climatological and Hydrological Observations |

The codes are used as attribute names in the `Station` objects and as column suffixes in the GeoParquet file. Display names, plot order, colors and markers are defined in `final_graphs/configurations.py`.

## Repository structure

```
Precipitation-performance/
├── precipitation_core.py        # Station class: parses ANA files, metrics (performance, detection, extremes)
├── analysis_class.py            # Generator: computes per-station stats for every product
├── core_analysis.py             # Exploratory analysis driver
├── negative_values_clip.py      # Clips negative values in the products to 0
├── loader/
│   └── load_datasets.py         # Extracts the nearest grid cell per station from each product's NetCDF
├── datasets/                    # Pickled station dictionaries
│   ├── data_locked_loaded_clipped_fixed.pkl   # Canonical dataset (clipped, PISCO dates fixed)
│   └── gb_stations_data.pkl
├── outputs/
│   ├── station_metrics_1mm_clipped.parquet    # Per-station metrics for all products (1.0 mm/day threshold)
│   └── threshold_1_vs_2p5.md                  # 1.0 vs 2.5 mm/day threshold check
├── final_graphs/                # Manuscript figure scripts
│   ├── configurations.py        # Shared names, colors, markers, metric lists
│   ├── fig_3_taylor.py          # Fig. 3  Taylor diagram
│   ├── fig_4_boxplot_stat.py    # Fig. 4  Continuous metrics
│   ├── fig_5_winner_map_stat.py # Fig. 5  Best product per station (r, PBIAS)
│   ├── fig_6_boxplot.py         # Fig. 6  Categorical (detection) metrics
│   ├── fig_7_winner_map_det.py  # Fig. 7  Best product per station (CSI, FBI)
│   ├── fig_8_elevation.py       # Fig. 8  Continuous metrics vs elevation (+ Annex 2)
│   ├── fig_9_elevation.py       # Fig. 9  Categorical metrics vs elevation
│   ├── fig_10_extreme_indices.py    # Fig. 10 Extreme indices
│   ├── fig_11_extreme_timeseries.py # Fig. 11 Extreme time series
│   ├── fig_a1_violin.py         # Fig. A1 Daily distribution violins
│   └── ...                      # Exploratory / supplementary plots
├── sensitivity/                 # Reviewer-response analyses
│   ├── analysis_to_geoparquet.py   # Builds outputs/station_metrics_1mm_clipped.parquet
│   ├── pisco_fix_dates.py          # Rebuilds PISCO with the corrected date index
│   ├── threshold_1_vs_2p5.py       # 1.0 vs 2.5 mm/day threshold comparison
│   ├── threshold_sweep.py, pisco_lag_diagnostic.py, peak_test.py,
│   │   false_alarm_test.py, totals_test.py, ...
│   └── analysis_class.py, precipitation_core.py   # Patched copies of the core modules
├── gis/                         # Station KMLs and study-area raster
└── graphs/                      # Figure outputs (figN_*.png = manuscript Figure N)
```

## Data pipeline

1. `loader/load_datasets.py` reads the ANA station files and attaches the nearest grid cell of each product to every station. Source NetCDFs and raw ANA `.xlsx` files are not included in this repository.
2. `negative_values_clip.py` clips negative values to 0, then `sensitivity/pisco_fix_dates.py` fixes the PISCO date index. The result is `datasets/data_locked_loaded_clipped_fixed.pkl`.
3. `sensitivity/analysis_to_geoparquet.py` computes all metrics with a 1.0 mm/day wet-day threshold and writes `outputs/station_metrics_1mm_clipped.parquet`, with one row per station and one `{metric}_{code}` column per product.
4. `final_graphs/fig_*.py` produce the manuscript figures in `graphs/` from the parquet file or the pickle.

## Reproducing the figures

Create a Python environment from `requirements.txt`, and also install `seaborn`, `scipy` and `pyarrow`. Then run a figure script from the repository root, for example:

```bash
python final_graphs/fig_3_taylor.py
```

The pickle in `datasets/` needs `precipitation_core.py` to be importable. The figure scripts add the repository root to the path for this.

## Taylor diagram (Fig. 3)

![Taylor diagram, manuscript Fig. 3](graphs/fig3_taylor_diagram.png)
