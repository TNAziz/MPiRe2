# Bioretention Cell Hydraulic & Water-Quality Modeling

Original model was developed by Anja Randelovic
Modifications by: Leah Weaver
Modification by: Tarek Aziz

This repository contains the original mPiRE-era **hydraulic model** (`BioretentionFieldCell2_LW.py`) and **water-quality/transport solver** (`transport.py`) used to evaluate a bioretention cell. The transport solver uses the Crank-Nicolson implicit scheme with critical stability fixes for accurate mass balance.

## Repository Layout

```
data/
  inputs/        # Required inflow, geometry, and parameter TXT files (+ their ReadMe notes)
  tmp/           # Scratch space that scripts use for backups (ignored by git)
outputs/         # Generated hydraulic/transport time series and plots (ignored by git)
testing/         # Test cases, diagnostic tools, and validation scripts

# Main models (production code)
BioretentionFieldCell2_LW.py  # Hydraulic model
transport.py                   # Transport model (Crank-Nicolson with stability fix)
project_paths.py               # Central helper for locating inputs/outputs
smooth_hydrograph.py           # Hydrograph smoothing utility
```

All scripts resolve file locations via `project_paths.py`, so they can be run from any working directory without manual path edits.

## ⚡ Important: Stability Fix (November 2025)

A **critical numerical stability issue** was discovered and fixed in the Crank-Nicolson transport model (now renamed to `transport.py`).

**Problem:** Pond concentration equation became unstable when pond depth was very shallow (e.g., during storm start/end), causing:
- Mass balance errors of 18-21%
- Non-physical concentration spikes (2-3× input values)
- Incorrect contaminant removal predictions

**Solution:** Added Courant-based stability check. When pond is too shallow for the time step, the model uses instantaneous passthrough instead of the unstable mixing equation.

**Results:** Mass balance error reduced from 18% to 1.5% ✅

📖 **See:** `STABILITY_FIX_USER_GUIDE.md` for full details
🔍 **Quick Check:** `QUICK_REFERENCE_STABILITY_FIX.md`
🧪 **Test:** Run `python testing/test_fixed_model_with_tracer.py` to verify

**Impact:** All simulations will be more accurate, especially for small storms and shallow ponding scenarios. No input file changes needed.

## Core Workflow

1. **Hydraulics** – run `BioretentionFieldCell2_LW.py` to simulate pond, filter, and submerged-zone flows. Results are written to `outputs/OUTPUTC2.txt` (full time series) and `outputs/OUTPUTC2f.txt` (pipe discharge helper).
2. **Water quality / transport** – run `transport.py` (Crank-Nicolson implicit solver with stability fixes and full chemistry)
3. Inspect the resulting concentration (`outputs/outC*.txt`) and mass flux (`outputs/outM*.txt`) files.

**Optional:**
- Test with conservative tracers: See `testing/` directory for tracer test variants
- Generate diagnostic plots: See `testing/plot_*.py` scripts
- Run validation tests: See `testing/test_*.py` scripts

## Testing and Validation

The `testing/` directory contains comprehensive test suites, diagnostic tools, and validation scripts:

- **Conservative tracer tests**: Validate mass balance with non-reactive tracers
- **Diagnostic tools**: Analyze error sources, stability criteria, and mass balance
- **Comparison scripts**: Compare different model versions and numerical schemes
- **Test runners**: Automated validation of stability fixes

See `testing/README.md` for complete documentation of all testing tools.

Key testing scripts:
- `testing/test_fixed_model_with_tracer.py` - Validate the stability fix
- `testing/diagnose_remaining_error.py` - Analyze sources of remaining error
- `testing/compare_rk2_vs_euler.py` - Compare numerical schemes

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

# 2. Transport solver (with stability fix)
python transport.py

# 3. Optional validation tests
python testing/test_fixed_model_with_tracer.py
python testing/diagnose_remaining_error.py
```

Each script writes status messages describing which files are read/written. Because outputs land in `outputs/`, you can wipe that directory at any time without touching inputs.

## Version Control Tips

- `outputs/` and `data/tmp/` are ignored so rerunning analyses does not clutter git history; the `.gitkeep` files keep those folders present.
- `project_paths.ensure_directories()` is called everywhere before writing, so scripts will recreate `outputs/` and `outputs/plots/` automatically.
- When sharing new scenarios, commit only the updated inputs (if they are part of the study) and leave raw output regeneration to downstream users.

Feel free to adapt the README as new experiments or validation cases are added. The goal is to keep scientific context (why each scenario exists) alongside the code so the repository stays reproducible across machines.
