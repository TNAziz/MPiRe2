# Hydraulic Variations Testing Suite

This directory contains tools for testing the bioretention model under different hydraulic conditions (wet, dry, intermediate, and extreme variable flows).

## Purpose

Understand how different flow regimes affect:
- Numerical accuracy and mass balance errors
- Stability fix trigger frequency
- Computational performance
- Error attribution (passthrough vs mixing regimes)

## Synthetic Hydrographs

Generated hydrographs represent four distinct scenarios:

### 1. Wet Conditions (`wet_high_flow.txt`)
- **Peak flow**: 0.0166 m³/s (high)
- **Total volume**: 371 m³
- **Characteristics**: Large storm, sustained ponding, slow recession
- **Expected behavior**: Stability fix rarely triggered, low relative error

### 2. Dry Conditions (`dry_low_flow.txt`)
- **Peak flow**: 0.0040 m³/s (low)
- **Total volume**: 18 m³
- **Characteristics**: Small storm, minimal ponding, frequent hp→0
- **Expected behavior**: Stability fix frequently triggered, higher error

### 3. Intermediate Conditions (`intermediate.txt`)
- **Peak flow**: 0.0081 m³/s (moderate)
- **Total volume**: 60 m³
- **Characteristics**: Multiple pulses, cycling ponding
- **Expected behavior**: Mixed regimes, regime transition errors

### 4. Extreme Variability (`extreme_variable.txt`)
- **Peak flow**: 0.0156 m³/s (variable)
- **Total volume**: 199 m³
- **Characteristics**: Rapid fluctuations, stress-test transitions
- **Expected behavior**: Maximum challenge to numerical scheme

## Usage

### Generate Hydrographs
```bash
python testing/hydraulic_variations/generate_test_hydrographs.py
```

### Run Test for Specific Scenario
```bash
# 1. Copy test hydrograph to input location
cp testing/hydraulic_variations/hydrographs/wet_high_flow.txt data/inputs/hydrograph_resampled.txt

# 2. Run hydraulic model
python hydraulics.py

# 3. Run transport model (or tracer test)
python transport.py

# 4. Analyze results
# (analysis tools coming soon)
```

### Run Complete Suite
```bash
# (automated runner coming soon)
python testing/hydraulic_variations/run_hydraulic_variation_suite.py
```

## Metrics Tracked

For each scenario:
- Mass balance error (absolute and relative)
- Peak concentration accuracy
- Frequency of stability fix trigger (passthrough %)
- Error by regime (passthrough vs mixing contribution)
- Worst time steps
- Ponding statistics

## Directory Structure

```
hydraulic_variations/
├── hydrographs/          # Synthetic test hydrographs
│   ├── wet_high_flow.txt
│   ├── dry_low_flow.txt
│   ├── intermediate.txt
│   └── extreme_variable.txt
├── results/              # Test results organized by scenario
│   ├── wet_conditions/
│   ├── dry_conditions/
│   ├── intermediate_conditions/
│   └── extreme_conditions/
├── generate_test_hydrographs.py    # Create synthetic hydrographs
├── run_hydraulic_variation_suite.py # Automated test runner (TODO)
├── analyze_hydraulic_impact.py      # Analysis and plotting (TODO)
└── README.md             # This file
```

## Next Steps

1. ✅ Generate synthetic hydrographs
2. ⏳ Create automated test runner
3. ⏳ Develop analysis framework
4. ⏳ Run tests across all scenarios
5. ⏳ Generate comparative plots
6. ⏳ Write summary report

## Related Testing

This suite provides the foundation for:
- **Focused tracer study**: Conservative tracer tests across hydraulic scenarios
- **Time-step analysis**: Stability testing under different flow conditions
- **Parameter sweep**: Contaminant behavior under varying hydraulics
