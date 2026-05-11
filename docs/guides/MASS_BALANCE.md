# Mass Balance

How MPiRe2 tracks water and contaminant mass, where the results live, and what error magnitudes to expect.

## What's tracked

The model maintains two independent balances:

1. **Water balance** — pond, filter, and submerged-zone storage updated each timestep from explicit flow equations.
2. **Contaminant mass balance** — cumulative tracking of every pathway by which mass enters, leaves, is stored, or is removed. Uses **dual-method verification** (concentration-based vs. closure-based) so that high-Kd cases — where concentrations underflow to numerical zero — still close.

Typical closure: **mass balance error < 0.01%** across the full parameter range.

---

## Water balance ([core/hydraulics.py](../../core/hydraulics.py))

Three compartments, explicit forward Euler updates with Crank-Nicolson averaging on the pond:

| Compartment | State variable | Balance |
|---|---|---|
| **Pond** | `hp` (m) | dV/dt = Q_in − Q_overflow − Q_pond→filter − Q_pond_infil |
| **Filter** | `s` (saturation 0–1) | d(θV)/dt = Q_pond→filter + Q_capillary − Q_filter→sz − Q_ET |
| **SZ** | `hsz` (m) | dV/dt = Q_filter→sz − Q_capillary − Q_sz_infil − Q_pipe |

Flow terms come from constitutive relationships:
- **Overflow**: weir equation (`biorQH()`)
- **Filter drainage**: Richards-equation–based (`cQfs()`)
- **Underdrain**: orifice equation (`cQpipe()`)

The model doesn't print a water balance error directly — conservation is enforced by sequential compartment updates and `max(..., 0.0)` non-negativity constraints. To verify externally, integrate flows from `outputs/OUTPUTC2.txt`:

```python
total_in = sum(Q_in) * dt
total_out = sum(Q_overflow + Q_pipe) * dt
total_ET = sum(Q_ET) * dt
delta_storage = (final − initial) for each compartment
error = total_in - total_out - total_ET - delta_storage
```

Expected: < 0.01%.

---

## Contaminant mass balance ([core/transport.py](../../core/transport.py))

### Balance equation

```
Initial + Input = Output + Stored + Removed

Output  = Pipe + Overflow + Pond infiltration + SZ infiltration
Stored  = Pond + Filter (dissolved + sorbed) + SZ (dissolved + sorbed)
Removed = Biodegraded + Volatilized
```

### Cumulative accumulators

The model maintains running totals across the simulation:

| Variable | Pathway |
|---|---|
| `total_mass_in` | Q_in × C_in × dt (inflow to pond) |
| `total_mass_out_pipe` | Q_pipe × C_sz × dt |
| `total_mass_out_overflow` | Q_overflow × **C_pond_avg** × dt |
| `total_mass_out_infp` / `_infsz` | Pond/SZ infiltration losses |
| `total_mass_biodegraded` | First-order decay in filter + SZ |
| `total_mass_volatilized` | Kvol × C_pond × A × dt (pond only) |

### Crank-Nicolson averaging on overflow

Overflow uses **`C_pond_avg = 0.5 × (C_pond_old + C_pond_new)`** rather than the end-of-step concentration. During flash-flood events with contaminated inflow, the end-of-step value underestimates what actually left over the weir. The averaging captures the inflow concentration before it has time to dilute.

### Sorption coupling

Mass balance couples dissolved and sorbed phases. Two regimes:

**Equilibrium sorption** (R > 10): linear partition `sK = (1 − fe) × Kd × c`, retardation `R = 1 + ρ_b(1−nf)Kd/nf`. Solved as a coupled system — no operator splitting, best mass balance.

**Kinetic sorption** (R ≤ 10): operator splitting — advection-dispersion step on dissolved phase, then implicit sorption step. Change in sorbed mass exactly balances change in dissolved mass.

The model auto-selects equilibrium when R > 10.

### Dual-method storage check

Stored mass is computed two ways and compared:

| Method | How | When it's reliable |
|---|---|---|
| **Concentration-based** | Storage = Σ (c × V) from final profiles | All Kd ranges — but underflows for very high Kd as c → 0 |
| **Closure-based** | Storage = (Initial + In) − (Out + Removed), per compartment | All Kd ranges; required for Kd > ~100 L/kg |

If the two methods disagree by > 5%, the model prints a warning and **the closure value is the one to trust**.

---

## Output files

Both files are written to `outputs/` at the end of `core/transport.py`.

### `mass_balance_summary.csv` — machine-readable, single row

Columns grouped by purpose. Key metrics:

| Column | Meaning |
|---|---|
| `total_input_mg` | Initial + influent |
| `cumulative_effluent_mass_mg` | Pipe + overflow (the headline performance number) |
| `mass_biodegraded_mg`, `mass_volatilized_mg` | Permanent removal |
| `mass_stored_closure_method_mg` | Storage (preferred over concentration method) |
| `mass_balance_error_closure_percent` | **Headline error — use this** |
| `removal_efficiency_percent` | 100 × (1 − effluent / input) |
| `fraction_biodegraded`, `_volatilized`, `_stored`, `_effluent` | Pathway breakdown (sum to 1.0) |
| `retardation_factor`, `sorption_model`, `Kd_L_per_kg` | Model config used |

Full 32-column schema: open the CSV — column names are self-describing.

### `mass_balance_detailed.txt` — human-readable

Same data as the CSV, formatted with section headers, percentages, and a `>>> CUMULATIVE EFFLUENT <<<` callout. Read this when you want to scan results; parse the CSV when comparing many runs.

### Test-matrix runs

[tools/testing/run_pollutant_test_matrix.py](../../tools/testing/run_pollutant_test_matrix.py) appends a suffix to each output:

```
outputs/mass_balance_summary_NO3_low_mobile.csv
outputs/mass_balance_summary_Copper_medium.csv
outputs/mass_balance_summary_Lead_high.csv
```

[tools/analysis/analyze_test_matrix_results.py](../../tools/analysis/analyze_test_matrix_results.py) reads these and generates side-by-side comparison tables.

### Reading a CSV in Python

```python
import csv
from pathlib import Path

with open(Path('outputs') / 'mass_balance_summary.csv') as f:
    row = next(csv.DictReader(f))

print(f"Removal:    {float(row['removal_efficiency_percent']):.2f}%")
print(f"Effluent:   {float(row['cumulative_effluent_mass_mg']):.2f} mg")
print(f"Mass error: {float(row['mass_balance_error_closure_percent']):.4f}%")
```

---

## Expected error magnitudes

| Condition | Typical error | Acceptable | Investigate if |
|---|---|---|---|
| Low Kd (< 10 L/kg) | < 0.01% | < 0.1% | > 1% |
| Medium Kd (10–100) | < 0.05% | < 0.5% | > 1% |
| High Kd (> 100) | < 0.1% | < 1% | > 5% |
| Very high Kd (> 1000) | Use closure method | < 5% | > 10% |

### Built-in quality checks

- Storage methods compared; warning printed if they diverge by > 5%
- Non-negativity enforced on all concentrations, depths, saturations
- Saturation capped at s ≤ 1.0

### Recommended verification tests

1. **Tracer test** (Kd = 0) — exact mass balance expected; isolates advection-dispersion.
2. **Equilibrium test** (high Kd) — effluent should arrive delayed by factor R; check against analytical retardation.
3. **Timestep independence** — dt = 20s vs dt = 100s; difference should be < 1%.

---

## Common issues

### Mass balance error > 1%

Most likely cause: timestep too large for the parameter regime.

- Check Courant number `Cr = v × dt / dz` (target < 0.5)
- Check diffusion number `Fo = D × dt / dz²` (target < 0.3)
- For Kd > 100, ensure you're reading the closure-method error, not concentration-method
- For n < 10 cells, increase spatial resolution

Reduce `dt` from 100s to 20s in [data/inputs/geom.txt](../../data/inputs/geom.txt) line 4 if needed.

### Concentration and closure methods disagree

**Expected** for Kd > 100. The concentration method underflows as dissolved c approaches numerical zero, while sorbed mass remains physically present. The closure method tracks cumulative fluxes and isn't affected. **Use the closure value** — this isn't an error, it's a precision limitation of the concentration approach.

### Negative storage in a compartment

Can occur during overflow-dominated periods when a compartment is essentially flushed: Storage = In − Out − Removed, and Out can briefly exceed In. Small negatives (< 1% of input) are acceptable and indicate complete flushing. For reporting, take `abs()` or floor at zero.

---

## Numerical methods at a glance

| Process | Method | Order |
|---|---|---|
| Pond water balance | Crank-Nicolson | 2nd |
| Filter & SZ water balance | Forward Euler | 1st |
| Advection-dispersion | Crank-Nicolson | 2nd |
| Kinetic sorption step | Backward Euler | 1st |
| Biodegradation | Analytical exponential | exact |

Operator splitting error (kinetic regime only): O(dt), typically < 0.1%.

Spatial: uniform vertical grid of n = 10 cells (default), `dz = Df / n`. Pond and SZ are well-mixed.

---

## Strengths and limitations

**Strengths**: dual-method verification, Crank-Nicolson averaging on transient flux terms, full per-pathway accounting, automatic precision warnings, both CSV and human-readable outputs.

**Limitations**: well-mixed pond assumption, 1-D vertical filter only, concentration-based storage method underflows for very high Kd (closure method is the workaround).

---

## See also

- [SENSITIVITY.md](SENSITIVITY.md) — parameter sweeps that exercise the mass balance across Kd, t½, Kvol, alpha_k
- [SIMULATION_OUTPUTS_GUIDE.md](SIMULATION_OUTPUTS_GUIDE.md) — what every output file contains
- [MODEL_EQUATIONS_VERIFICATION.md](MODEL_EQUATIONS_VERIFICATION.md) — equation validation vs. published literature
