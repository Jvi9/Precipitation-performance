# -*- coding: utf-8 -*-
"""
File: fig_a1_violin.py
Author: Jose P. Teran
Github: jopator
Date: 2026-10-02
Description: Annex figure A1 - mirrored violin plot
"""


import os
import pickle
import sys
from pathlib import Path

repoDir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repoDir))        # the pickle needs precipitation_core

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from configurations import DISPLAY_NAMES, OBSERVED_COLOR, OBSERVED_LABEL, PLOT_ORDER, PRODUCT_COLORS
from scipy.stats import gaussian_kde

# Dirs
data_pklFN  = repoDir / 'datasets/data_locked_loaded_clipped_fixed.pkl'
plotDir     = repoDir / 'graphs'
os.makedirs(plotDir, exist_ok=True)

# --------------
# Plot settings
# --------------

plt.rcParams.update({
    'xtick.labelsize':  12,     # axis tick labels
    'ytick.labelsize':  12,
    'legend.fontsize':  12,
    'axes.labelsize':   12,     # axis labels
    'axes.titlesize':   14,     # subplot titles
    'figure.titlesize': 14,     # suptitle
    'savefig.dpi':      300,
})

min_range = '2005-01-01'
max_range = '2018-12-31'

SYMLOG_LINTHRESH = 1.0  # mm - the linear/log boundary; matches the established wet-day threshold
HALF_WIDTH = 0.42


# --------------
# Helpers
# --------------

def prep_series(df, col, start, end):
    df = df.copy()
    df.index = pd.to_datetime(df.index, format='%Y-%m-%d %H:%M:%S', errors='coerce')
    return df.loc[start:end, col]


def kde_linear(values, y_grid):
    """Linear-space KDE (Scott's rule bandwidth), each half normalized to its own max width."""
    density = gaussian_kde(values)(y_grid)
    return density / density.max()


def build_symlog_ticks(linthresh, y_max, n_linear_steps=5):
    """Linear steps within the linear region (0 to linthresh), then 1/2/5-per-decade
    steps in the log region beyond it - the standard way to get more than just bare
    powers of 10 on a symlog axis."""
    ticks = list(np.linspace(0, linthresh, n_linear_steps + 1))
    decade = linthresh
    while decade < y_max:
        for m in (1, 2, 5):
            val = decade * m
            if linthresh < val <= y_max:
                ticks.append(val)
        decade *= 10
    if y_max not in ticks:
        ticks.append(y_max)
    return sorted(set(round(t, 3) for t in ticks))


# --------------
# Load data
# --------------

with open(data_pklFN, 'rb') as f:
    data_pkl = pickle.load(f)       # This has all the time series per stations per dataset

# --------------
# Pool every station's daily values into one array per dataset (all days)
# --------------

pooled = {'Observed': []}
for code in PLOT_ORDER:
    pooled[code] = []

for station_name, station in data_pkl.items():
    obs = prep_series(station.data, 'Precipitation', min_range, max_range).dropna()
    pooled['Observed'].append(obs.values)
    for code in PLOT_ORDER:
        sim = prep_series(getattr(station, code), 'precipitationCal', min_range, max_range).dropna()
        pooled[code].append(sim.values)

for key in pooled:
    pooled[key] = np.concatenate(pooled[key]).astype(np.float64)

# --------------
# Figure A1 -> Mirrored violins, Observed (left half) vs each product (right half)
# --------------

fig, ax = plt.subplots(figsize=(13, 7))

for i, code in enumerate(PLOT_ORDER):
    obs_vals = pooled['Observed']
    sim_vals = pooled[code]

    y_grid_obs = np.linspace(0, obs_vals.max(), 200)
    y_grid_sim = np.linspace(0, sim_vals.max(), 200)
    obs_density = kde_linear(obs_vals, y_grid_obs)
    sim_density = kde_linear(sim_vals, y_grid_sim)

    ax.fill_betweenx(y_grid_obs, i - obs_density * HALF_WIDTH, i, color=OBSERVED_COLOR, alpha=0.5, zorder=3)
    ax.fill_betweenx(y_grid_sim, i, i + sim_density * HALF_WIDTH, color=PRODUCT_COLORS[code], alpha=0.7, zorder=3)

    obs_med, obs_q1, obs_q3 = np.median(obs_vals), *np.percentile(obs_vals, [25, 75])
    for val, style, lw in [(obs_med, ':', 1.6), (obs_q1, '--', 1), (obs_q3, '--', 1)]:
        w = np.interp(val, y_grid_obs, obs_density) * HALF_WIDTH  # violin's actual width at this exact value
        ax.plot([i - w, i], [val, val], color='black', linestyle=style, linewidth=lw, zorder=5)

    sim_med, sim_q1, sim_q3 = np.median(sim_vals), *np.percentile(sim_vals, [25, 75])
    for val, style, lw in [(sim_med, ':', 1.6), (sim_q1, '--', 1), (sim_q3, '--', 1)]:
        w = np.interp(val, y_grid_sim, sim_density) * HALF_WIDTH
        ax.plot([i, i + w], [val, val], color='black', linestyle=style, linewidth=lw, zorder=5)

    ax.axvline(i, color='white', linewidth=1.5, zorder=4)

ax.set_yscale('symlog', linthresh=SYMLOG_LINTHRESH)

# --- Cap the axis at a fixed display maximum, from zero ---
y_max = 50
ax.set_ylim(0, y_max)

y_ticks = build_symlog_ticks(SYMLOG_LINTHRESH, y_max)
ax.set_yticks(y_ticks)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, pos: f'{x:g}'))
ax.yaxis.set_minor_locator(mticker.NullLocator())
ax.set_xticks(range(len(PLOT_ORDER)))
ax.set_xticklabels([DISPLAY_NAMES[c] for c in PLOT_ORDER])
ax.set_xlim(-0.6, len(PLOT_ORDER) - 0.4)
ax.set_xlabel('')
ax.set_ylabel('Precipitation (mm $day^{-1}$ )')
ax.grid(axis='y', alpha=0.3)

obs_patch = mpatches.Patch(color=OBSERVED_COLOR, alpha=0.5, label=f'{OBSERVED_LABEL} (left half)')
sim_patch = mpatches.Patch(color='gray', alpha=0.7, label='Dataset (right half, own color)')
median_line = plt.Line2D([0], [0], color='black', linestyle=':', linewidth=1.6, label='Median')
quartile_line = plt.Line2D([0], [0], color='black', linestyle='--', linewidth=1, label='1st / 3rd quartile')
ax.legend(handles=[obs_patch, sim_patch, median_line, quartile_line], loc='upper right', framealpha=0.9)

fig.tight_layout()
fig.savefig(plotDir / 'fig_a1_violin_distribution.png', bbox_inches='tight')
plt.close(fig)
