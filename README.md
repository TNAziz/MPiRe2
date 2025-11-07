# Bioretention Cell Hydraulic & Water-Quality Modeling

Original model was developed by Anja Randelovic
Modifications by: Leah Weaver
Modification by: Tarek Aziz

This repository contains the original mPiRE-era **hydraulic model** (`BioretentionFieldCell2_LW.py`) and related **water-quality/transport solvers** (`kvalitetCHwComm_*.py`) used to evaluate a bioretention cell. Recent additions introduce Crank–Nicolson transport variants plus scripts for numerical-stability and mass-conservation experiments.

## Repository Layout

```
data/
  inputs/        # Required inflow, geometry, and parameter TXT files (+ their ReadMe notes)
  tmp/           # Scratch space that scripts use for backups (ignored by git)
outputs/         # Generated hydraulic/transport time series and plots (ignored by git)
project_paths.py # Central helper for locating inputs/outputs from any script
*.py             # Hydraulic model, transport solvers, and analysis utilities
```

All scripts resolve file locations via `project_paths.py`, so they can be run from any working directory without manual path edits.

## ⚡ Important: Stability Fix (November 2025)

A **critical numerical stability issue** was discovered and fixed in the Crank-Nicolson transport model (`kvalitetCHwComm_LW_CrankNicolson.py`).

**Problem:** Pond concentration equation became unstable when pond depth was very shallow (e.g., during storm start/end), causing:
- Mass balance errors of 18-21%
- Non-physical concentration spikes (2-3× input values)
- Incorrect contaminant removal predictions

**Solution:** Added Courant-based stability check. When pond is too shallow for the time step, the model uses instantaneous passthrough instead of the unstable mixing equation.

**Results:** Mass balance error reduced from 18% to 1.5% ✅

📖 **See:** `STABILITY_FIX_USER_GUIDE.md` for full details
🔍 **Quick Check:** `QUICK_REFERENCE_STABILITY_FIX.md`
🧪 **Test:** Run `python test_fixed_model_with_tracer.py` to verify

**Impact:** All simulations will be more accurate, especially for small storms and shallow ponding scenarios. No input file changes needed.

## Core Workflow

1. **Hydraulics** – run `BioretentionFieldCell2_LW.py` to simulate pond, filter, and submerged-zone flows. Results are written to `outputs/OUTPUTC2.txt` (full time series) and `outputs/OUTPUTC2f.txt` (pipe discharge helper).
2. **Water quality / transport** – choose one of the `kvalitetCHwComm_*.py` solvers:
   - `kvalitetCHwComm_LW.py`: original explicit formulation with reactions and sorption.
   - `kvalitetCHwComm_LW_CrankNicolson.py`: implicit Crank–Nicolson variant with full chemistry.
   - `*_Tracer*` variants: conservative tracer scenarios (no sorption/reaction) used to stress-test stability and mass balance.
3. Inspect the resulting concentration (`outputs/outC*.txt`) and mass flux (`outputs/outM*.txt`) files or generate comparison plots with `plot_comparison.py` / `plot_hydrograph.py`.

## Scenario & Analysis Utilities

| Script | Purpose |
| --- | --- |
| `run_sensitivity_analysis.py` | Sweeps time-step multipliers for the Crank–Nicolson tracer model, recomputes mass-balance error, and plots error vs. `dt`. |
| `run_sensitivity_analysis_comprehensive.py` | For each `dt`, reruns hydraulics plus both transport schemes, compares their mass-balance errors, and produces side-by-side plots. |
| `run_stability_constrained_analysis.py` | Adjusts spatial resolution (`n`) and automatically selects a stable `dt` (Courant & diffusion-limited), then compares explicit vs. implicit performance. |
| `analyze_stability_criteria.py` | Prints Courant/Péclet/diffusion numbers for a range of time steps and saves a four-panel diagnostic plot. |
| `plot_comparison.py`, `plot_hydrograph.py` | Quick Matplotlib helpers for concentration comparisons and raw vs. smoothed inflow hydrographs. |

All analysis scripts:

- Expect baseline inputs in `data/inputs/`.
- Generate temporary backups in `data/tmp/`.
- Write plots under `outputs/plots/` (ignored by git, but folders are kept via `.gitkeep`).

## Input Data

Place the following files in `data/inputs/` (already included here, along with their original `*.ReadMe.txt` metadata):

| File | Description |
| --- | --- |
| `geom.txt` | Geometry: media area, depth, vertical discretization (`n`), base `dt`. |
| `design.txt` | Design parameters (pond area, initial depth, etc.). |
| `koef.txt`, `koeficijenti.txt` | Hydraulic and transport coefficients. |
| `contam.txt` | Contaminant properties (half-life, sorption coefficients, etc.). |
| `C2D12012.txt` | Inflow hydrograph (m³/s). |
| `Cin.txt`, `Cin_pulse.txt` | Influent concentration time series (standard and pulse scenarios). |
| `PET.txt` | Potential evapotranspiration series. |
| `*.ReadMe.txt` | Original documentation for each data set (kept alongside the files). |

If you modify any of these inputs, re-run the hydraulic model before executing transport or analysis scripts so downstream calculations stay consistent.

## Dependencies & Execution

- Python 3.10+ (the repo has been exercised with Python 3.12 on Windows).
- `numpy` and `matplotlib` (see `requirements.txt` for suggested minimum versions).
- No third-party packages beyond the standard scientific stack are required.

### Hydrograph smoothing & plotting

Run the following to regenerate the smoothed inflow used for plotting and to produce an “Original vs. Smoothed” hydrograph like the reference figure:

```bash
python smooth_hydrograph.py   # optional; plot_hydrograph.py will smooth on the fly if needed
python plot_hydrograph.py     # writes outputs/plots/hydrograph_comparison.png (hours on x-axis, L/s on y-axis)
```

Execution order examples:

```bash
# 1. Hydraulics
python BioretentionFieldCell2_LW.py

# 2. Original transport solver
python kvalitetCHwComm_LW.py

# 3. Optional tracer stability analysis
python run_sensitivity_analysis.py
python analyze_stability_criteria.py
```

Each script writes status messages describing which files are read/written. Because outputs land in `outputs/`, you can wipe that directory at any time without touching inputs.

## Version Control Tips

- `outputs/` and `data/tmp/` are ignored so rerunning analyses does not clutter git history; the `.gitkeep` files keep those folders present.
- `project_paths.ensure_directories()` is called everywhere before writing, so scripts will recreate `outputs/` and `outputs/plots/` automatically.
- When sharing new scenarios, commit only the updated inputs (if they are part of the study) and leave raw output regeneration to downstream users.

Feel free to adapt the README as new experiments or validation cases are added. The goal is to keep scientific context (why each scenario exists) alongside the code so the repository stays reproducible across machines.
