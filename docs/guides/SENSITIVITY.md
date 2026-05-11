# Sensitivity Analysis

How to test how MPiRe2 outputs respond to changes in model parameters.

## Which workflow do you need?

| Goal | Workflow | Script | Runtime |
|---|---|---|---|
| Test how **contaminant properties** (Kd, t½, Kvol, αk) affect treatment | **A. Contaminant sweep** | [analysis/run_contaminant_sensitivity.py](../../analysis/run_contaminant_sensitivity.py) | ~2–3 hr |
| Test how **any model parameter** (geometry, media, design) affects performance, one at a time | **B. General OAT** | [analysis/run_sensitivity_analysis_oat.py](../../analysis/run_sensitivity_analysis_oat.py) | Varies |
| Explore **interactions** between two parameters | **C. 2D sweep** | [analysis/run_sensitivity_analysis_2d.py](../../analysis/run_sensitivity_analysis_2d.py) | Varies |

Parameter ranges for all three workflows are documented in [PARAMETER_SENSITIVITY_RANGES.md](PARAMETER_SENSITIVITY_RANGES.md).

---

## Workflow A — Contaminant property sweep

Varies the four contaminant transport parameters while holding hydraulics fixed.

### Quick validation (~5 min)

```bash
python analysis/test_contaminant_sensitivity.py
```

Runs a single Kd=50 L/kg simulation to confirm I/O and metric extraction work. The script restores `contam.txt` to baseline when done.

### Full analysis (~2–3 hr, 27 simulations)

```bash
python analysis/run_contaminant_sensitivity.py
```

Outputs:
- `outputs/contaminant_sensitivity_results.csv` — full results table
- `outputs/contaminant_mass_balance_tracking.csv` — detailed mass accounting
- `outputs/contaminant_sensitivity_summary.txt` — text report with rankings
- `outputs/plots/contaminant_sensitivity_comprehensive.png` — 7-panel visualization

### Parameters tested

| Parameter | Range | Test points | Baseline | Physical meaning |
|---|---|---|---|---|
| **Kd** (L/kg) | 0 – 10,000 | 8 | 800 | Partition coefficient; sorption strength |
| **t½** (days) | 0 – 365 | 6 | 0 | Biodegradation half-life |
| **Kvol** (day⁻¹) | 0 – 1.0 | 6 | 0 | Volatilization rate (VOCs only) |
| **alpha_k** (s⁻¹) | 0 – 0.01 | 6 | 0.0001 | Sorption kinetics rate |

**Baseline contaminant**: Kd = 800 L/kg (Lead-like), no biodegradation, non-volatile.

**Expected sensitivity ranking**: Kd (CRITICAL) > t½ (HIGH for organics) > alpha_k (MEDIUM) > Kvol (LOW–MEDIUM, VOCs only).

### Contaminant-class guidance

- **Metals (Cu, Pb, Zn)**: Vary only Kd. Set t½ = ∞, Kvol = 0, alpha_k = 0 (equilibrium). Removal ≈ storage.
- **Organics (PAHs, pesticides)**: Vary Kd + t½. Removal = storage + biodegradation (permanent).
- **VOCs**: Vary Kvol + t½, lower Kd ranges. Storage is minor.

### Customizing

Edit `CONTAMINANT_PARAMS` and `BASELINE_CONTAM` near the top of `run_contaminant_sensitivity.py` to change test points or baseline.

---

## Workflow B — General OAT sensitivity

Varies one parameter at a time across its min/max range from [PARAMETER_SENSITIVITY_RANGES.md](PARAMETER_SENSITIVITY_RANGES.md), covering geometry, design, filter media, and contaminant parameters.

```bash
python analysis/run_sensitivity_analysis_oat.py
```

Outputs:
- `outputs/sensitivity_oat_results.csv`
- `outputs/sensitivity_oat_detailed.txt`
- `outputs/plots/sensitivity_oat_tornado.png`

**Highest-priority parameters to test** (from PARAMETER_SENSITIVITY_RANGES.md):

| Parameter | Range | Why it matters |
|---|---|---|
| Ks (hydraulic conductivity) | 0.05 – 0.50 m/s | Controls ponding, drainage |
| Kd (partition coefficient) | 0 – 10,000 L/kg | Dominant removal control |
| Df (filter depth) | 0.30 – 1.50 m | Residence time |
| nf (filter porosity) | 0.30 – 0.50 | Storage, retardation |
| h_W (weir height) | 0.10 – 0.80 m | Overflow frequency |
| Dsz (submerged zone depth) | 0.15 – 0.60 m | Treatment time |
| foc1 (organic carbon top) | 0.01 – 0.15 | Sorption of organics |
| t½ | 0 – 365 days | Biodegradable removal |

---

## Workflow C — 2D parameter sweep

Explores interactions between two parameters on a grid.

```bash
python analysis/run_sensitivity_analysis_2d.py
```

Useful interactions to test:
- **Ks × Df** — low Ks + shallow Df → overflow risk
- **Kd × nf** — combined retardation control
- **Kd × t½** — combined removal mechanisms
- **Df × Dsz** — treatment-volume trade-offs

Shared visualization helper: [analysis/visualize_sensitivity_results.py](../../analysis/visualize_sensitivity_results.py).

---

## Simulation conditions (all workflows)

All sensitivity runs use the same 2018 stormwater dataset and 280 m² bioretention cell.

### Hydrologic inputs

| Quantity | Value | Source |
|---|---|---|
| Duration | 365 days | 2018 field monitoring |
| Timestep (dt) | 100 s | `data/inputs/geom.txt` line 4 |
| Total timesteps | 315,355 | |
| Total inflow | 14,307 m³ | `hydrograph_resampled.txt` |
| Peak flow | 277.49 L/s | |
| Event mean concentration | 0.461 mg/L | `Cin.txt` |
| Annual contaminant load | ~9.86 kg | flow × Cin |
| Active timesteps | 4.3% (intermittent storms) | |

### Cell design (fixed)

| Parameter | Value | File |
|---|---|---|
| Cell area | 280 m² | `geom.txt` |
| Filter depth | 0.457 m (18 in) | `geom.txt` |
| Vertical cells | 10 | `geom.txt` |
| Pond area | 280 m² | `design.txt` |
| Weir height | 0.4572 m | `design.txt` |
| Submerged zone depth | 0.3048 m | `design.txt` |
| Bulk density | 1.5 g/cm³ | `koef.txt` |
| Hydraulic conductivity | 0.220 m/s | `koef.txt` |
| Filter porosity | 0.40 | `koef.txt` |
| Organic carbon (top) | 0.05 | `koef.txt` |

**Derived properties**: saturated pore volume ≈ 51.2 m³, mean filter residence time ≈ 81 min, retardation R ≈ 56 at baseline Kd.

Workflows A and C hold these constant. Workflow B varies geometry/media parameters explicitly.

---

## Interpreting results

### Mass balance error thresholds

| Error | Quality | Action |
|---|---|---|
| < 0.01% | Excellent | Trust results |
| 0.01% – 0.1% | Acceptable | Note in documentation |
| 0.1% – 5% | Concerning | Investigate (likely dt or extreme parameter) |
| > 5% | Unreliable | Reduce dt, switch sorption model, validate inputs |

### Typical mass-pathway breakdown (Kd = 800 L/kg baseline)

```
Mass Input:     9.86 kg
Mass Stored:    8.68 kg (88%) — sorbed to filter media
Mass to pipe:   ~1.0 kg (10%)
Mass overflow:  ~0.2 kg (2%)
Mass balance error: < 0.001%
```

### Reading the tornado plot

- Longest bar → most sensitive parameter
- Green (right) → parameter increase improves removal
- Red (left) → parameter increase reduces removal

### Sensitivity ranking expected

1. **Kd** dominates (60–80% removal range)
2. **t½** matters for biodegradable organics only
3. **alpha_k** has minor effect at typical residence times
4. **Kvol** matters only for VOCs

---

## Troubleshooting

### Simulation fails to run

Verify input files exist:
- `data/inputs/hydrograph_resampled.txt`
- `data/inputs/Cin.txt`
- `data/inputs/PET.txt`
- `data/inputs/geom.txt` (4 lines)

Run the underlying models directly to isolate the issue:
```bash
python core/hydraulics.py
python core/transport.py
```

### Mass balance error > 0.1%

Most common cause: timestep too large for an extreme parameter combination.

- Extreme Kd (> 5,000 L/kg) with equilibrium model → use kinetic model
- Very fast kinetics (alpha_k > 0.005) with dt = 100s → reduce dt to 20s in `geom.txt` line 4
- Very low porosity (nf < 0.3) with high Kd → check input validity

### No sensitivity to t½

Expected when residence time ≪ half-life. With a ~14 hr residence time and t½ = 365 days, only ~0.2% degrades per pass.

### No sensitivity to Kvol

Expected for non-volatile compounds (metals, high-MW organics). Volatilization is limited to pond contact, which is brief.

### Sensitivity analysis interrupted

Both Workflow A and B restore `contam.txt` (and other modified inputs) to baseline on the next run. Safe to Ctrl+C and restart.

---

## After running

1. **Review** the summary text file for parameter ranking and error magnitudes.
2. **Prioritize calibration** — measure high-sensitivity parameters experimentally; use literature values for low-sensitivity ones.
3. **Quantify uncertainty** — combine per-parameter sensitivities with measurement uncertainty:
   ```
   total_uncertainty ≈ Σ (sensitivity_i × parameter_uncertainty_i)
   ```
4. **Inform design choices** — Kd and Df are controllable (media selection, depth); contaminant t½/Kvol are site-specific.

---

## Appendix: Excel-database driven testing (advanced)

For systematic testing of media × contaminant combinations from the parameter database (e.g., "test all GAC scenarios"), the older toolkit in [tools/](../../tools/) provides:

- [tools/data_preparation/parameter_extractor.py](../../tools/data_preparation/parameter_extractor.py) — pull parameters from `data/parameters/MPiRe contam summary v050825.xlsx` and write `contam.txt`
- [tools/testing/sensitivity_analysis.py](../../tools/testing/sensitivity_analysis.py) — run the model across many extracted scenarios
- [tools/analysis/analyze_sensitivity_results.py](../../tools/analysis/analyze_sensitivity_results.py) — diagnostic plots and reports across runs

This workflow is most useful for stress-testing extreme parameter combinations (e.g., Kd > 10⁵ L/kg for PAHs on biochar/GAC). For typical sensitivity work, prefer Workflows A–C above.

---

## See also

- [PARAMETER_SENSITIVITY_RANGES.md](PARAMETER_SENSITIVITY_RANGES.md) — min/max for every model parameter, with priority ranking
- [MODEL_EQUATIONS_VERIFICATION.md](MODEL_EQUATIONS_VERIFICATION.md) — equation validation vs. literature
- [SIMULATION_OUTPUTS_GUIDE.md](SIMULATION_OUTPUTS_GUIDE.md) — what each output file contains
