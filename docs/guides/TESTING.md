# Testing

How to validate the model: a quick smoke test, a 9-pollutant matrix, and a full QA suite.

## Which test do you need?

| Goal | Test | Script | Runtime |
|---|---|---|---|
| Smoke-test the install / verify the model runs | **Quick 3-case test** | [tools/testing/run_quick_test.py](../../tools/testing/run_quick_test.py) | ~30–40 min |
| Compare performance across the full Kd range | **9-case pollutant matrix** | [tools/testing/run_pollutant_test_matrix.py](../../tools/testing/run_pollutant_test_matrix.py) | 1–3 hr |
| Catch regressions across all model processes | **Comprehensive QA suite (10 tests)** | [tools/testing/comprehensive_test_suite.py](../../tools/testing/comprehensive_test_suite.py) | 15–30 min |

All tests automatically restore input files to baseline on completion. Safe to Ctrl+C.

---

## Prerequisites

```bash
pip install numpy matplotlib
```

Run from the repository root. The test scripts write to `outputs/` and read from `data/inputs/`.

---

## Quick 3-case test

Runs one representative from each Kd category to validate the toolchain end-to-end.

```bash
python tools/testing/run_quick_test.py --yes
```

The `--yes` flag skips interactive prompts (use it when scripting).

Test cases:
- **NO3** (Kd = 0.5 L/kg) — low Kd, mobile
- **Copper** (Kd = 200 L/kg) — medium Kd, moderate sorption
- **Lead** (Kd = 800 L/kg) — high Kd, strong sorption

Outputs (one set per test case):
```
outputs/outC_{case}.txt
outputs/outM_{case}.txt
outputs/outCpond_{case}.txt
outputs/mass_balance_summary_{case}.csv
outputs/mass_balance_detailed_{case}.txt
```

Analyze the results:
```bash
python tools/analysis/analyze_test_matrix_results.py
```

This prints a comparison table and category averages.

---

## Full pollutant matrix (9 cases)

Tests three pollutants from each Kd category — useful for evaluating model performance across the full physical range.

```bash
python tools/testing/run_pollutant_test_matrix.py
```

### Test cases

**Low Kd** (R < 10, mobile):

| Case | Kd (L/kg) | R | Notes |
|---|---|---|---|
| NO3 | 0.5 | ~2 | Conservative tracer-like |
| Atrazine | 3.0 | ~12 | Herbicide, 60-day half-life |
| Caffeine | 2.0 | ~8 | Fast biodegradation (5d) |

**Medium Kd** (10 < R < 300):

| Case | Kd (L/kg) | R | Notes |
|---|---|---|---|
| Zinc | 50 | ~170 | Metal, moderate sorption |
| Copper | 200 | ~676 | Metal, high sorption |
| Cadmium | 80 | ~271 | Toxic metal |

**High Kd** (R > 300):

| Case | Kd (L/kg) | R | Notes |
|---|---|---|---|
| Lead | 800 | ~2,700 | Heavy metal, very high sorption |
| Pyrene | 500 | ~1,700 | PAH, 100-day half-life |
| Benzo[a]pyrene | 2,000 | ~6,800 | Carcinogenic PAH, extreme sorption |

### Expected behavior

- Low Kd → rapid breakthrough, biodegradation dominates removal
- Medium Kd → delayed breakthrough, 60–90% removal
- High Kd → no breakthrough in 73 days, > 95% removal, equilibrium sorption auto-selected

### Success criteria

Numerical performance:
- Mass balance error < 2% for every case
- No negative concentrations or non-physical results
- No solver oscillations

Physical realism:
- Removal increases monotonically with Kd
- Breakthrough time increases with R
- Kinetic sorption used when R < 10, equilibrium when R > 10
- Effluent concentrations < influent

---

## Comprehensive QA suite

Ten targeted tests covering every model process. Designed to catch regressions after code changes.

```bash
# Full suite (~15–30 min)
python tools/testing/comprehensive_test_suite.py
```

| # | Test | Validates |
|---|---|---|
| 1 | Hydraulic only | Water balance (no transport) |
| 2 | Conservative tracer (Kd = 0) | Advection-dispersion, mass tracking |
| 3 | Light sorption (Kd = 0.5) | Kinetic two-site sorption model |
| 4 | High sorption (Kd = 800) | Equilibrium model, closure-based mass tracking |
| 5 | Biodegradation (t½ = 54 d) | First-order decay |
| 6 | Volatilization (Kvol = 0.02) | Pond-surface loss |
| 7 | Combined processes | Operator splitting under all reactions |
| 8 | Regression reference (Copper) | Reproducibility vs. validated results |
| 9 | Extreme parameters (Kd = 1.3×10⁷) | Numerical stability, underflow handling |
| 10 | Pulse response | Transient breakthrough behavior |

Each test has explicit pass/fail criteria — mass balance error bounds, removal efficiency ranges, and sorption-model selection. Results write to `outputs/test_results.json`.

Universal pass criteria across all tests:
- No crashes, no NaN or Inf values
- Mass balance error within tolerance
- No negative masses or saturation > 1.0

---

## Timestep comparison

Use this to verify that a faster timestep gives acceptable accuracy compared to a finer reference.

```bash
python analysis/compare_timesteps_simple.py
```

Runs the same 6 test cases (hydraulic only, Kd = 0, 0.5, 50, 200, 800) at both dt = 100s and dt = 20s. The 100s runs are ~5× faster; the 20s runs serve as the high-resolution reference.

Outputs:
```
outputs/timestep_comparison_summary.txt
outputs/plots/timestep_comparison_comprehensive.png
outputs/OUTPUTC2_{case}_dt20s.txt    # ~207 MB each
outputs/OUTPUTC2_{case}_dt100s.txt   # ~42 MB each
```

Expected runtime: 30–60 min total. A comprehensive variant lives at [analysis/compare_timesteps_comprehensive.py](../../analysis/compare_timesteps_comprehensive.py) if you want the full diagnostic.

Result: dt = 100s typically agrees with dt = 20s to within 1–2% on removal efficiency for Kd ≤ 800, supporting the project's default `dt = 100s`. For extreme Kd or fast kinetics, drop to dt = 20s.

---

## Output structure

Outputs from any test (with `{case}` suffix added by the matrix scripts):

```
outputs/
├── OUTPUTC2.txt                       # Hydraulic results (shared across transport runs)
├── outC_{case}.txt                    # SZ concentration time series
├── outM_{case}.txt                    # Mass flux time series
├── outCpond_{case}.txt                # Pond concentration time series
├── mass_balance_summary_{case}.csv    # Machine-readable metrics
├── mass_balance_detailed_{case}.txt   # Human-readable report
└── test_results.json                  # (Comprehensive suite only)
```

See [MASS_BALANCE.md](MASS_BALANCE.md) for the CSV column schema and how to interpret the metrics.

---

## Reading results in Python

```python
import csv
from pathlib import Path

results = []
for f in Path('outputs').glob('mass_balance_summary_*.csv'):
    with open(f) as file:
        row = next(csv.DictReader(file))
    results.append({
        'case': f.stem.replace('mass_balance_summary_', ''),
        'Kd': row['Kd_L_per_kg'],
        'removal_%': row['removal_efficiency_percent'],
        'effluent_mg': row['cumulative_effluent_mass_mg'],
        'mb_error_%': row['mass_balance_error_closure_percent'],
    })

for r in results:
    print(r)
```

---

## Performance expectations

| Scope | Time | Disk |
|---|---|---|
| Hydraulics (shared) | 5–10 min | — |
| Transport per pollutant | 5–20 min (depends on Kd) | ~15 MB outputs |
| Quick 3-case | 30–40 min | ~150 MB |
| Full 9-case matrix | 1–3 hr | ~500 MB |
| Comprehensive suite | 15–30 min | ~200 MB |

Run long tests in the background:
```bash
nohup python tools/testing/run_pollutant_test_matrix.py --yes > test.log 2>&1 &
tail -f test.log
```

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'numpy'`
```bash
pip install numpy matplotlib
```

### `EOFError` on interactive prompts
Add `--yes` to skip prompts.

### `FileNotFoundError`
Run from the repository root, not from inside `tools/` or `analysis/`.

### Tests running slowly
Expected — a 365-day simulation at dt = 100s is 315,355 timesteps. Each high-Kd case is ~15–20 min. Monitor via `tail -f test.log` when running in the background.

### Mass balance error > 2%
Most likely cause: timestep too large for the parameter regime. Reduce `dt` from 100s to 20s in [data/inputs/geom.txt](../../data/inputs/geom.txt) line 4. See [MASS_BALANCE.md](MASS_BALANCE.md#common-issues) for diagnosis.

---

## See also

- [MASS_BALANCE.md](MASS_BALANCE.md) — what the test outputs mean, error thresholds
- [SENSITIVITY.md](SENSITIVITY.md) — when you want to sweep parameters, not just validate them
- [SIMULATION_OUTPUTS_GUIDE.md](SIMULATION_OUTPUTS_GUIDE.md) — full output file documentation
