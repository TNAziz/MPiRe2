# Guide: Setting Up 1-Year Simulation with 2018 Data

## Quick Start

### Step 1: Review the 2018 Data
Read `2018_DATA_REVIEW.md` for complete analysis of available data.

**Key Points**:
- Hydrograph data: 73 days at 20-second timesteps
- PET data: Full year (365 days) at daily resolution
- 22 different pollutants available
- ~260× longer than current short-duration simulation

---

### Step 2: List Available Pollutants

```bash
python prepare_1year_simulation.py --list
```

**Available pollutants**:
- Metals: Cadmium, Copper, Lead, Nickel, Zinc
- Pesticides: Atrazine, Bifenthrin, Carbendazim, Fipronil
- PAHs: Benzo[a]pyrene, Fluoranthene, Pyrene
- Industrial: DEHP, Pentachlorophenol, TCPP, Caffeine
- Nutrients: NH4 (ammonium), NO3 (nitrate), SRP (phosphorus)
- General: DOC (dissolved organic carbon), O2 (dissolved oxygen)

---

### Step 3: Prepare Input Files

**For Copper (recommended starting point)**:
```bash
python prepare_1year_simulation.py --pollutant Copper
```

**For other pollutants**:
```bash
python prepare_1year_simulation.py --pollutant Zinc
python prepare_1year_simulation.py --pollutant Lead
python prepare_1year_simulation.py --pollutant NH4
```

This creates:
- `data/inputs/hydrograph_resampled_2018.txt` (315,355 values)
- `data/inputs/Cin_2018.txt` (315,355 values)
- `data/inputs/PET_2018.txt` (315,355 values)
- Updates `geom.txt` with dt=20 seconds

---

### Step 4: Update Pollutant Properties

Edit `data/inputs/contam.txt` with appropriate parameters for your selected pollutant.

**Example Kd values** (partition coefficient, L/kg):

| Pollutant | Typical Kd | Retardation Factor (R)* | Notes |
|-----------|------------|-------------------------|-------|
| **Copper** | 50-500 | 50-500 | Moderate-high sorption |
| **Lead** | 500-2000 | 500-2000 | Very high sorption |
| **Zinc** | 10-100 | 10-100 | Moderate sorption |
| **Cadmium** | 20-200 | 20-200 | Moderate sorption |
| **Atrazine** | 1-5 | 1-5 | Low sorption (mobile) |
| **Pyrene** | 100-1000 | 100-1000 | High sorption (PAH) |
| **NH4** | 1-10 | 1-10 | Low, but transforms to NO3 |
| **NO3** | 0.1-1 | 0.1-1 | Very mobile, minimal sorption |
| **SRP** | 10-100 | 10-100 | Moderate, pH dependent |

*Approximate R assuming typical bioretention media properties (ρ=1.5 g/cm³, n=0.4, fe=0.9)

**Current contam.txt parameters**:
```
Line 1: HalfBio (days) - Biodegradation half-life
Line 2: Kd1 (L/kg) - Partition coefficient for upper filter
Line 3: alfak1 (1/s) - Sorption rate constant
Line 4: cBack (mg/L) - Background concentration
Line 5: skBack (mg/kg) - Background sorbed concentration
... (see contam.ReadMe.txt for complete list)
```

**Recommended starting values for Copper**:
```
0.0        # HalfBio (conservative, no biodegradation)
200.0      # Kd1 (moderate-high sorption)
0.001      # alfak1 (moderate kinetics)
0.0        # cBack (clean initial conditions)
0.0        # skBack (no initial sorption)
0.0        # Kd2 (or same as Kd1)
0.0        # alfak2 (or same as alfak1)
0.0        # Kvol (no volatilization for metals)
```

---

### Step 5: Modify Hydraulics Script

**Option A: Manually edit hydraulics.py**

Change line 35:
```python
# OLD:
with input_path('hydrograph_resampled.txt').open('r') as thefileR:

# NEW:
with input_path('hydrograph_resampled_2018.txt').open('r') as thefileR:
```

Change line 39:
```python
# OLD:
with input_path('PET.txt').open('r') as thefile3:

# NEW:
with input_path('PET_2018.txt').open('r') as thefile3:
```

**Option B: Create a symbolic link** (Linux/Mac):
```bash
cd data/inputs
ln -sf hydrograph_resampled_2018.txt hydrograph_resampled.txt
ln -sf PET_2018.txt PET.txt
```

**Option C: Copy files** (any platform):
```bash
# Backup originals first
cp data/inputs/hydrograph_resampled.txt data/inputs/hydrograph_resampled.backup
cp data/inputs/PET.txt data/inputs/PET.backup

# Use 2018 data
cp data/inputs/hydrograph_resampled_2018.txt data/inputs/hydrograph_resampled.txt
cp data/inputs/PET_2018.txt data/inputs/PET.txt
```

---

### Step 6: Modify Transport Script

**Option A: Manually edit transport.py**

Change line 86:
```python
# OLD:
with input_path('Cin.txt').open('r') as thefileCin:

# NEW:
with input_path('Cin_2018.txt').open('r') as thefileCin:
```

**Option B: Copy file**:
```bash
cp data/inputs/Cin.txt data/inputs/Cin.backup
cp data/inputs/Cin_2018.txt data/inputs/Cin.txt
```

---

### Step 7: Run the Simulation

```bash
# Run hydraulic model (may take a few minutes)
python hydraulics.py

# Run transport model (may take longer)
python transport.py
```

**Expected runtime**:
- Hydraulics: 2-10 minutes (depends on hardware)
- Transport: 5-30 minutes (depends on Kd and hardware)

**Output files** (in `outputs/`):
- `OUTPUTC2.txt` - Complete hydraulic results (315,355 rows)
- `outC.txt` - Submerged zone concentration time series
- `outM.txt` - Mass flux time series
- `outCpond.txt` - Pond concentration time series

**File sizes**: Proportionally larger (~260× larger than current outputs)

---

### Step 8: Analyze Results

**Check mass balance**:
The transport model prints comprehensive mass balance at the end:
```
--- Comprehensive Mass Balance Check ---
Initial Mass: XXX mg
Total Mass In: XXX mg
Total Mass Out: XXX mg
Mass Removal (Total): XXX mg
  - Biodegraded: XXX mg
  - Volatilized: XXX mg
FINAL MASS STORED: XXX mg
Mass Balance Error: XXX mg (X.XX %)
```

**Target**: Error should be < 2% for stable simulation

**Visualize results** (create simple plotting script):
```python
import matplotlib.pyplot as plt
import numpy as np

# Load results
conc = np.loadtxt('outputs/outC.txt')
times = np.arange(len(conc)) * 20 / 3600 / 24  # Convert to days

# Plot concentration over time
plt.figure(figsize=(12, 4))
plt.plot(times, conc)
plt.xlabel('Time (days)')
plt.ylabel('Concentration (mg/L)')
plt.title('Submerged Zone Concentration - 73 Day Simulation')
plt.grid(True, alpha=0.3)
plt.savefig('outputs/concentration_timeseries.png', dpi=150)
plt.show()
```

---

## Advanced Options

### Simulate Different Pollutants

Run the preparation script multiple times with different pollutants:

```bash
# Create separate input sets
python prepare_1year_simulation.py --pollutant Copper --output-suffix _copper
python prepare_1year_simulation.py --pollutant Zinc --output-suffix _zinc
python prepare_1year_simulation.py --pollutant Lead --output-suffix _lead
```

Then manually select which to use for each simulation run.

### Extract Subset of Time Period

To simulate only part of the 73-day period (e.g., first 30 days):

```python
# Create custom extraction script
import csv

days_to_extract = 30
timesteps_per_day = 4320  # At 20-second intervals
total_timesteps = days_to_extract * timesteps_per_day

with open('2018 Hydro and Pollutographs Smoothed_updated t100.csv', 'r') as f:
    reader = csv.DictReader(f)

    with open('data/inputs/hydrograph_resampled_30day.txt', 'w') as fq, \
         open('data/inputs/Cin_30day.txt', 'w') as fc:

        for i, row in enumerate(reader):
            if i >= total_timesteps:
                break
            fq.write(f"{row['Runoff']}\n")
            fc.write(f"{row['Copper']}\n")  # Or your chosen pollutant
```

---

## Troubleshooting

### Issue: "Memory Error" or Very Slow Performance

**Solutions**:
1. **Reduce spatial resolution**: Decrease `n` in geom.txt (line 3) from 10 to 5
2. **Increase timestep**: Resample data to 30 or 60-second intervals
3. **Run shorter period**: Extract first 30 days instead of full 73 days

### Issue: Mass Balance Error > 5%

**Check**:
1. Did you update `dt` in geom.txt to 20 seconds?
2. Is Kd value reasonable for your pollutant?
3. For very high Kd (>1000), model uses equilibrium sorption automatically

### Issue: "File Not Found" Errors

**Solutions**:
1. Verify you ran `prepare_1year_simulation.py` successfully
2. Check files exist in `data/inputs/` directory
3. Verify file names match in hydraulics.py and transport.py

### Issue: Model Takes Too Long

**Expected runtimes** (approximate, on modern laptop):
- 10-hour simulation: < 1 minute
- 73-day simulation: 5-20 minutes
- If much slower: Check if writing to slow drive, or reduce temporal/spatial resolution

---

## Performance Expectations

### Hydraulic Performance (73-day simulation)
- **Infiltration efficiency**: Depends on storm intensity and inter-event period
- **Overflow frequency**: Expect some overflow during larger storms
- **Filter saturation**: May reach saturation during consecutive storms

### Pollutant Removal (73-day simulation)
- **Initial removal**: Typically high (>80% for moderate-high Kd)
- **Degradation over time**: Sorption sites may saturate
- **Recovery during dry periods**: Minimal mass removal, but system drains

### Sorption Capacity Concerns
For high-Kd pollutants (Kd > 200) over 73 days:
- Monitor sorbed mass accumulation
- See `SORPTION_CAPACITY_LIMITATIONS.md` for detailed analysis
- Consider if media capacity is exceeded (see estimate_20year_capacity.py)

---

## Comparison with Short-Duration Simulation

| Metric | Short (10 hr) | Long (73 days) |
|--------|---------------|----------------|
| Timesteps | 1,203 | 315,355 |
| Number of storms | 1 | Multiple (~20-40) |
| Inter-event dynamics | No | Yes |
| Sorption saturation | No | Possible |
| Seasonal variation | No | Limited |
| Model validation | Limited | Robust |

**Long-duration advantages**:
- Tests model stability over extended periods
- Captures sorption capacity effects
- Multiple storm events for statistical analysis
- More realistic performance assessment

---

## References

- See `2018_DATA_REVIEW.md` for complete data analysis
- See `CODE_ARCHITECTURE_REVIEW.md` for model documentation
- See `SORPTION_CAPACITY_LIMITATIONS.md` for long-term capacity concerns
- See `STABILITY_FIX_USER_GUIDE.md` for numerical stability information
