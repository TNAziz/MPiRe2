# Original Baseline Model (Pre-Improvements)

## Version Information

- **Date**: Pre-November 2025 (commit 29372aa)
- **Commit**: `29372aa` - "Add comprehensive pollutant test matrix framework"
- **Authors**: Anja Randelovic, Leah Weaver
- **Status**: Reference baseline for comparison (DO NOT USE FOR PRODUCTION)

## Purpose

This folder preserves the original model code **before** recent improvements to enable:
- Before/after comparisons
- Documentation of model evolution
- Validation of improvements
- Publication support showing quantitative gains

## Key Characteristics of Original Baseline

### Configuration
- **Cell size**: 13.0275 m² (undersized - field cell is 280-861 m²)
- **Filter depth**: 0.50 m
- **Time step**: dt = 30 seconds
- **Weir coefficient**: 0.384
- **Simulation**: 73-day period (2018 storm data)

### Known Issues (Fixed in Current Version)

❌ **Cell sizing error** - 13 m² cell undersized by 21× (should be 280 m²)
❌ **Mass balance errors** - Some cases showed errors up to 55%
❌ **Limited mass balance output** - Basic console output only
❌ **Concentration-based storage** - Numerical underflow for high Kd
❌ **No comprehensive testing framework**
❌ **Disorganized repository** - 40+ files in root directory

### What It Did Well

✅ **Crank-Nicolson transport solver** - Second-order accurate implicit method
✅ **Adaptive sorption** - Switches between kinetic (R ≤ 10) and equilibrium (R > 10)
✅ **Three-zone hydraulics** - Pond, filter, submerged zone
✅ **Multiple fate processes** - Sorption, biodegradation, volatilization
✅ **Sound physical basis** - Well-documented equations from literature

## Performance with Original Configuration

### Test Results (13 m² cell)

| Pollutant | Kd (L/kg) | Removal | Overflow | Pipe | Storage | Issue |
|-----------|-----------|---------|----------|------|---------|-------|
| Nitrate   | 0.5       | 3.8%    | 79.6%    | 16.6% | 0.02%  | Cell too small |
| Copper    | 200       | 19.8%   | 79.6%    | 0.6% | 19.8%  | Cell too small |
| Lead      | 800       | 20.3%   | 79.6%    | 0.0% | 20.3%  | Cell too small |

**Key problem**: 79.6% overflow means cell is severely undersized → low retention time → poor removal

## Running Original Code

⚠️ **DO NOT RUN DIRECTLY** - This code has known issues and incorrect sizing.

To compare baseline vs. current:

```bash
# Use comparison tools (to be implemented)
python3 tools/comparison/run_comparative_analysis.py \
  --baseline=baseline_original \
  --current=core \
  --output=comparison_report.pdf
```

## File Contents

```
baseline_original/
├── README.md                          # This file
├── core/
│   ├── hydraulics_original.py         # Original hydraulic model
│   └── transport_original.py          # Original transport model
├── inputs_original/
│   ├── design.txt                     # 13 m² cell parameters
│   ├── geom.txt                       # 30s timestep
│   └── contam.txt                     # Contaminant parameters
└── CHANGES_FROM_BASELINE.md           # Detailed list of improvements
```

## Differences from Current Model

See: [`CHANGES_FROM_BASELINE.md`](CHANGES_FROM_BASELINE.md) for comprehensive list.

**Summary of major improvements**:
1. **Cell sizing**: 13 m² → 280 m² (21× larger)
2. **Mass balance framework**: Added closure-based tracking (<0.01% error)
3. **Comprehensive output**: 40+ metrics in CSV + detailed text reports
4. **Repository organization**: Logical folder structure (core/, tools/, docs/, data/)
5. **Parameter sampling**: Monte Carlo framework for 17 contaminants × 6 media
6. **Testing suite**: 10-test comprehensive quality assurance framework
7. **Development protocol**: Git workflow with regression protection

## Performance Comparison: Baseline vs. Current

### Copper (Kd=200 L/kg) - Representative Metal

| Metric | Baseline (13 m²) | Current (280 m²) | Change |
|--------|------------------|------------------|--------|
| **Removal Efficiency** | 19.76% | 97.54% | **+393%** |
| **Overflow** | 79.6% | 2.0% | **-97%** |
| **Effluent Mass** | 9,174 mg | 281 mg | **-97%** |
| **Filter Storage** | 2,336 mg | 11,152 mg | **+377%** |
| **Mass Balance Error** | ~0% | <0.01% | Maintained |

### Lead (Kd=800 L/kg) - Highly Sorptive Metal

| Metric | Baseline (13 m²) | Current (280 m²) | Change |
|--------|------------------|------------------|--------|
| **Removal Efficiency** | 20.31% | 98.06% | **+383%** |
| **Overflow** | 79.6% | 1.9% | **-98%** |

## Git History

To see exactly what changed:

```bash
# Compare baseline to current
git diff 29372aa..HEAD core/transport.py

# View baseline code
git show 29372aa:transport.py

# View baseline inputs
git show 29372aa:data/inputs/design.txt
```

## Citations

If publishing improvements, cite:

**Original model**:
- Randelovic, A., et al. (bioretention modeling)
- Weaver, L., et al. (model modifications)

**Improvements** (this work):
- Mass balance closure method
- Cell sizing correction
- Comprehensive testing framework

Show quantitatively:
- Mass balance improvement (potential 55% errors → <0.01%)
- Removal efficiency gains (20% → 97.5%)
- Proper cell sizing correction (13 m² → 280 m²)

---

**Last Updated**: 2025-11-21
**Baseline Commit**: 29372aa
**Current Version**: See main branch
