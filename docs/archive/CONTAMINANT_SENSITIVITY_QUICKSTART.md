# Contaminant Sensitivity Analysis - Quick Start

## ✅ Ready to Run

All issues have been resolved. The analysis script is now properly configured to:
- Read/write [contam.txt](data/inputs/contam.txt) with correct parameter order
- Use proper model files: [core/hydraulics.py](core/hydraulics.py) and [core/transport.py](core/transport.py)
- Extract metrics from [mass_balance_summary.csv](outputs/mass_balance_summary.csv)

---

## Run the Analysis

### Option 1: Quick Validation (5 minutes)

Test that everything works:

```bash
python test_contaminant_sensitivity.py
```

**What it does**:
- Tests file I/O (read/write contam.txt)
- Runs 1 simulation with Kd=50 L/kg
- Verifies metric extraction works
- Resets parameters to baseline

**Expected output**:
```
✓ All tests passed. Script is ready to use.
```

---

### Option 2: Full Sensitivity Analysis (2-3 hours)

Run complete parameter sweep:

```bash
python run_contaminant_sensitivity.py
```

**What it does**:
- Tests 4 parameters (Kd, t_1/2, Kvol, alpha_k)
- Runs 27 simulations total
- Tracks mass conservation and removal pathways
- Generates plots and reports

**Output files**:
```
outputs/
├── contaminant_sensitivity_results.csv          # Full results table
├── contaminant_mass_balance_tracking.csv        # Detailed mass accounting
├── contaminant_sensitivity_summary.txt          # Text report
└── plots/
    └── contaminant_sensitivity_comprehensive.png  # Multi-panel visualization
```

---

## Parameters Being Tested

| Parameter | Range | Test Points | Purpose |
|-----------|-------|-------------|---------|
| **Kd** | 0 - 10,000 L/kg | 8 | Sorption strength (CRITICAL) |
| **t_1/2** | 0 - 365 days | 6 | Biodegradation rate |
| **Kvol** | 0 - 1.0 day⁻¹ | 6 | Volatilization rate |
| **alpha_k** | 0 - 0.01 s⁻¹ | 6 | Sorption kinetics rate |

**Baseline**: Kd=800 L/kg, t_1/2=0 days (conservative), Kvol=0, alpha_k=0.0001 s⁻¹

---

## Key Metrics Tracked

### Mass Conservation
- **Mass balance error** (target: <0.01%)
- Input vs. output accounting

### Removal Performance
- **Removal efficiency** (%)
- Mass removed vs. mass input

### Pathway Breakdown
Where does the contaminant go?
- Underdrain pipe discharge
- Overflow (weir bypass)
- Biodegradation (permanent removal)
- Volatilization (to atmosphere)
- Storage in system (pond, filter, submerged zone)

---

## Expected Results

### Sensitivity Ranking

**Most sensitive → Least sensitive**:

1. **Kd** (60-80% removal range)
   - Low Kd (0-10) → 10-30% removal
   - High Kd (500-10,000) → 85-95% removal

2. **t_1/2** (10-30% range for biodegradable organics)
   - Only matters if contaminant degrades
   - Metals have t_1/2 = ∞ (no effect)

3. **alpha_k** (5-10% range)
   - Affects equilibration time
   - Matters more at low retardation (R < 10)

4. **Kvol** (0-5% range)
   - Only matters for VOCs
   - Most contaminants are non-volatile

### Mass Balance Quality

Expected mass balance errors:
- **Typical**: 0.0001% - 0.001% (excellent)
- **Acceptable**: < 0.01%
- **Investigate if**: > 0.1%

---

## Interpreting Plots

### 1. Removal Efficiency vs. Parameter Value

**4 subplots** (one per parameter) showing how removal changes:
- **Steep slope** = sensitive parameter
- **Flat line** = insensitive parameter
- **Red dashed line** = baseline value

### 2. Mass Balance Error Tracking

**Semi-log plot** showing numerical accuracy:
- Points near bottom = excellent mass conservation
- Orange line = 0.01% threshold
- Red line = 0.1% threshold (warning)

### 3. Removal Pathways Stacked Bar Chart

Shows fate of contaminant for each parameter at max removal:
- **Gray**: Stored in system
- **Green**: Biodegraded (permanent)
- **Light blue**: Volatilized
- **Orange**: Pipe discharge
- **Red**: Overflow (bypass)

**Ideal**: Large green bar, small red bar

### 4. Tornado Plot (Sensitivity Ranking)

Horizontal bars showing parameter sensitivity:
- **Longest bar** = most sensitive
- **Green (right)** = increased removal
- **Red (left)** = decreased removal

---

## Troubleshooting

### Simulation Fails

**Check**:
1. Input files exist: [hydrograph_resampled.txt](data/inputs/hydrograph_resampled.txt), [Cin.txt](data/inputs/Cin.txt), [PET.txt](data/inputs/PET.txt)
2. [geom.txt](data/inputs/geom.txt) has 4 lines
3. Python can import numpy, matplotlib

**Test manually**:
```bash
python core/hydraulics.py
python core/transport.py
```

### High Mass Balance Error

**Likely causes**:
- Parameter outside stable range
- Timestep too large (dt=100s) for extreme values

**Solutions**:
- Reduce parameter range
- Use dt=20s in [geom.txt](data/inputs/geom.txt) (line 4)

### No Sensitivity to t_1/2

**Expected if**:
- Testing metals (no biodegradation)
- Residence time << half-life (insufficient time)

**Example**: 14-hour residence time with 365-day half-life → only 0.2% degradation

---

## After the Analysis

### 1. Review Results

Check [contaminant_sensitivity_summary.txt](outputs/contaminant_sensitivity_summary.txt) for:
- Parameter ranking by sensitivity
- Removal efficiency ranges
- Mass balance quality

### 2. Prioritize Calibration

**High sensitivity** → Measure accurately (lab tests)
**Low sensitivity** → Use literature values

Typical priorities:
1. **Kd**: Batch sorption tests (site media + target contaminant)
2. **t_1/2**: Literature values, adjust if data available
3. **alpha_k**: Fix to 0 (equilibrium) unless R < 10
4. **Kvol**: Literature values (compound-specific)

### 3. Design Implications

**Controllable through design**:
- Media selection → Kd (use GAC/biochar for higher Kd)
- Filter depth → residence time (deeper = more biodegradation)

**Not controllable**:
- Contaminant properties (site-specific)

---

## File Descriptions

### Input
- **[run_contaminant_sensitivity.py](run_contaminant_sensitivity.py)**: Main analysis script
- **[test_contaminant_sensitivity.py](test_contaminant_sensitivity.py)**: Quick validation test
- **[CONTAMINANT_SENSITIVITY_GUIDE.md](CONTAMINANT_SENSITIVITY_GUIDE.md)**: Complete documentation

### Output
- **contaminant_sensitivity_results.csv**: Full data table with all simulations
- **contaminant_mass_balance_tracking.csv**: Detailed mass accounting (input, pathways, error)
- **contaminant_sensitivity_summary.txt**: Human-readable report with rankings
- **contaminant_sensitivity_comprehensive.png**: 7-panel visualization

---

## Runtime Estimate

**Single simulation**: 5-7 minutes
- Hydraulics: 30-60 seconds
- Transport: 4-6 minutes

**Full analysis**: 2-3 hours
- 1 baseline + 26 parameter tests = 27 simulations
- 27 × 6 min = 162 min ≈ 2.7 hours

**To speed up**:
- Reduce test points (edit `CONTAMINANT_PARAMS` in script)
- Run on faster machine
- Close other applications

---

## Quick Reference: Parameter Meanings

### Kd (Partition Coefficient)
**Controls**: How strongly contaminant sorbs to media
- **Higher** → More removal, slower transport
- **Metals**: 20-2000 L/kg
- **Organics**: 1-5000 L/kg

### t_1/2 (Biodegradation Half-Life)
**Controls**: How fast microbes break down contaminant
- **Shorter** → More removal (if time available)
- **Metals**: ∞ (don't degrade)
- **Organics**: 1-365 days

### Kvol (Volatilization Rate)
**Controls**: How fast contaminant evaporates from pond
- **Higher** → More loss to atmosphere
- **Metals**: 0 (don't volatilize)
- **VOCs**: 0.01-1.0 day⁻¹

### alpha_k (Sorption Kinetics Rate)
**Controls**: How fast sorption reaches equilibrium
- **Higher** → Faster equilibration
- **0** → Instantaneous equilibrium (typical assumption)
- **Typical**: 0.0001-0.001 s⁻¹

---

## Example Workflow

```bash
# Step 1: Quick validation (~5 min)
python test_contaminant_sensitivity.py

# If test passes:
# Step 2: Full analysis (~2-3 hours)
python run_contaminant_sensitivity.py

# Step 3: Review results
cat outputs/contaminant_sensitivity_summary.txt

# Step 4: View plots
# Open outputs/plots/contaminant_sensitivity_comprehensive.png
```

---

## Notes

- Analysis automatically resets [contam.txt](data/inputs/contam.txt) to baseline after completion
- All parameters modified during analysis are restored
- Original files are never permanently changed
- Safe to interrupt (Ctrl+C) - baseline will be restored on next run

---

**Ready to start? Run the validation test first:**

```bash
python test_contaminant_sensitivity.py
```

**Questions?** See [CONTAMINANT_SENSITIVITY_GUIDE.md](CONTAMINANT_SENSITIVITY_GUIDE.md) for detailed documentation.
