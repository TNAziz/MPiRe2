# Model Comparison Framework

## Overview

This framework enables side-by-side comparison of:
- **Original Model** (Leah's Excel-based implementation)
- **Updated Model** (Modular text-based implementation)

## Key Configuration Differences Identified

### Cell Sizing
| Parameter | Original | Updated | Difference |
|-----------|----------|---------|------------|
| Pond Area (Ap) | 861.1 m² | 280 m² | **3.1× larger** |
| Filter Area (Af) | 861.1 m² | 280 m² | **3.1× larger** |
| Surface Area (As) | 971.8 m² | 315.8 m² | **3.1× larger** |

### Other Parameters (Matching ✓)
- Filter depth (Df): 0.4572 m
- Submerged zone depth (Dsz): 0.3048 m
- Pipe height (hPipe): 0.3048 m
- Timestep (dt): 100 seconds
- Number of nodes (n): 10
- Weir coefficients: Match

## Comparison Scenarios

### Scenario 1: Original Configuration (861 m² cell)
**Purpose**: Validate that updated model produces same results as original when using original sizing

**Setup**:
```bash
# Use original Excel parameters for both models
python3 tools/comparison/run_comparison.py --scenario original --cell-size 861
```

**Expected Outcome**: Both models should produce similar:
- Removal efficiencies
- Mass balances
- Flow distributions

### Scenario 2: Updated Configuration (280 m² cell)
**Purpose**: Compare model performance with optimized cell sizing

**Setup**:
```bash
# Use updated text parameters for both models
python3 tools/comparison/run_comparison.py --scenario updated --cell-size 280
```

### Scenario 3: Parameter Sweep
**Purpose**: Test both models across range of contaminant properties

**Setup**:
```bash
# Test across Kd range: 0.5 to 20,000 L/kg
python3 tools/comparison/run_parameter_sweep.py \
    --parameter Kd \
    --range 0.5 20000 \
    --n-points 20 \
    --log-scale
```

**Contaminants to Test**:
1. **Mobile** (low Kd): Nitrate, Atrazine
2. **Moderate** (medium Kd): Copper, Nickel, Zinc
3. **Immobile** (high Kd): Lead, PAHs (Pyrene, Benzo[a]pyrene)

## Running Comparisons

### Quick Test (Single Contaminant)
```bash
# Compare models for Copper removal
python3 tools/comparison/compare_original_vs_updated.py \
    --media Base \
    --contaminant Copper \
    --duration 73 \
    --cell-size 861  # Use original sizing for fair comparison
```

### Full Comparison (Multiple Contaminants)
```bash
# Test matrix: 3 contaminants × 2 cell sizes
python3 tools/comparison/run_full_comparison.py
```

## Output Files

Comparison results are saved to `outputs/comparison/`:
- `config_comparison.csv` - Parameter differences
- `results_comparison.csv` - Performance metrics
- `plots/` - Visual comparisons
- `report.md` - Detailed comparison report

## Metrics Compared

### Hydraulic Performance
- Overflow percentage
- Infiltration percentage
- Pipe discharge percentage
- Evapotranspiration
- Water balance closure

### Contaminant Fate
- Removal efficiency (%)
- Mass balance error (%)
- Sorption (mg)
- Biodegradation (mg)
- Volatilization (mg)

### Computational Performance
- Runtime (seconds)
- Memory usage (MB)
- Numerical stability

## Fair Comparison Requirements

✅ **MUST** use identical:
1. Cell geometry (Ap, Af, Df, Dsz)
2. Contaminant properties (Kd, t½, Kvol, αk)
3. Media properties (porosity, permeability, organic carbon)
4. Influent time series (hydrograph, pollutograph)
5. Timestep (dt)

## Recommendations

### For Fair Comparison
1. **Use Original Cell Size (861 m²)** as baseline
   - Both models should start with Leah's original configuration
   - This validates that updated model didn't break anything

2. **Then Test Updated Size (280 m²)**
   - Shows impact of cell sizing optimization
   - Demonstrates sensitivity to design parameters

3. **Finally Run Parameter Sweep**
   - Tests robustness across contaminant range
   - Identifies any systematic biases

### What to Expect

**Original Model Strengths**:
- Comprehensive 20-year lifetime simulations
- Media/contaminant matrix approach
- Nutrient cycling module

**Updated Model Strengths**:
- Improved mass balance (<0.01% error)
- Closure-based tracking (handles high Kd)
- Modular architecture
- Comprehensive testing suite

## Next Steps

1. ✅ Install dependencies (numpy, pandas, tqdm) - DONE
2. ✅ Create input adapter - DONE
3. ⏳ Configure both models with identical 861 m² cell
4. ⏳ Run side-by-side for Copper (Kd=200 L/kg)
5. ⏳ Compare outputs and generate report
6. ⏳ Expand to full contaminant range

## Files

```
tools/comparison/
├── README_COMPARISON.md           # This file
├── compare_original_vs_updated.py # Main comparison script
├── model_input_adapter.py         # Format converter
├── run_parameter_sweep.py         # (To be created)
└── run_full_comparison.py         # (To be created)
```

## Notes

- Original model requires Excel input files (MPiRe Parameters Input.xlsx)
- Original model references missing Nutrient_v012525.py (found NutrientHPC_v012525.py in /hpc)
- Original model has hardcoded Windows paths that need adaptation
- Both models use same 2018 storm data (73 days)
