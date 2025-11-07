
# Contaminant Parameter Sweep Testing

This directory contains tools for systematically testing model reliability across ranges of pollutant parameters.

## Purpose

Validate that the bioretention model maintains:
- **Mass balance accuracy** (< 2% error) across parameter space
- **Physical realism** (no non-physical concentrations)
- **Numerical stability** (no crashes or convergence failures)

Identify:
- **Reliable parameter ranges** where model can be trusted
- **Problematic combinations** requiring caution or further validation
- **Sensitivity** to each parameter (which matter most?)

## Available Tests

### 1. Single Parameter Sweeps

#### Degradation Rate (Half-Life)
```bash
python testing/parameter_sweep/sweep_degradation.py
```
- **Range**: 0 to 100 hours
- **Test points**: 9 values from conservative (0 h) to persistent (100 h)
- **Typical pollutants**:
  - 0 h: Conservative tracer
  - 0.5-2 h: Highly biodegradable organics
  - 5-20 h: Typical organic pollutants
  - 50-100 h: Persistent pollutants

#### Sorption Coefficient (Kd)
```bash
python testing/parameter_sweep/sweep_sorption.py
```
- **Range**: 0 to 10 L/kg
- **Test points**: 7 values from non-sorbing to highly sorptive
- **Typical pollutants**:
  - 0 L/kg: Non-sorbing (conservative tracer, nitrate)
  - 0.1-0.5 L/kg: Low sorption (some nutrients, dissolved metals)
  - 1-2 L/kg: Moderate sorption (many organic pollutants)
  - 5-10 L/kg: High sorption (PAHs, some pesticides)

**Effect**: Higher Kd → retardation → delayed breakthrough → more time for degradation

#### Volatilization Rate (Kvol)
```bash
python testing/parameter_sweep/sweep_volatilization.py
```
- **Range**: 0 to 1e-6 m/s
- **Test points**: 7 values from non-volatile to highly volatile
- **Typical pollutants**:
  - 0 m/s: Non-volatile (metals, most organics)
  - 1e-10 m/s: Low volatilization
  - 1e-8 m/s: Moderate volatilization (some VOCs)
  - 1e-6 m/s: High volatilization (benzene, toluene)

**Effect**: Higher Kvol → more removal from pond via air-water exchange

### 2. Combined Parameter Tests

#### Realistic Pollutant Profiles
```bash
python testing/parameter_sweep/sweep_combined.py
```

Tests 6 representative pollutant types:
1. **Conservative Tracer** - Mass balance baseline (no removal)
2. **Dissolved Nutrients** - Minimal removal (nitrate-like)
3. **Typical Organic (PAH)** - Moderate degradation + sorption
4. **Persistent Organic (PCB)** - High sorption, low degradation
5. **Volatile Organic (BTEX)** - Biodegradable + volatile
6. **Highly Reactive** - Rapid degradation + sorption

### 3. Two-Parameter Sweeps (2D Response Surfaces)

Create contour plots showing interactions:
```python
from run_parameter_sweep import ParameterSweep

sweep = ParameterSweep()

# Example: Half-life vs Sorption
sweep.sweep_two_parameters(
    param1_name='HalfBio',
    param1_values=[0, 1, 5, 10, 20, 50, 100],
    param2_name='Kd1',
    param2_values=[0, 0.5, 1, 2, 5, 10]
)
```

## Metrics Tracked

For each parameter combination:
- **Mass balance error** (absolute and relative %)
- **Removal efficiency** (% of input mass degraded)
- **Total removal** (% degraded + stored)
- **Runtime** (computational cost)
- **Stability** (successful completion vs crash)

## Results

Results are saved as CSV files in `results/`:
- `halflife_sweep.csv`
- `sorption_sweep.csv`
- `volatilization_sweep.csv`
- `combined_pollutant_profiles.csv`
- `[param1]_vs_[param2]_sweep.csv` (for 2D sweeps)

### CSV Format
```
param_name,param_value,mass_in,mass_out,mass_stored,mass_reacted,
mass_balance_error,relative_error,removal_efficiency,total_removal,runtime
```

## Interpreting Results

### Mass Balance Error
- **< 1%**: Excellent (publication quality)
- **1-2%**: Good (acceptable for most applications)
- **2-5%**: Marginal (use with caution, understand limitations)
- **> 5%**: Poor (investigate before using)

### Removal Efficiency
- Degradation only (does not include storage)
- Expected to increase with:
  - Shorter half-life (faster degradation)
  - Higher Kd (more residence time)
  - Higher Kvol (more volatilization from pond)

### Total Removal
- Degradation + storage (pollutant not in effluent)
- More relevant for water quality performance
- Can be high even with low degradation if Kd is high

## Example Usage

### Run All Single-Parameter Sweeps
```bash
python testing/parameter_sweep/sweep_degradation.py
python testing/parameter_sweep/sweep_sorption.py
python testing/parameter_sweep/sweep_volatilization.py
```

### Run Combined Profile Test
```bash
python testing/parameter_sweep/sweep_combined.py
```

### Custom Parameter Set
```python
from run_parameter_sweep import ParameterSweep

sweep = ParameterSweep()
sweep.backup_contam()

# Test specific parameters
test_params = sweep.baseline_params.copy()
test_params['HalfBio'] = 15.0  # 15-hour half-life
test_params['Kd1'] = 3.5       # 3.5 L/kg sorption
test_params['Kvol'] = 1e-9     # Low volatilization
test_params['alfak1'] = np.log(2) / 15.0

sweep._write_contam_file(test_params)
result = sweep.run_model()

print(f"Mass balance error: {result['relative_error']:.4f}%")
print(f"Removal efficiency: {result['removal_efficiency']:.2f}%")

sweep.restore_contam()
```

## Understanding Parameter Interactions

### Half-Life × Sorption
- **Synergistic effect**: High Kd retards transport → more time for degradation
- Sweet spot: Moderate half-life + moderate Kd (realistic for many organics)
- Diminishing returns: Very high Kd can immobilize pollutant (high storage, low degradation)

### Half-Life × Volatilization
- **Additive effect**: Both contribute to removal
- Most important for volatile organics (VOCs)
- Volatilization mainly from pond (limited filter/SZ volatilization)

### Sorption × Volatilization
- **Competing processes**: Sorption reduces volatilization (less in dissolved phase)
- High Kd + high Kvol: Sorption dominates (pollutant bound to media)

## Next Steps

1. ✅ **Run all single-parameter sweeps** to define reliable ranges
2. ⏳ **Analyze results** to identify problematic regions
3. ⏳ **Generate visualizations** (parameter space plots, sensitivity analysis)
4. ⏳ **Document findings** (reliable ranges, user guidelines)
5. ⏳ **2D parameter sweeps** for key interactions
6. ⏳ **Sensitivity coefficients** (quantitative ranking)

## Related Testing

This parameter testing complements:
- **Hydraulic variations** (how flow affects removal across parameters)
- **Time-step analysis** (numerical accuracy vs efficiency)
- **Tracer studies** (mass balance baseline validation)

## References

Parameter ranges based on typical bioretention literature:
- Davis et al. (2009) - Bioretention performance
- Hatt et al. (2009) - Pollutant removal mechanisms
- Li & Davis (2008) - Heavy metal retention
- LeFevre et al. (2015) - Nitrogen cycling
