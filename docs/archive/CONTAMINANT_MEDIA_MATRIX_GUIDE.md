# Contaminant-Media Test Matrix Guide

**Purpose**: Systematically test all combinations of contaminants and media types using 1-year field data

**Test Matrix**: 17 contaminants × 6 media types = **102 simulations**

---

## Overview

This test matrix evaluates bioretention performance across the full range of:
- **Contaminants**: 17 pollutants (metals, pesticides, organics, nutrients)
- **Media types**: 6 filter media formulations (Base, Biochar, GAC, Iron Filings, Wood Chip, Zeolite)
- **Hydraulic conditions**: 2018 field data (365 days, 14,307 m³ total inflow)

Each simulation uses **average parameter values** from the MPiRe parameter database.

---

## Contaminants Tested (17)

### Metals (5)
1. **Cadmium** - Toxic heavy metal
2. **Copper** - Common urban stormwater pollutant
3. **Lead** - Legacy pollutant from paint, gasoline
4. **Nickel** - Industrial pollutant
5. **Zinc** - Galvanized surfaces, tire wear

### Pesticides & Herbicides (5)
6. **Atrazine** - Widely used herbicide
7. **Bifenthrin** - Pyrethroid insecticide
8. **Carbendazim** - Fungicide
9. **Fipronil** - Insecticide
10. **Pentachlorophenol** - Wood preservative

### PAHs (Polycyclic Aromatic Hydrocarbons) (3)
11. **Benzo[a]pyrene** - Carcinogenic PAH
12. **Fluoranthene** - 4-ring PAH
13. **Pyrene** - 4-ring PAH

### Organic Contaminants (3)
14. **Caffeine** - Indicator of wastewater contamination
15. **DEHP** - Plasticizer (phthalate)
16. **TCPP** - Flame retardant

### Nutrients (1)
17. **SRP** - Soluble reactive phosphorus

---

## Media Types Tested (6)

### 1. **Base Media**
- Standard bioretention mix
- Sandy loam texture
- Baseline performance

### 2. **Biochar**
- Pyrolyzed organic matter
- High surface area
- Enhanced sorption for organics

### 3. **GAC (Granular Activated Carbon)**
- Activated carbon amendment
- Very high surface area
- Excellent organic removal

### 4. **Iron Filings**
- Zero-valent iron
- Enhanced metal removal
- Phosphorus precipitation

### 5. **Wood Chip**
- Organic carbon source
- Enhanced denitrification
- Organic sorption

### 6. **Zeolite**
- Aluminosilicate mineral
- Ion exchange capacity
- Metal and ammonium removal

---

## Running the Test Matrix

### Quick Test (3 cases, ~15 minutes)

```bash
# Test 3 representative cases to verify setup
# IMPORTANT: Run from project root directory
python analysis/test_contaminant_media_matrix.py
```

This tests:
- Copper + Base (high Kd metal)
- Atrazine + GAC (pesticide with enhanced removal)
- Caffeine + Base (mobile organic)

### Full Test Matrix (102 cases, ~2-4 hours)

```bash
# Run all 102 contaminant-media combinations
# IMPORTANT: Run from project root directory
python analysis/run_contaminant_media_matrix.py

# Or skip confirmation prompt
python analysis/run_contaminant_media_matrix.py --yes
```

---

## What the Script Does

### For Each Contaminant-Media Pair:

1. **Load parameters from database**
   - Kd (partition coefficient)
   - t_1/2 (biodegradation half-life)
   - Kvol (volatilization rate)
   - alpha_k (sorption kinetics)
   - Average influent concentration

2. **Configure model**
   - Write parameters to `data/inputs/contam.txt`
   - Update influent concentration in `Cin.txt`

3. **Run simulation**
   - Execute hydraulics model (`core/hydraulics.py`)
   - Execute transport model (`core/transport.py`)
   - ~1-3 minutes per case

4. **Extract results**
   - Removal efficiency (%)
   - Mass fate breakdown (stored, biodegraded, volatilized, effluent, overflow)
   - Mass balance error

5. **Save results**
   - Continuous CSV output (survives crashes)
   - Progress tracking in console

---

## Output Files

### `outputs/contaminant_media_matrix_results.csv`

Full results table with columns:
```
case_number, contaminant, media, avg_concentration_mg_L,
Kd_L_kg, t_half_days, Kvol_per_day, alpha_k_per_s,
removal_efficiency_percent, stored_percent, biodegraded_percent,
volatilized_percent, effluent_percent, overflow_percent,
mass_balance_error_percent, runtime_seconds
```

**102 rows** (one per contaminant-media pair)

### `outputs/contaminant_media_matrix_summary.txt`

Summary report including:
- Overall statistics (mean, median, min, max removal)
- Top 10 best performing combinations
- Top 10 worst performing combinations
- Removal efficiency by media type
- Removal efficiency by contaminant

---

## Expected Results

### High Removal Efficiency (>90%)
- **Metals + any media** (high Kd → strong sorption)
- **PAHs + Biochar/GAC** (hydrophobic organics)
- **Pesticides + GAC** (activated carbon)

### Medium Removal Efficiency (30-90%)
- **Organics + Base** (moderate sorption/biodegradation)
- **Pesticides + Base** (depends on Kd)

### Low Removal Efficiency (<30%)
- **Caffeine + Base** (mobile, low Kd)
- **SRP + Base** (low sorption capacity)
- **Nutrients without amendments**

### Enhanced Performance by Media
- **GAC**: Best for organics (pesticides, PAHs)
- **Biochar**: Good for organics, moderate for metals
- **Iron Filings**: Excellent for metals, good for phosphorus
- **Zeolite**: Good for cationic metals (Cu, Zn, Ni)
- **Wood Chip**: Moderate for organics, provides carbon for biodegradation

---

## Analysis Questions

The test matrix can answer:

1. **Which contaminants are best removed?**
   - Ranking by average removal across all media

2. **Which media type is most versatile?**
   - Average removal across all contaminants

3. **Which media-contaminant pairs are optimal?**
   - Identify best matches (e.g., GAC for pesticides)

4. **How much does media amendment improve removal?**
   - Compare each media to Base

5. **Which contaminants require media amendments?**
   - Cases where Base performs poorly

6. **What are the dominant removal mechanisms?**
   - Sorption vs. biodegradation vs. volatilization

---

## Post-Processing

### Example: Compare Media Types for Copper

```python
import pandas as pd

df = pd.read_csv('outputs/contaminant_media_matrix_results.csv')

# Filter for Copper
copper_data = df[df['contaminant'] == 'Copper']

# Sort by removal efficiency
copper_sorted = copper_data.sort_values('removal_efficiency_percent', ascending=False)

print(copper_sorted[['media', 'Kd_L_kg', 'removal_efficiency_percent']])
```

### Example: Find Best Media for Each Contaminant

```python
import pandas as pd

df = pd.read_csv('outputs/contaminant_media_matrix_results.csv')

# Find media with max removal for each contaminant
best_media = df.loc[df.groupby('contaminant')['removal_efficiency_percent'].idxmax()]

print(best_media[['contaminant', 'media', 'removal_efficiency_percent']])
```

### Example: Media Performance Heatmap

```python
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

df = pd.read_csv('outputs/contaminant_media_matrix_results.csv')

# Pivot to create matrix
pivot = df.pivot(index='contaminant', columns='media', values='removal_efficiency_percent')

# Plot heatmap
plt.figure(figsize=(10, 8))
sns.heatmap(pivot, annot=True, fmt='.1f', cmap='RdYlGn', vmin=0, vmax=100)
plt.title('Removal Efficiency (%) by Contaminant and Media')
plt.xlabel('Media Type')
plt.ylabel('Contaminant')
plt.tight_layout()
plt.savefig('outputs/plots/contaminant_media_heatmap.png', dpi=300)
```

---

## Troubleshooting

### Issue: Simulation fails for specific case

**Cause**: Extreme parameter values or missing data

**Solution**:
- Check `outputs/contaminant_media_matrix_results.csv` for error messages
- Verify parameter database has data for that contaminant-media pair
- Script continues with next case (failures are logged)

### Issue: Very long runtime (>4 hours)

**Cause**: High Kd cases take longer (more iterations for equilibrium)

**Solution**: This is normal for metals with Kd > 1000 L/kg

### Issue: Different results than sensitivity analysis

**Cause**: Matrix uses **average** parameters, sensitivity varies parameters

**Difference**:
- Sensitivity analysis: Explores range of single parameter
- Test matrix: Uses average of all parameters

---

## Parameter Sources

All parameter values come from:
- **File**: `data/parameters/MPiRe contam summary v050825.xlsx`
- **Sheet**: "Parameter Summary"
- **Column**: "Avg" (average value)

### Parameters Extracted:
1. **CPUmin** - Average concentration (μg/L or mg/L)
2. **Kd** - Partition coefficient (L/kg)
3. **halfbio** - Biodegradation half-life (days)
4. **alfak** - Sorption kinetics rate (1/s)
5. **Kvol** - Volatilization rate (1/day)
6. **cBack** - Background concentration in media
7. **skBack** - Background sorbed concentration

---

## Integration with Other Analyses

### Sensitivity Analysis
- Test matrix: Uses average parameters
- Sensitivity: Explores parameter ranges
- **Workflow**: Run matrix first to identify interesting cases, then run sensitivity on those

### Monte Carlo
- Test matrix: Deterministic (one value per parameter)
- Monte Carlo: Probabilistic (sampling distributions)
- **Workflow**: Use matrix to validate Monte Carlo mean predictions

### Long-term Capacity
- Test matrix: 1-year simulation
- Capacity analysis: Multi-decade with capacity tracking
- **Workflow**: Matrix identifies high-removal cases, capacity predicts breakthrough

---

## Citation

If using this test matrix in publications:

> Aziz, T. & Weaver, L. (2025). MPiRe2 Contaminant-Media Test Matrix:
> Systematic evaluation of bioretention performance across 17 contaminants
> and 6 media types. *GitHub Repository*.

---

## See Also

- [Sensitivity Analysis Guide](CONTAMINANT_SENSITIVITY_GUIDE.md) - Parameter exploration
- [Parameter Database](../../data/parameters/MPiRe contam summary v050825.xlsx) - Source data
- [Simulation Outputs Guide](SIMULATION_OUTPUTS_GUIDE.md) - Understanding results
- [Mass Balance Review](MASS_BALANCE_REVIEW.md) - Mass tracking framework

---

**Last Updated**: 2025-11-25
