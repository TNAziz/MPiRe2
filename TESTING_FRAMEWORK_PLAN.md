# Comprehensive Testing Framework Plan

This document outlines the long-term testing strategy for the bioretention cell model to systematically evaluate model performance, accuracy, and computational efficiency.

## Overview

Four major testing areas:
1. **Hydraulic Variations** - Impact of different flow conditions on numerical error
2. **Focused Tracer Study** - Mass balance validation across hydraulic scenarios
3. **Contaminant Parameter Sweep** - Sensitivity to chemical properties
4. **Time-Step Stability & Runtime** - Performance optimization analysis

---

## 1. Hydraulic Variations Testing

### Objective
Understand how different hydraulic conditions affect numerical accuracy and mass balance errors.

### Test Scenarios

#### 1.1 Wet Conditions (High Flow)
- **Description**: Large storm events with sustained ponding
- **Characteristics**:
  - High inflow rates (> 90th percentile)
  - Deep ponding (hp > 0.1 m for extended periods)
  - Overflow events
  - High Courant numbers in filter
- **Expected behavior**:
  - Stability fix less frequently triggered
  - Mixing equation dominates
  - Lower relative error due to large volumes

#### 1.2 Dry Conditions (Low Flow)
- **Description**: Small storm events, intermittent flow
- **Characteristics**:
  - Low inflow rates (< 50th percentile)
  - Minimal or no ponding
  - Frequent hp → 0 transitions
  - Passthrough condition frequently triggered
- **Expected behavior**:
  - Stability fix frequently triggered
  - Higher relative error
  - Boundary condition transitions dominate error

#### 1.3 Intermediate Conditions
- **Description**: Moderate storms, cycling ponding
- **Characteristics**:
  - Variable inflow (50-90th percentile)
  - Cycling between ponding and no-ponding
  - Mixed regime (passthrough + mixing)
- **Expected behavior**:
  - Regime transitions create error
  - Balance between stability fix and mixing equation

#### 1.4 Extreme Variability
- **Description**: Rapid flow fluctuations
- **Characteristics**:
  - High-frequency inflow changes
  - Rapid ponding/draining cycles
  - Stress-test regime transitions
- **Expected behavior**:
  - Maximum challenge to numerical scheme
  - Highest potential for error accumulation

### Metrics to Track

For each scenario:
- **Mass balance error** (absolute and relative)
- **Peak concentration accuracy** (should not exceed input)
- **Frequency of stability fix trigger** (passthrough vs mixing %)
- **Error by regime** (passthrough vs mixing contribution)
- **Worst time steps** (identify problematic periods)
- **Ponding statistics** (duration, depth distribution)

### Implementation Approach

1. **Create synthetic hydrographs** representing each scenario
2. **Generate hydraulic solutions** for each hydrograph
3. **Run conservative tracer tests** (baseline for mass balance)
4. **Run reactive transport** (with standard contaminant)
5. **Compare errors** across scenarios
6. **Generate diagnostic plots**:
   - Error vs flow characteristics
   - Error vs ponding regime
   - Time series of error accumulation
   - Regime frequency histograms

### Output Files

```
testing/hydraulic_variations/
├── hydrographs/
│   ├── wet_high_flow.txt
│   ├── dry_low_flow.txt
│   ├── intermediate.txt
│   └── extreme_variable.txt
├── run_hydraulic_variation_suite.py
├── analyze_hydraulic_impact.py
├── results/
│   ├── wet_conditions/
│   ├── dry_conditions/
│   ├── intermediate_conditions/
│   └── extreme_conditions/
└── hydraulic_variation_summary.md
```

---

## 2. Focused Tracer Study

### Objective
Validate mass conservation across all hydraulic scenarios using conservative tracers (no reactions, no sorption).

### Test Design

#### 2.1 Pulse Input Tests
- **Setup**: Short pulse (1-2 hours) of 1.0 mg/L tracer
- **Purpose**: Test breakthrough curve accuracy, peak preservation
- **Run on**: All hydraulic scenarios from Section 1

#### 2.2 Step Input Tests
- **Setup**: Sustained input (6+ hours) of 1.0 mg/L tracer
- **Purpose**: Test steady-state accuracy, long-term mass balance
- **Run on**: All hydraulic scenarios

#### 2.3 Variable Input Tests
- **Setup**: Time-varying concentration (sinusoidal, random)
- **Purpose**: Test model response to dynamic loading
- **Run on**: Selected hydraulic scenarios

### Metrics to Track

- **Total mass balance error** (should be < 2%)
- **Peak concentration** (should not exceed input)
- **Mass recovery** (pipe + overflow)
- **Mass storage** (pond + filter + SZ)
- **Breakthrough time** (compare to theoretical)
- **Tailing behavior** (long-term washout)

### Analysis Framework

1. **Mass balance closure**:
   ```
   Initial + Input = Output + Stored + Error
   ```

2. **Recovery analysis**:
   ```
   Recovery% = (Mass_out / Mass_in) × 100
   Storage% = (Mass_stored / Mass_in) × 100
   Sum should ≈ 100%
   ```

3. **Error attribution**:
   - By time period (startup, steady-state, drainage)
   - By component (pond, filter, SZ)
   - By regime (passthrough, mixing)

### Output Files

```
testing/tracer_study/
├── run_tracer_suite.py
├── analyze_tracer_results.py
├── compare_across_hydraulics.py
├── results/
│   ├── pulse_tests/
│   ├── step_tests/
│   └── variable_tests/
└── tracer_study_summary.md
```

---

## 3. Contaminant Parameter Sweep

### Objective
Understand model sensitivity to contaminant properties and identify parameter ranges where model performs well vs poorly.

### Parameters to Sweep

#### 3.1 Degradation Rate (Half-life)
- **Range**: 0.1 to 100 hours (or ∞ for conservative)
- **Why**: Affects mass removal, residence time requirements
- **Test points**: [0, 0.5, 1, 2, 5, 10, 20, 50, 100, ∞] hours

#### 3.2 Sorption Coefficient (Kd)
- **Range**: 0 to 10 L/kg
- **Why**: Controls retardation, peak attenuation
- **Test points**: [0, 0.1, 0.5, 1, 2, 5, 10] L/kg

#### 3.3 Volatilization Rate (Kvol)
- **Range**: 1e-12 to 1e-6 m/s
- **Why**: Additional removal pathway
- **Test points**: [0, 1e-10, 1e-8, 1e-6] m/s

#### 3.4 Combined Effects
- **Low removal** (HalfBio=100h, Kd=0, Kvol=0) - nearly conservative
- **Moderate removal** (HalfBio=10h, Kd=1, Kvol=1e-8)
- **High removal** (HalfBio=1h, Kd=5, Kvol=1e-6)

### Metrics to Track

- **Overall removal efficiency** (%)
- **Peak concentration reduction** (C_out / C_in)
- **Breakthrough time shift** (due to retardation)
- **Mass balance error** (should remain < 2%)
- **Numerical stability** (no crashes, no non-physical results)
- **Sensitivity coefficients**:
  ```
  S = (ΔOutput / Output) / (ΔParameter / Parameter)
  ```

### Analysis Approach

1. **Single parameter sweeps**:
   - Hold all parameters constant except one
   - Sweep through range
   - Plot output metrics vs parameter

2. **Parameter interactions**:
   - 2D contour plots (e.g., Kd vs HalfBio)
   - Identify synergistic effects
   - Find problematic parameter combinations

3. **Sensitivity ranking**:
   - Calculate normalized sensitivity for each parameter
   - Rank by importance
   - Identify parameters requiring careful calibration

### Output Files

```
testing/parameter_sweep/
├── run_parameter_sweep.py
├── analyze_sensitivity.py
├── plot_response_surfaces.py
├── results/
│   ├── halflife_sweep/
│   ├── sorption_sweep/
│   ├── volatilization_sweep/
│   └── combined_effects/
├── sensitivity_matrix.csv
└── parameter_sweep_summary.md
```

---

## 4. Time-Step Stability & Runtime Analysis

### Objective
Optimize the trade-off between numerical accuracy, stability, and computational efficiency.

### Test Matrix

#### 4.1 Time Step Sweep
- **Range**: 5s to 120s
- **Test points**: [5, 10, 15, 30, 60, 90, 120] seconds
- **For each dt**:
  - Measure runtime
  - Calculate mass balance error
  - Check stability (any crashes or non-physical results)
  - Compute Courant numbers (pond, filter)

#### 4.2 Spatial Resolution Sweep
- **Range**: 5 to 50 filter cells
- **Test points**: [5, 10, 15, 20, 30, 50] cells
- **For each n**:
  - Measure runtime
  - Calculate spatial truncation error
  - Compare to fine-mesh reference solution

#### 4.3 Combined dt-n Analysis
- **Objective**: Find optimal (dt, n) combinations
- **Approach**:
  - Create 2D grid of (dt, n) pairs
  - Run model for each combination
  - Plot runtime vs error contours
  - Identify Pareto-optimal points

### Metrics to Track

- **Wall-clock time** (total runtime in seconds)
- **Time per step** (runtime / number_of_steps)
- **Mass balance error** (absolute and relative)
- **Numerical stability indicators**:
  - Courant number statistics (mean, max, % above threshold)
  - Diffusion number statistics
  - Convergence of iterative solvers (if applicable)
- **Accuracy metrics**:
  - L2 error vs reference solution (if available)
  - Peak concentration preservation
  - Mass balance closure

### Analysis Framework

1. **Stability analysis**:
   - Plot Courant number distributions for each dt
   - Identify stability limits
   - Compare explicit vs implicit scheme performance

2. **Accuracy analysis**:
   - Error vs dt (temporal convergence rate)
   - Error vs dz (spatial convergence rate)
   - Should see O(dt²) for Crank-Nicolson, O(dz²) for centered differences

3. **Efficiency analysis**:
   - Runtime vs dt (should be linear: runtime ∝ 1/dt)
   - Runtime vs n (should be linear for tridiagonal solver: runtime ∝ n)
   - Find "sweet spot" where error is acceptable and runtime is minimized

4. **Recommendations**:
   - Optimal dt for different applications
   - Optimal n for different accuracy requirements
   - Guidelines for when to use stability fix

### Output Files

```
testing/timestep_analysis/
├── run_timestep_sweep.py
├── run_spatial_sweep.py
├── run_combined_analysis.py
├── analyze_performance.py
├── plot_pareto_frontier.py
├── results/
│   ├── temporal_convergence/
│   ├── spatial_convergence/
│   ├── runtime_data.csv
│   └── optimal_parameters.txt
└── timestep_analysis_summary.md
```

---

## Implementation Priority

### Phase 1 (High Priority - Foundation)
1. **Hydraulic Variations**: Sets up test scenarios for everything else
2. **Focused Tracer Study**: Establishes mass balance baseline

### Phase 2 (Medium Priority - Core Testing)
3. **Time-Step Stability**: Practical for users, affects daily usage

### Phase 3 (Lower Priority - Advanced)
4. **Parameter Sweep**: Important for calibration, but model is already validated

---

## Expected Outcomes

### Deliverables
1. **Comprehensive test suite** in `testing/` directory
2. **Summary reports** for each testing area
3. **User guidelines** for:
   - When to use which time step
   - Expected accuracy for different scenarios
   - Parameter calibration recommendations
4. **Diagnostic plots** showing model behavior across conditions
5. **Performance benchmarks** for runtime expectations

### Scientific Understanding
- **Numerical behavior**: When and why errors occur
- **Physical limits**: Conditions where model is most/least accurate
- **Optimization**: Best practices for accuracy vs efficiency
- **Validation**: Confidence in model predictions for different scenarios

### Documentation
- Update README with testing results summary
- Create user guide with recommendations
- Publish testing methodology (potential paper?)

---

## Notes

- All tests should use consistent random seeds for reproducibility
- Save intermediate results for later analysis
- Use version control to track parameter changes
- Consider creating automated CI/CD tests for key scenarios
- Document computational environment (CPU, RAM, Python version)

---

## Questions to Address

1. Should we test on real storm data or synthetic hydrographs?
2. What level of error is acceptable for different applications?
3. Are there specific contaminants of concern (guide parameter ranges)?
4. What is the computational budget (how long can tests run)?
5. Do we need uncertainty quantification (Monte Carlo)?

---

*This plan provides a roadmap for comprehensive model testing and validation. Each section can be implemented independently, allowing for flexible prioritization based on project needs.*
