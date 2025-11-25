# Comparison Tools

Tools for comparing baseline model (13 m² cell) vs. current model (280 m² cell) performance.

## Purpose

Quantitatively demonstrate model improvements:
- Cell sizing correction (13 m² → 280 m²)
- Mass balance improvements (variable errors → <0.01%)
- Removal efficiency gains (20% → 97-98% for metals)
- Output quality improvements (5 → 40+ metrics)

## Tools

### `run_comparative_analysis.py`

Run both baseline and current models on the same test case and compare results.

**Status**: Planned (not yet implemented)

**Planned usage**:
```bash
python3 tools/comparison/run_comparative_analysis.py \
  --pollutant=Copper \
  --output=comparison_report.pdf
```

This will:
1. Run baseline model (baseline_original/core/)
2. Run current model (core/)
3. Compare all metrics
4. Generate report with:
   - Side-by-side tables
   - Performance comparison charts
   - Mass balance analysis
   - Key improvements highlighted

### `generate_improvement_report.py`

Generate publication-quality report documenting model improvements.

**Status**: Planned (not yet implemented)

**Planned usage**:
```bash
python3 tools/comparison/generate_improvement_report.py \
  --output=improvement_report.pdf
```

This will generate a comprehensive report including:
- Executive summary of improvements
- Before/after comparison tables
- Visualizations (hydrographs, mass balance, removal efficiency)
- Statistical analysis
- Conclusions and recommendations

## Implementation Notes

**Key challenges**:
1. Baseline code expects different file structure (pre-reorganization)
2. Need to handle different input file formats (13 m² vs 280 m²)
3. Need to parse both old and new output formats
4. Should run in isolated environments to avoid conflicts

**Suggested approach**:
1. Copy baseline input files to temporary directory
2. Run baseline models with sys.path adjusted
3. Run current models with current inputs
4. Parse both output formats
5. Generate comparison metrics
6. Create visualizations
7. Generate PDF report

## Manual Comparison

For now, to compare baseline vs. current:

1. **Review baseline documentation**:
   ```bash
   cat baseline_original/README.md
   cat baseline_original/CHANGES_FROM_BASELINE.md
   ```

2. **Check baseline parameters**:
   ```bash
   cat baseline_original/inputs_original/design.txt
   cat baseline_original/inputs_original/geom.txt
   ```

3. **Check current parameters**:
   ```bash
   cat data/inputs/design.txt
   cat data/inputs/geom.txt
   ```

4. **Run current model**:
   ```bash
   python3 core/hydraulics.py
   python3 core/transport.py
   ```

5. **Review outputs**:
   ```bash
   cat outputs/mass_balance_summary.csv
   cat outputs/mass_balance_detailed.txt
   ```

## Known Baseline Results (13 m² cell)

| Pollutant | Kd (L/kg) | Removal | Overflow | Storage | Mass Balance Error |
|-----------|-----------|---------|----------|---------|-------------------|
| Nitrate   | 0.5       | 3.8%    | 79.6%    | 0.02%   | ~0%              |
| Copper    | 200       | 19.8%   | 79.6%    | 19.8%   | ~0%              |
| Lead      | 800       | 20.3%   | 79.6%    | 20.3%   | ~0%              |

## Current Results (280 m² cell)

| Pollutant | Kd (L/kg) | Removal | Overflow | Storage | Mass Balance Error |
|-----------|-----------|---------|----------|---------|-------------------|
| Nitrate   | 0.5       | 3.8%    | 2.0%     | 0.02%   | 0.0033%          |
| Copper    | 200       | 97.5%   | 1.9%     | 97.5%   | 0.0000%          |
| Lead      | 800       | 98.1%   | 1.9%     | 98.1%   | 0.0000%          |

## Key Improvements

✅ **Overflow reduced**: 79.6% → 2% (97% reduction)
✅ **Metal removal increased**: 20% → 97-98% (390% increase)
✅ **Mass balance maintained**: <0.01% error
✅ **Proper cell sizing**: 13 m² → 280 m² (21× increase)

---

**Directory**: tools/comparison/
**Status**: Documentation complete, tools to be implemented
**Last Updated**: 2025-11-21
