# Running Test Simulations - Instructions

## Prerequisites

The bioretention model requires:
- **Python 3.10+** (tested with Python 3.12)
- **numpy**
- **matplotlib** (for visualization scripts)

Install dependencies:
```bash
pip install numpy matplotlib
```

Or on Windows with your existing Python 3.12:
```bash
"C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe" -m pip install numpy matplotlib
```

---

## Quick 3-Case Test (~30-40 minutes)

Test one representative from each Kd category to validate the framework:

```bash
python run_quick_test.py --yes
```

This will:
1. **Prepare inputs** for 3 pollutants:
   - NO3 (Kd=0.5 L/kg) - Low Kd, mobile
   - Copper (Kd=200 L/kg) - Medium Kd, moderate sorption
   - Lead (Kd=800 L/kg) - High Kd, strong sorption

2. **Run hydraulics** once (shared by all 3 cases)

3. **Run transport** for each pollutant

4. **Generate mass balance outputs**:
   - `mass_balance_summary_[testcase].csv`
   - `mass_balance_detailed_[testcase].txt`

### Analyze Quick Test Results

```bash
python analyze_test_matrix_results.py
```

This shows:
- Comparison table with Kd, removal %, cumulative effluent, mass error
- Category averages
- Detailed mass balance breakdown
- Key insights and performance summary

---

## Full 9-Case Test Matrix (1-3 hours)

Test complete range of pollutant properties:

```bash
python run_pollutant_test_matrix.py
```

Follow the prompts or add `--yes` flag (not yet implemented for full matrix).

This tests:
- **Low Kd (3 cases)**: NO3, Atrazine, Caffeine
- **Medium Kd (3 cases)**: Zinc, Copper, Cadmium
- **High Kd (3 cases)**: Lead, Pyrene, Benzo[a]pyrene

---

## Expected Output Structure

After running tests, `outputs/` will contain:

### For each test case:
```
outC_[testcase].txt                     # Concentration time series
outM_[testcase].txt                     # Mass flux time series
outCpond_[testcase].txt                 # Pond concentration
mass_balance_summary_[testcase].csv      # ⭐ Mass balance metrics CSV
mass_balance_detailed_[testcase].txt     # ⭐ Human-readable report
```

### Shared:
```
OUTPUTC2.txt                            # Hydraulic results
```

---

## Viewing Results

### Quick Summary

Check the KEY RESULTS at the end of each transport run:

```
================================================================================
KEY RESULTS
================================================================================
Cumulative Effluent Mass:  234.56 mg (0.2346 g)
Removal Efficiency:        89.34 %
Mass Balance Error:        0.0045 %
================================================================================
```

### Detailed Report

View the human-readable file:
```bash
cat outputs/mass_balance_detailed_NO3_low_mobile.txt
```

### CSV Data

Import into Excel or read programmatically:
```python
import csv

with open('outputs/mass_balance_summary_Copper_medium.csv', 'r') as f:
    reader = csv.DictReader(f)
    mb = next(reader)

    print(f"Removal: {mb['removal_efficiency_percent']}%")
    print(f"Effluent: {mb['cumulative_effluent_mass_mg']} mg")
    print(f"Error: {mb['mass_balance_error_closure_percent']}%")
```

---

## Troubleshooting

### ModuleNotFoundError: No module named 'numpy'

**Solution**: Install dependencies
```bash
pip install numpy matplotlib
```

### EOFError when running scripts

**Solution**: Use the `--yes` flag to skip interactive prompts
```bash
python run_quick_test.py --yes
```

### File not found errors

**Solution**: Make sure you're in the repository root directory:
```bash
cd /path/to/MPiRe2
ls *.py  # Should see hydraulics.py, transport.py, etc.
```

### Model runs very slowly

**Expected behavior**:
- 73-day simulation with 315,355 timesteps takes time
- Hydraulics: 5-10 minutes
- Transport: 5-20 minutes per pollutant (depends on Kd)

**Tips**:
- Run in background: `python run_quick_test.py --yes > test.log 2>&1 &`
- Monitor progress: `tail -f test.log`

---

## What Gets Created

### Phase 1: Input Preparation

When you run `prepare_1year_simulation.py` or the test scripts:

```
data/inputs/hydrograph_resampled_[testcase].txt   # 315k lines of flow data
data/inputs/Cin_[testcase].txt                    # 315k lines of concentrations
data/inputs/PET_[testcase].txt                    # 315k lines of ET data
data/inputs/geom.txt                              # Updated with dt=20 seconds
```

### Phase 2: Hydraulic Simulation

When you run `hydraulics.py`:

```
outputs/OUTPUTC2.txt                              # All hydraulic results
```

Contains columns:
- t, Qin, Qover, Qpf, Qinfp, Qfs, Qhc, Qet, Qinfsz, Qpipe
- hp (pond depth), s (filter saturation), hsz (submerged zone depth)

### Phase 3: Transport Simulation

When you run `transport.py`:

```
outputs/outC.txt                                  # SZ concentration
outputs/outM.txt                                  # Mass flux
outputs/outCpond.txt                              # Pond concentration
outputs/mass_balance_summary.csv                  # ⭐ Complete metrics
outputs/mass_balance_detailed.txt                 # ⭐ Formatted report
```

---

## Next Steps After Running Tests

### 1. Review Mass Balance

Check that all tests have mass balance error < 2%:
```bash
python analyze_test_matrix_results.py | grep "Mass balance"
```

### 2. Compare Removal Efficiency

See how removal scales with Kd:
```bash
python analyze_test_matrix_results.py | grep "Removal"
```

### 3. Examine Cumulative Effluent

Total mass released for each pollutant:
```bash
python analyze_test_matrix_results.py | grep "Effluent"
```

### 4. Create Visualizations

Plot concentration time series:
```python
import matplotlib.pyplot as plt
import numpy as np

# Load concentration data
conc = np.loadtxt('outputs/outC_Copper_medium.txt')
times_days = np.arange(len(conc)) * 20 / 86400  # Convert to days

plt.figure(figsize=(12, 4))
plt.plot(times_days, conc)
plt.xlabel('Time (days)')
plt.ylabel('Concentration (mg/L)')
plt.title('Copper - Submerged Zone Concentration (73 days)')
plt.grid(True, alpha=0.3)
plt.savefig('outputs/copper_concentration.png', dpi=150)
plt.show()
```

### 5. Export Results Summary

Create a summary CSV of all test cases:
```bash
python -c "
import csv
from pathlib import Path

results = []
for f in Path('outputs').glob('mass_balance_summary_*.csv'):
    with open(f, 'r') as file:
        reader = csv.DictReader(file)
        mb = next(reader)
        results.append({
            'Test Case': f.stem.replace('mass_balance_summary_', ''),
            'Kd (L/kg)': mb['Kd_L_per_kg'],
            'Removal (%)': mb['removal_efficiency_percent'],
            'Effluent (mg)': mb['cumulative_effluent_mass_mg'],
            'Error (%)': mb['mass_balance_error_closure_percent']
        })

# Write summary
with open('outputs/all_results_summary.csv', 'w', newline='') as f:
    if results:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

print('Summary saved to outputs/all_results_summary.csv')
"
```

---

## Performance Expectations

### Quick Test (3 cases):
- **Total time**: 30-40 minutes
- **Disk space**: ~150 MB
- **Files created**: ~20 files

### Full Matrix (9 cases):
- **Total time**: 1-3 hours
- **Disk space**: ~500 MB
- **Files created**: ~60 files

### Per Test Case:
- **Input files**: ~20 MB each (315k timesteps)
- **Output files**: ~15 MB each
- **Mass balance files**: < 1 MB

---

## Tips for Success

1. **Start with quick test** to validate setup before full matrix

2. **Check mass balance error** - Should be < 2% for all cases

3. **Monitor disk space** - Each test case generates ~35 MB

4. **Run in background** for long tests:
   ```bash
   nohup python run_pollutant_test_matrix.py --yes > test.log 2>&1 &
   ```

5. **Check progress** while running:
   ```bash
   tail -f test.log
   ```

6. **Save results** before running new tests (files get overwritten)

---

## Documentation Reference

- `2018_DATA_REVIEW.md` - Analysis of input data
- `SETUP_1YEAR_SIMULATION_GUIDE.md` - Detailed setup guide
- `TEST_MATRIX_DESIGN.md` - Test matrix design and rationale
- `MASS_BALANCE_OUTPUT_DOCUMENTATION.md` - Output file formats
- `CODE_ARCHITECTURE_REVIEW.md` - Model documentation

---

## Getting Help

If you encounter issues:

1. **Check this file** for troubleshooting section above
2. **Review error messages** in terminal or log file
3. **Verify prerequisites** (numpy, matplotlib installed)
4. **Check file paths** (run from repository root)
5. **Review documentation** files listed above

Common issues and solutions are documented in the troubleshooting section.
