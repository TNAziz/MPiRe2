# Contaminant Parameter Sensitivity Analysis Guide

## Overview

Specialized sensitivity analysis for **contaminant transport parameters** with emphasis on:
- **Mass conservation** (mass balance error tracking)
- **Removal efficiency** (treatment performance)
- **Removal pathway breakdown** (biodegradation, volatilization, storage, effluent)

**Hydraulic Conditions**: Uses **2018 field data** - 1 full year of real stormwater runoff (365 days, 14,307 m³ total inflow). See [CONTAMINANT_SENSITIVITY_HYDRAULIC_CONDITIONS.md](CONTAMINANT_SENSITIVITY_HYDRAULIC_CONDITIONS.md) for complete details.

**Status**: ✓ Ready to use

---

## Quick Start

### Validation Test (Recommended First)

Test that the script works correctly:

```bash
python test_contaminant_sensitivity.py
```

**Runtime**: ~5 minutes (1 simulation)

**What it tests**:
- File I/O functions
- Parameter modification
- Single simulation execution
- Metrics extraction

---

### Full Sensitivity Analysis

Run comprehensive analysis of all 4 contaminant parameters:

```bash
python run_contaminant_sensitivity.py
```

**Runtime**: ~2-3 hours (25 simulations)

**Output files**:
- `outputs/contaminant_sensitivity_results.csv` - Full results table
- `outputs/contaminant_mass_balance_tracking.csv` - Detailed mass balance
- `outputs/contaminant_sensitivity_summary.txt` - Text report
- `outputs/plots/contaminant_sensitivity_comprehensive.png` - Visualization

---

## Parameters Tested

### 1. **Kd** - Partition Coefficient (Sorption Strength)

**Range**: 0.0 to 10,000 L/kg
**Test points**: [0.0, 0.5, 5.0, 50.0, 200.0, 800.0, 2000.0, 10000.0]
**Baseline**: 800.0 L/kg (high sorption, similar to Lead)

**Physical meaning**:
- **0 L/kg**: Conservative tracer (no sorption)
- **0.5 L/kg**: Very weak sorption (highly mobile contaminants)
- **50 L/kg**: Moderate sorption (Zinc, some organics)
- **200 L/kg**: Moderate-high sorption (Copper)
- **800 L/kg**: High sorption (Lead, some PAHs)
- **10,000 L/kg**: Very high sorption (GAC-amended media)

**Expected sensitivity**: **CRITICAL** - Direct control of removal

**Retardation factor**:
```
R = 1 + (ρ_b × Kd) / nf
```
For Kd = 800 L/kg: R ≈ 56 (contaminant travels 56× slower than water)

---

### 2. **t_1/2** - Biodegradation Half-Life

**Range**: 0.0 to 365 days
**Test points**: [0.0, 1.0, 7.0, 30.0, 100.0, 365.0]
**Baseline**: 0.0 days (conservative tracer)

**Physical meaning**:
- **0 days**: No biodegradation (metals, conservative tracers)
- **1 day**: Very rapid degradation (simple organics, caffeine)
- **7 days**: Fast degradation (phenols, some pesticides)
- **30 days**: Moderate degradation (PAHs, atrazine)
- **100 days**: Slow degradation (complex organics)
- **365 days**: Very slow degradation (recalcitrant compounds)

**Expected sensitivity**: HIGH for biodegradable organics, LOW for metals

**Degradation rate**:
```
k_bio = ln(2) / t_1/2
```
For t_1/2 = 30 days: k = 0.023 day⁻¹

---

### 3. **Kvol** - Volatilization Rate Constant

**Range**: 0.0 to 1.0 day⁻¹
**Test points**: [0.0, 0.001, 0.01, 0.1, 0.5, 1.0]
**Baseline**: 0.0 day⁻¹ (non-volatile)

**Physical meaning**:
- **0.0**: Non-volatile (metals, high MW organics)
- **0.001**: Low volatility (semi-volatile organics)
- **0.01**: Moderate volatility (some VOCs)
- **0.1**: High volatility (benzene, toluene)
- **1.0**: Very high volatility (light VOCs)

**Expected sensitivity**: LOW to MEDIUM (VOCs only)

**Note**: Only relevant for volatile organic compounds (VOCs). Metals have Kvol = 0.

---

### 4. **alpha_k** - Sorption Kinetics Rate Constant

**Range**: 0.0 to 0.01 s⁻¹
**Test points**: [0.0, 0.0001, 0.0005, 0.001, 0.005, 0.01]
**Baseline**: 0.0001 s⁻¹

**Physical meaning**:
- **0.0**: Equilibrium sorption (instantaneous)
- **0.0001**: Slow kinetics (10,000s = 2.8 hrs to equilibrate)
- **0.001**: Moderate kinetics (1,000s = 17 min to equilibrate)
- **0.01**: Fast kinetics (100s = 1.7 min to equilibrate)

**Expected sensitivity**: MEDIUM (affects time to reach equilibrium)

**Equilibration time**:
```
t_eq ≈ 3 / alpha_k
```
For alpha_k = 0.0001 s⁻¹: t_eq ≈ 8.3 hours

**Model selection**:
- **Equilibrium model** (alpha_k = 0): Use when R > 10 or residence time >> t_eq
- **Kinetic model** (alpha_k > 0): Use when R ≤ 10 or short residence time

---

## Output Metrics

### Primary Metrics

1. **Removal Efficiency (%)**
   ```
   Removal = (Mass_in - Mass_effluent) / Mass_in × 100%
   ```
   Target: >70% for bioretention systems

2. **Mass Balance Error (%)**
   ```
   Error = |Mass_in - Mass_out - Mass_stored - Mass_removed| / Mass_in × 100%
   ```
   Acceptable: <0.01% (excellent), <0.1% (good)

### Mass Pathway Breakdown

3. **Mass to Underdrain Pipe** (mg, % of input)
4. **Mass to Overflow** (mg, % of input)
5. **Mass Biodegraded** (mg, % of input)
6. **Mass Volatilized** (mg, % of input)
7. **Mass Stored in System** (mg, % of input)
   - Stored in pond
   - Stored in filter (sorbed + dissolved)
   - Stored in submerged zone

### Verification Metrics

8. **Runtime** (seconds) - computational efficiency
9. **Mass Input** (mg) - total contaminant load
10. **Mass Effluent** (mg) - total discharge

---

## Understanding Results

### Example Result Interpretation

```
Parameter: Kd = 50 L/kg (moderate sorption)
  Removal efficiency: 65.3% (Δ = -22.7% from baseline)
  Mass balance error: 0.0003%
  Biodegraded: 0.0% of input (no biodegradation at baseline)
  Stored: 58.2% of input (mostly sorbed to media)
  Pipe out: 8.1% of input
  Overflow: 33.7% of input
```

**Interpretation**:
- Moderate Kd (50 L/kg) removes 65% vs. 88% at high Kd (800 L/kg)
- Most removed mass is **stored** in filter media (not degraded)
- Mass balance is excellent (0.0003% error)
- Lower sorption → more overflow and pipe discharge

---

### Tornado Plot

Shows sensitivity ranking by removal efficiency range.

**Reading the plot**:
- **Longest bar** = most sensitive parameter
- **Green (right)** = increased removal
- **Red (left)** = decreased removal

**Expected ranking** (highest to lowest sensitivity):
1. **Kd**: Dominant control (60-80% range expected)
2. **t_1/2**: Moderate effect (10-30% range for degradable organics)
3. **alpha_k**: Small effect (5-10% range)
4. **Kvol**: Minimal effect (0-5% range for most contaminants)

---

### Mass Balance Error Plot

Shows numerical accuracy across parameter space.

**Reading the plot**:
- **Points below 0.01% line**: Excellent mass conservation
- **Points above 0.1% line**: Investigate numerical issues

**Common causes of high error**:
- Extreme Kd values (>5000 L/kg) with equilibrium model
- Very fast kinetics (alpha_k > 0.005) with large timestep
- Solution: Use kinetic model or reduce dt

---

### Removal Pathways Stacked Bar Chart

Shows where mass goes for each parameter scenario.

**Components** (bottom to top):
1. **Stored** (gray): Remaining in system at end
2. **Biodegraded** (green): Transformed by microbes
3. **Volatilized** (light blue): Lost to atmosphere
4. **Pipe out** (orange): Discharged through underdrain
5. **Overflow** (red): Bypassed through weir

**Ideal scenario**:
- Large green bar (biodegradation)
- Small red bar (minimal overflow)

**Metals scenario**:
- Large gray bar (storage, since no biodegradation)
- Removal = storage (temporary, not permanent)

---

## Interpreting Mass Conservation

### Excellent Mass Balance (Error < 0.01%)

**Characteristics**:
- Numerical methods working well
- Results are trustworthy
- Can use for calibration/prediction

**Example**:
```
Mass Input:     9,861,363 mg
Mass Output:    1,181,354 mg
Mass Stored:    8,680,008 mg
Mass Removed:   0 mg (no biodeg/vol)
Error:          2 mg (0.00002%)
```

---

### Acceptable Mass Balance (0.01% < Error < 0.1%)

**Characteristics**:
- Minor numerical errors
- Results still useful
- Note in documentation

**Possible causes**:
- Numerical diffusion in advection
- Rounding errors accumulated over 1 year
- Coarse spatial discretization

**Action**: Document error magnitude in results

---

### Poor Mass Balance (Error > 0.1%)

**Characteristics**:
- Significant numerical issues
- Results questionable
- Requires investigation

**Possible causes**:
1. **Timestep too large**: dt=100s may be unstable for:
   - Very high Ks (>0.40 m/s)
   - Very fast kinetics (alpha_k > 0.005 s⁻¹)

2. **Parameter combination issues**:
   - Extreme Kd (>5000) with equilibrium model
   - Very low porosity (nf < 0.3) with high Kd

3. **Model bug**: Check source code

**Action**:
- Reduce dt (try dt=20s)
- Use kinetic sorption model
- Check input file validity

---

## Contaminant-Specific Recommendations

### Heavy Metals (Cu, Pb, Zn)

**Test parameters**:
```python
Kd_range = [20, 50, 100, 200, 500, 1000, 2000]  # Metal-specific
t_half = 0.0  # Metals don't degrade
Kvol = 0.0    # Metals don't volatilize
alpha_k = 0.0 # Use equilibrium model
```

**Key insight**: Removal = storage (temporary sequestration)

---

### Organic Pollutants (PAHs, Pesticides)

**Test parameters**:
```python
Kd_range = [1, 5, 10, 50, 100, 500, 2000]  # Compound-specific
t_half_range = [1, 7, 30, 100, 365]        # Degradability
Kvol = 0.0 to 0.01  # Most are non-volatile
alpha_k = 0.0001    # Moderate kinetics
```

**Key insight**: Removal = storage + biodegradation (permanent removal possible)

---

### Volatile Organic Compounds (VOCs)

**Test parameters**:
```python
Kd_range = [0.1, 0.5, 1, 5, 10]  # Generally low sorption
t_half_range = [1, 7, 30]        # Often biodegradable
Kvol_range = [0.01, 0.1, 0.5, 1.0]  # VOC-specific
alpha_k = 0.001  # Faster kinetics
```

**Key insight**: Removal = biodegradation + volatilization (storage minimal)

---

## Customizing the Analysis

### Modify Test Points

Edit `run_contaminant_sensitivity.py`:

```python
CONTAMINANT_PARAMS = {
    'Kd': {
        'test_points': [10, 50, 100, 200, 500],  # Custom range for Cu
        # ... other settings
    },
}
```

### Modify Baseline

```python
BASELINE_CONTAM = {
    't_half': 30.0,   # Change to biodegradable organic
    'Kd': 200.0,      # Change to copper
    # ... other parameters
}
```

---

## Expected Runtime

**Single simulation**: 5-7 minutes
**Full analysis**: 2-3 hours

**Breakdown**:
- Baseline: 1 simulation
- Kd: 8 test points
- t_1/2: 6 test points
- Kvol: 6 test points
- alpha_k: 6 test points
- **Total: 27 simulations**

**Tips to speed up**:
1. Reduce test points (e.g., 5 instead of 8 for Kd)
2. Run on faster machine
3. Close other applications during run

---

## Troubleshooting

### ERROR: Simulation failed

**Check**:
1. Hydraulic model inputs (geom.txt, design.txt, koef.txt)
2. Input time series (hydrograph, Cin, PET)
3. Python environment (numpy, matplotlib)

**Test hydraulic model alone**:
```bash
python BioretentionFieldCell2_LW.py
```

---

### WARNING: Mass balance error > 0.1%

**Likely causes**:
- Parameter value outside stable range
- Timestep too large for parameter combination

**Solutions**:
1. Narrow parameter range
2. Reduce dt in geom.txt (change 100 to 20)
3. Use kinetic sorption for extreme Kd

---

### Results show no sensitivity to t_1/2

**Expected** if:
- Testing metals (t_1/2 = ∞, no biodegradation)
- Residence time << t_1/2 (insufficient time to degrade)

**Example**:
- Residence time: 14 hours
- t_1/2: 365 days
- Degradation in 14 hrs: only 0.2% of contaminant

---

### Results show no sensitivity to Kvol

**Expected** if:
- Testing non-volatile compounds (Kvol = 0)
- Ponding time is minimal (volatilization requires air-water interface)

**Note**: Volatilization primarily occurs in pond, not filter

---

## Next Steps After Analysis

### 1. Parameter Prioritization

Based on sensitivity ranking, prioritize measurement/calibration:

**High sensitivity** → Measure accurately (lab tests, field sampling)
**Low sensitivity** → Use literature values (less critical)

---

### 2. Calibration Strategy

**Recommended order**:
1. **Kd**: Batch sorption tests with site media and target contaminant
2. **t_1/2**: Literature values for contaminant class, adjust if needed
3. **alpha_k**: Fix to 0 (equilibrium) unless R < 10
4. **Kvol**: Literature values for specific compound

---

### 3. Uncertainty Analysis

Use sensitivity results to quantify prediction uncertainty:

```
Output_uncertainty ≈ Σ (Sensitivity_i × Parameter_uncertainty_i)
```

**Example**:
- Kd uncertainty: ±50% → ±15% removal efficiency
- t_1/2 uncertainty: ±30% → ±5% removal efficiency
- **Total uncertainty: ±16%** (combined)

---

### 4. Design Optimization

Identify which parameters can be controlled through design:

**Controllable**:
- Media selection → controls Kd (use GAC/biochar for higher Kd)
- Depth → affects residence time (deeper = more biodegradation)

**Not controllable**:
- Contaminant properties (Kd, t_1/2, Kvol) → site-specific

---

## Summary

### Key Takeaways

1. **Kd dominates** removal efficiency for most contaminants
2. **t_1/2 matters** for biodegradable organics only
3. **Kvol matters** for VOCs only
4. **alpha_k has minor effect** for typical residence times
5. **Mass balance error < 0.01%** indicates excellent numerical accuracy

### Quick Reference

| Parameter | Typical Range | Expected Sensitivity | When It Matters |
|-----------|---------------|---------------------|-----------------|
| Kd | 0.1-10,000 L/kg | CRITICAL | All contaminants |
| t_1/2 | 1-365 days | HIGH | Biodegradable organics |
| Kvol | 0.001-1.0 day⁻¹ | LOW-MEDIUM | VOCs only |
| alpha_k | 0-0.01 s⁻¹ | MEDIUM | Low R or short residence time |

---

**Ready to run?**

```bash
# Quick test (5 min)
python test_contaminant_sensitivity.py

# Full analysis (2-3 hours)
python run_contaminant_sensitivity.py
```

**Questions?** Check the code comments in [run_contaminant_sensitivity.py](run_contaminant_sensitivity.py) for implementation details.
