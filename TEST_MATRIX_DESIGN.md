# Pollutant Test Matrix Design

## Overview

This test matrix evaluates bioretention cell performance across a wide range of pollutant properties, specifically testing the effect of sorption behavior (Kd values) on removal efficiency and breakthrough dynamics.

## Test Matrix

### Selected Pollutants (9 cases)

#### **Low Kd Category** (Mobile pollutants, R < 10)

| Test Case | Pollutant | Kd (L/kg) | R Factor | Key Properties |
|-----------|-----------|-----------|----------|----------------|
| NO3_low_mobile | Nitrate | 0.5 | ~2 | Very mobile, conservative tracer-like |
| Atrazine_low | Atrazine | 3.0 | ~12 | Herbicide, moderate biodegradation (60d) |
| Caffeine_low | Caffeine | 2.0 | ~8 | Emerging contaminant, fast biodegradation (5d) |

**Expected behavior**:
- Minimal sorption, rapid breakthrough
- High concentrations in effluent
- Biodegradation dominates removal (where applicable)
- Tests model with low retardation

#### **Medium Kd Category** (Moderate sorption, 10 < R < 300)

| Test Case | Pollutant | Kd (L/kg) | R Factor | Key Properties |
|-----------|-----------|-----------|----------|----------------|
| Zinc_medium | Zinc | 50 | ~170 | Metal, moderate sorption |
| Copper_medium | Copper | 200 | ~676 | Metal, high sorption |
| Cadmium_medium | Cadmium | 80 | ~271 | Toxic metal, moderate-high sorption |

**Expected behavior**:
- Significant sorption, delayed breakthrough
- Moderate removal efficiency (60-90%)
- Operator splitting with kinetic sorption (R < 10 threshold may apply for Zinc)
- Tests typical urban stormwater metals

#### **High Kd Category** (Strong sorption, R > 300)

| Test Case | Pollutant | Kd (L/kg) | R Factor | Key Properties |
|-----------|-----------|-----------|----------|----------------|
| Lead_high | Lead | 800 | ~2,701 | Heavy metal, very high sorption |
| Pyrene_high | Pyrene | 500 | ~1,689 | PAH, high sorption, slow biodegradation (100d) |
| BaP_very_high | Benzo[a]pyrene | 2000 | ~6,751 | Carcinogenic PAH, extreme sorption |

**Expected behavior**:
- Very high sorption, potentially no breakthrough in 73 days
- >95% removal efficiency
- Equilibrium sorption model activated (R > 10)
- Tests sorption capacity limits
- May show accumulation in filter media

## Scientific Questions Addressed

### 1. **Sorption Model Performance**
- How does the adaptive sorption model (kinetic vs. equilibrium) perform?
- At what Kd does equilibrium assumption become necessary?
- Does operator splitting maintain mass balance for high R?

### 2. **Removal Efficiency vs. Kd**
- What is the relationship between Kd and removal efficiency?
- Is there a "sweet spot" for Kd where removal is optimized?
- How much does biodegradation contribute vs. sorption?

### 3. **Breakthrough Behavior**
- How does breakthrough time scale with retardation factor?
- Do high-Kd pollutants break through during 73-day simulation?
- What is the shape of breakthrough curves for different Kd ranges?

### 4. **Long-Term Sorption Capacity**
- Do any test cases show sorption site saturation?
- How does accumulated sorbed mass compare to media capacity?
- Are capacity limitations evident for very high Kd pollutants?

### 5. **Mass Balance Stability**
- Does mass balance error remain low (<2%) across all Kd ranges?
- Are there numerical issues for extreme Kd values?
- How does timestep (20s) affect stability?

## Test Configuration

### Common Parameters (All Tests)
- **Simulation duration**: 73 days (315,355 timesteps)
- **Timestep (dt)**: 20 seconds
- **Filter porosity (nf)**: 0.4
- **Bulk density (ρ)**: 1.5 g/cm³
- **Fraction available (fe)**: 0.9
- **Organic carbon fraction (foc)**: From koef.txt
- **Sorption rate (alfak)**: 0.001 s⁻¹ (0.0001 s⁻¹ for PAHs)

### Variable Parameters
- **Kd**: 0.5 to 2000 L/kg (4000× range)
- **Half-life (HalfBio)**: 0 to 200 days
- **Volatilization (Kvol)**: 0 (not tested in this matrix)

## Expected Runtime

### Time Estimates (approximate, single-core)
- **Hydraulics**: 5-10 minutes (run once, shared)
- **Transport per pollutant**: 5-20 minutes (depends on Kd)
  - Low Kd: ~5 minutes
  - Medium Kd: ~10 minutes
  - High Kd: ~15-20 minutes (equilibrium sorption)

**Total estimated time**: 1-3 hours for full 9-pollutant matrix

### Output File Sizes
Each test case generates:
- `outC_[testcase].txt`: ~3-5 MB
- `outM_[testcase].txt`: ~3-5 MB
- `outCpond_[testcase].txt`: ~3-5 MB

**Total output**: ~100-150 MB for full matrix

## Success Criteria

### Numerical Performance
- ✓ Mass balance error < 2% for all test cases
- ✓ No negative concentrations
- ✓ Stable convergence (no oscillations)

### Physical Realism
- ✓ Removal efficiency increases with Kd
- ✓ Breakthrough time increases with R
- ✓ Sorbed mass < media capacity
- ✓ Effluent concentrations < influent

### Model Behavior
- ✓ Kinetic sorption used for R < 10
- ✓ Equilibrium sorption used for R > 10
- ✓ Smooth transition between sorption models
- ✓ Consistent performance across Kd ranges

## Analysis Outputs

After running `analyze_test_matrix_results.py`:

1. **Comparison Table**
   - Max/mean/final concentrations
   - Peak mass flux
   - Removal efficiency

2. **Category Analysis**
   - Average removal by Kd category
   - Performance trends

3. **Breakthrough Analysis**
   - Time to first breakthrough
   - Time to peak concentration
   - Persistence above threshold

4. **Key Insights**
   - Best/worst performing pollutants
   - Average removal across all pollutants
   - Identification of problem cases

## Potential Extensions

### Additional Test Cases
- **Nutrients with transformation**: NH4 → NO3
- **Volatile compounds**: Test Kvol parameter
- **Different media properties**: Vary foc, porosity
- **Different storm patterns**: Select specific events from 73-day period

### Sensitivity Analysis
- Vary sorption rate (alfak)
- Vary biodegradation rate
- Vary initial concentrations
- Test effect of filter depth

### Longer Simulations
- Repeat 73-day sequence for 1 year
- Test sorption capacity exhaustion
- Evaluate media replacement timing

## References

- See `2018_DATA_REVIEW.md` for input data details
- See `CODE_ARCHITECTURE_REVIEW.md` for model documentation
- See `SORPTION_CAPACITY_LIMITATIONS.md` for capacity concerns
- See `SETUP_1YEAR_SIMULATION_GUIDE.md` for setup instructions

## Running the Test Matrix

```bash
# View this file first
cat TEST_MATRIX_DESIGN.md

# Run full test matrix (1-3 hours)
python run_pollutant_test_matrix.py

# Analyze results
python analyze_test_matrix_results.py
```

## Quick Test Option

For initial testing or debugging, modify `run_pollutant_test_matrix.py` to use subset:

```python
# Test only 3 cases (one from each category)
TEST_CASES = [
    TEST_CASES[0],  # NO3 (low)
    TEST_CASES[4],  # Copper (medium)
    TEST_CASES[6],  # Lead (high)
]
```

Runtime: ~30-40 minutes for 3-case subset
