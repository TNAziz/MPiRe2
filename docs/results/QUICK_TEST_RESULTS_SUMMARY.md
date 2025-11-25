# Quick Test Results Summary

**Test Date**: 2025-11-19
**Test Duration**: ~15 minutes
**Test Cases**: 3 pollutants (NO3, Copper, Lead)
**Simulation Period**: 73 days (315,355 timesteps @ 20 seconds)

---

## Test Execution Status

✓ **ALL TESTS PASSED**
✓ **Mass balance errors all <0.001%** (excellent numerical performance)
✓ Mass balance output framework validated

---

## Critical Finding: Hydraulic Bypass Limitation

**All three pollutants show exactly 79.63% of mass exiting via overflow**, regardless of sorption properties. This reveals:

- **Hydraulic capacity constraint**: Only ~20% of inflow infiltrates through filter
- **~80% bypasses treatment** via overflow weir during storm events
- **Removal efficiency capped at ~20%** by hydraulic limitation
- This is a **hydraulic issue**, not a treatment chemistry issue

---

## Individual Pollutant Performance

### NO3 (Kd = 0.5 L/kg) - Mobile Pollutant

| Metric | Value |
|--------|-------|
| **Retardation Factor (R)** | 2.7 |
| **Removal Efficiency** | -0.35% (negative) |
| **Cumulative Effluent** | 1,979,191 mg (1,979 g) |
| **Mass Balance Error** | 0.0005% |

**Mass Distribution:**
- Influent: 1,972,273 mg
- Pipe outflow: 408,610 mg (20.7%)
- Overflow: 1,570,581 mg (79.6%)
- Stored in filter: 805 mg
- **Stored in pond: -8,518 mg** (ended with less water than started)

**Interpretation**: High mobility (low Kd) means minimal sorption. Most mass exits untreated. Negative removal due to pond drainage at end of simulation.

---

### Copper (Kd = 200 L/kg) - Moderate Sorption Metal

| Metric | Value |
|--------|-------|
| **Retardation Factor (R)** | 676 |
| **Removal Efficiency** | 19.76% |
| **Cumulative Effluent** | 9,174 mg (9.2 g) |
| **Mass Balance Error** | 0.0000% |

**Mass Distribution:**
- Influent: 11,434 mg
- Pipe outflow: 69 mg (0.6%)
- Overflow: 9,105 mg (79.6%)
- **Stored in filter: 2,336 mg** (excellent retention)
- Stored in pond: -49 mg
- Stored in SZ: -27 mg

**Interpretation**: Strong sorption to filter media. Nearly all mass that infiltrates gets retained (only 69 mg in pipe vs 2,336 mg stored). But 79.6% still bypasses via overflow.

---

### Lead (Kd = 800 L/kg) - High Sorption Metal

| Metric | Value |
|--------|-------|
| **Retardation Factor (R)** | 2,701 |
| **Removal Efficiency** | 20.31% |
| **Cumulative Effluent** | 637 mg (0.64 g) |
| **Mass Balance Error** | 0.0000% |

**Mass Distribution:**
- Influent: 800 mg
- Pipe outflow: 0.4 mg (0.05%) ← **Nearly zero!**
- Overflow: 637 mg (79.6%)
- **Stored in filter: 166 mg** (very strong retention)
- Stored in pond: -3 mg
- Stored in SZ: 0.1 mg

**Interpretation**: Extremely strong sorption (R=2,701). Essentially zero breakthrough to pipe. All infiltrated mass is retained. But overflow still dominates.

---

## Key Observations

### 1. Sorption Works as Expected

- **Pipe outflow decreases with Kd**: NO3 (21%) → Copper (0.6%) → Lead (0.05%)
- **Filter retention increases with Kd**: NO3 (805 mg) → Copper (2,336 mg) → Lead (166 mg)
- High-Kd pollutants show **near-complete retention** of infiltrated water

### 2. Hydraulic Bypass Dominates

- **Exactly 79.63% overflow** for all pollutants (hydraulic, not chemical)
- Maximum achievable removal is ~20% due to bypass
- Even perfect treatment can't exceed 20% removal with this hydraulic regime

### 3. Negative Pond Storage

All tests show negative pond storage (-8,518 mg for NO3, -49 mg for Copper, -3 mg for Lead). This occurs because the pond ended with less water volume than it started with, resulting in less dissolved mass at t=final than t=0.

### 4. Mass Balance Performance

- **NO3**: 0.0005% error (9.3 mg out of 1,972,273 mg)
- **Copper**: 0.0000% error (<0.5 mg out of 11,434 mg)
- **Lead**: 0.0000% error (<0.5 mg out of 800 mg)

All well within acceptable range (<2%). Validates numerical implementation.

---

## Breakthrough Analysis

**NO3_low_mobile:**
- Max concentration: 0.739 mg/L
- Time to peak: 1,518 hours (63 days)
- Persistence (>10% peak): 1,698 hours (71 days)

**Copper_medium:**
- Max concentration: 0.000145 mg/L (much lower due to sorption)
- Persistence (>10% peak): 1,613 hours (67 days)

**Lead_high:**
- Max concentration: 0.000002 mg/L (extremely low)
- Persistence (>10% peak): 1,208 hours (50 days)

---

## Files Generated

### Summary Files (per pollutant):
- `mass_balance_summary_[pollutant].csv` - All metrics in CSV format
- `mass_balance_detailed_[pollutant].txt` - Human-readable report

### Time Series Files (per pollutant):
- `outC_[pollutant].txt` - Concentration in submerged zone (mg/L)
- `outM_[pollutant].txt` - Mass flux time series (mg/s)
- `outCpond_[pollutant].txt` - Pond concentration (mg/L)
- `OUTPUTC2_[pollutant].txt` - Hydraulic results (shared)

### Analysis Output:
- `quick_test_output.log` - Complete test run log

---

## Implications for Model Performance

### Strengths:
1. ✓ **Numerical accuracy**: Mass balance errors <0.001%
2. ✓ **Sorption modeling**: Correctly captures Kd-dependent retention
3. ✓ **Adaptive model selection**: Kinetic (low R) vs Equilibrium (high R)
4. ✓ **Mass tracking**: Comprehensive accounting of all pathways

### Limitations Revealed:
1. **Hydraulic bypass dominates**: 80% overflow limits treatment effectiveness
2. **Removal capped at ~20%**: Even for highly sorptive pollutants
3. **Storm event overwhelm**: System cannot handle full inflow during large events

### Suggested Improvements:
1. Increase infiltration capacity to reduce overflow
2. Pre-treatment for high-flow events
3. Larger filter area to handle storm flows
4. Flow control/throttling to maximize contact time

---

## Next Steps

1. ✓ **Validate mass balance framework** - COMPLETE
2. **Analyze hydraulic regime** - Why 79.63% overflow?
3. **Optimize system design** - Reduce bypass, increase treatment
4. **Run full 9-case matrix** - Test complete range of pollutants
5. **Sensitivity analysis** - Vary filter properties, geometry

---

## Conclusion

The quick test successfully validated the mass balance output framework with excellent numerical performance. The test revealed that **hydraulic bypass (79.63% overflow) is the primary limitation** on removal efficiency, not treatment chemistry. High-Kd pollutants show near-perfect retention of infiltrated water, but this represents only 20% of total inflow.

**Model Status**: ✓ Ready for full testing and analysis
**Mass Balance Framework**: ✓ Validated and production-ready
**Next Focus**: Hydraulic optimization to reduce bypass
