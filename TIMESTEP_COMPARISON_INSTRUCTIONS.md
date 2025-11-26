# Timestep Comparison: dt=100s vs dt=20s - Instructions

This document provides step-by-step instructions to run the timestep comparison for the 1-year 2018 simulation.

---

## Summary

We're comparing:
- **dt=20s** (1,576,771 timesteps) - High resolution reference
- **dt=100s** (315,355 timesteps) - Faster alternative

**Goal:** Verify that dt=100s provides acceptable accuracy with ~5× speedup.

---

## Prerequisites

✓ **Already completed:**
- Resampled 100s data to 20s resolution (files created: `hydrograph_resampled_20s.txt`, `Cin_20s.txt`, `PET_20s.txt`)
- Fixed Unicode encoding errors in `transport.py`
- Created comparison scripts

---

## Option 1: Full Comparison (Recommended)

### What it does:
Runs 6 test cases at both timesteps (12 simulations total):
1. Hydraulic Only (no contaminant)
2. Conservative Tracer (Kd=0)
3. Light Sorption (Kd=0.5)
4. Moderate Sorption (Kd=50)
5. Copper Reference (Kd=200)
6. High Sorption (Kd=800)

### How to run:
```bash
python compare_timesteps_simple.py
```

### Expected runtime:
- **30-60 minutes** (depends on your machine)
- Each dt=20s simulation: ~25-30 seconds
- Each dt=100s simulation: ~5-6 seconds

### Output files:

**Hydraulic results:**
```
outputs/OUTPUTC2_[TestName]_dt20s.txt   (207 MB each)
outputs/OUTPUTC2_[TestName]_dt100s.txt  (42 MB each)
```

**Transport results:**
```
outputs/outC_[TestName]_dt20s.txt       (34 MB each)
outputs/outC_[TestName]_dt100s.txt      (7 MB each)
```

**Summary:**
```
outputs/timestep_comparison_summary.txt
outputs/plots/timestep_comparison_comprehensive.png
```

### What you'll see:
```
================================================================================
COMPREHENSIVE TIMESTEP COMPARISON: dt=100s vs dt=20s
1-Year Simulation with 2018 Data
================================================================================

################################################################################
# Test Case: Hydraulic_Only
# Pure water balance (no contaminant)
################################################################################

================================================================================
Running: Hydraulic_Only with dt=20s
Description: Pure water balance (no contaminant)
================================================================================
  [1/2] Running hydraulic model...
  Hydraulic model completed in 26.15s
  Total runtime: 26.15s

================================================================================
Running: Hydraulic_Only with dt=100s
Description: Pure water balance (no contaminant)
================================================================================
  [1/2] Running hydraulic model...
  Hydraulic model completed in 5.49s
  Total runtime: 5.49s

================================================================================
COMPARISON: dt=20s vs dt=100s
================================================================================

Runtime Comparison:
  dt=20s:  26.15s
  dt=100s: 5.49s
  Speedup: 4.76x

Hydraulic Comparison:
  Peak pond depth:
    dt=20s:  0.7299 m
    dt=100s: 0.6964 m
  Total outflow:
    dt=20s:  14184.02 m^3
    dt=100s: 14229.95 m^3
    Difference: 0.32%

[... continues for all 6 test cases ...]
```

---

## Option 2: Quick Single Test (Fast Check)

### What it does:
Runs only the **Moderate Sorption (Kd=50)** test case at both timesteps.

### How to run:
```bash
python compare_single_test.py
```

### Expected runtime:
- **5-10 minutes**

### Use this when:
- You want to quickly verify the comparison works
- Testing after making changes
- Need fast results to check one condition

### Output:
```
outputs/OUTPUTC2_Kd50_dt20s.txt
outputs/OUTPUTC2_Kd50_dt100s.txt
outputs/outC_Kd50_dt20s.txt
outputs/outC_Kd50_dt100s.txt
```

---

## Troubleshooting

### If you get Unicode errors:
The transport.py file had Unicode checkmark symbols (✓) that cause errors on Windows. These have been fixed:
- Line 792: Changed to "Mass balance summary saved"
- Line 852: Changed to "Detailed mass balance saved to ..."

If you still see errors, check for any remaining Unicode characters:
```bash
grep -n "✓\|✗\|►\|•" core/transport.py
```

### If simulations are slow:
- This is normal for dt=20s with 1.5M+ timesteps
- Close other applications
- Consider running overnight for full comparison
- Or use Option 2 (single test) for quick results

### If you run out of disk space:
Each full test generates ~240 MB of output files. For 6 tests at 2 timesteps:
- Total storage needed: ~3 GB

Clean old outputs before running:
```bash
rm outputs/OUTPUTC2_*.txt
rm outputs/outC_*.txt
```

---

## Understanding the Results

### Key Metrics to Check:

1. **Speedup Factor**
   - Expected: ~4.8-5.0×
   - If lower: Check system load

2. **Total Outflow Difference**
   - Expected: < 1%
   - Indicates water balance accuracy

3. **Peak Pond Depth Difference**
   - Expected: < 10%
   - Shows hydraulic response accuracy

4. **Removal Efficiency Difference**
   - Expected: < 5% absolute difference
   - Tests contaminant transport accuracy

5. **Mass Balance Error**
   - Expected: < 0.01% for both timesteps
   - Quality check for numerical stability

### Example Results (from test run):

```
Test: Hydraulic_Only
  Speedup:             4.76×
  Peak depth diff:     4.6% (0.7299m vs 0.6964m)
  Total outflow diff:  0.32% (14184 vs 14230 m³)
  Status:              ✓ PASS
```

---

## After Running: Analyzing Results

### View the summary plot:
```bash
# Windows
start outputs/plots/timestep_comparison_comprehensive.png

# Linux/Mac
open outputs/plots/timestep_comparison_comprehensive.png
```

### Read the text summary:
```bash
cat outputs/timestep_comparison_summary.txt
```

### Load results in Python:
```python
import pandas as pd
import matplotlib.pyplot as plt

# Load mass balance summaries
df_20s = pd.read_csv('outputs/mass_balance_summary.csv')
df_100s = pd.read_csv('outputs/mass_balance_summary_dt100s.csv')

# Compare removal efficiencies
print(f"dt=20s:  {df_20s['removal_efficiency_percent'][0]:.2f}%")
print(f"dt=100s: {df_100s['removal_efficiency_percent'][0]:.2f}%")
```

### Compare specific hydrographs:
```python
import numpy as np
import matplotlib.pyplot as plt

# Load dt=20s
data_20s = np.loadtxt('outputs/OUTPUTC2_Moderate_Sorption_dt20s.txt', skiprows=1)
t_20s = data_20s[:, 0] / 3600  # Convert to hours
Qout_20s = (data_20s[:, 2] + data_20s[:, 9]) * 1000  # L/s

# Load dt=100s
data_100s = np.loadtxt('outputs/OUTPUTC2_Moderate_Sorption_dt100s.txt', skiprows=1)
t_100s = data_100s[:, 0] / 3600
Qout_100s = (data_100s[:, 2] + data_100s[:, 9]) * 1000

# Plot
plt.figure(figsize=(12, 6))
plt.plot(t_20s, Qout_20s, label='dt=20s', alpha=0.7, linewidth=1.5)
plt.plot(t_100s, Qout_100s, label='dt=100s', alpha=0.7, linewidth=1.5, linestyle='--')
plt.xlabel('Time (hours)')
plt.ylabel('Outflow (L/s)')
plt.title('Hydrograph Comparison: Moderate Sorption (Kd=50)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('outputs/plots/custom_comparison.png', dpi=150)
plt.show()
```

---

## Decision Criteria

### When to use dt=100s:
✓ Speedup of ~5× is achieved
✓ Water balance difference < 1%
✓ Peak flows within 10%
✓ Removal efficiency within 5%
✓ Mass balance error < 0.01%

**Use dt=100s for:**
- Long-term simulations (multi-year)
- Sensitivity analyses (many runs)
- Preliminary design
- Teaching/demonstration

### When to use dt=20s:
- Final design verification
- Regulatory submissions
- Detailed storm event analysis
- When computational time is not limiting

### Hybrid approach:
1. Use dt=100s for parameter calibration and long-term runs
2. Use dt=20s for final validation and reporting
3. Document both results to show consistency

---

## Next Steps After Comparison

1. **Document findings:**
   ```bash
   # Copy results to documentation folder
   mkdir -p documentation/timestep_validation
   cp outputs/timestep_comparison_summary.txt documentation/timestep_validation/
   cp outputs/plots/timestep_comparison_comprehensive.png documentation/timestep_validation/
   ```

2. **Archive results:**
   ```bash
   # Create timestamped archive
   timestamp=$(date +%Y%m%d_%H%M%S)
   mkdir -p archives/timestep_comparison_$timestamp
   cp outputs/OUTPUTC2_*dt*.txt archives/timestep_comparison_$timestamp/
   cp outputs/outC_*dt*.txt archives/timestep_comparison_$timestamp/
   cp outputs/timestep_comparison_summary.txt archives/timestep_comparison_$timestamp/
   ```

3. **Update model documentation:**
   - Add findings to model validation report
   - Update user guide with recommended timestep
   - Document computational performance

4. **Create publication figures:**
   - See `SIMULATION_OUTPUTS_GUIDE.md` for plotting examples
   - Customize plots for paper/report
   - Generate high-resolution versions (300+ DPI)

---

## Files Created by This Process

### Scripts:
- `compare_timesteps_simple.py` - Full 6-test comparison
- `compare_single_test.py` - Quick single test
- `resample_to_20s.py` - Data preparation (already run)

### Documentation:
- `TIMESTEP_COMPARISON_INSTRUCTIONS.md` (this file)
- `SIMULATION_OUTPUTS_GUIDE.md` - Complete output reference

### Input files (prepared):
- `data/inputs/hydrograph_resampled_20s.txt`
- `data/inputs/Cin_20s.txt`
- `data/inputs/PET_20s.txt`

### Backup files (original 100s resolution):
- `data/inputs/hydrograph_resampled_100s_backup.txt`
- `data/inputs/Cin_100s_backup.txt`
- `data/inputs/PET_100s_backup.txt`

---

## Contact & Support

- Check `SIMULATION_OUTPUTS_GUIDE.md` for output file descriptions
- See repository README for general questions
- Report bugs as GitHub issues

---

**Last Updated:** 2025-11-25
**Status:** Ready to run
**Estimated Total Runtime:** 30-60 minutes (Option 1) or 5-10 minutes (Option 2)
