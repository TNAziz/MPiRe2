# Testing Directory

This directory contains all test cases, diagnostic scripts, and analysis tools used during the development and validation of the bioretention cell model.

## Test Scripts

### Conservative Tracer Tests
- `kvalitetCHwComm_LW_CrankNicolson_Tracer.py` - Initial conservative tracer test (identified 21% error)
- `kvalitetCHwComm_LW_CrankNicolson_Tracer_VarVolume.py` - Variable-volume hypothesis test
- `kvalitetCHwComm_LW_CrankNicolson_Tracer_FIXED.py` - First corrected version with stability fix
- `kvalitetCHwComm_LW_CrankNicolson_Tracer_FINAL.py` - Final corrected tracer model
- `kvalitetCHwComm_LW_CrankNicolson_Tracer_RK2.py` - Runge-Kutta 2 implementation for comparison

### Test Runners
- `run_tracer_test.py` - Automated tracer test runner with diagnostic plots
- `run_tracer_test_comparison.py` - Compare different tracer model versions
- `test_fixed_model_with_tracer.py` - Validate fixed model with tracer parameters
- `test_stability_fix_comparison.py` - Before/after stability fix comparison
- `run_sensitivity_analysis.py` - Parameter sensitivity analysis
- `run_stability_constrained_analysis.py` - Stability-constrained parameter exploration

## Diagnostic Tools

### Mass Balance Analysis
- `diagnose_mass_balance.py` - Pond concentration diagnostics
- `diagnose_remaining_error.py` - Step-by-step error analysis
- `analyze_mass_balance.py` - Component-wise mass balance tracking
- `debug_mass_accounting.py` - Mass pathway debugging
- `verify_mass_balance_logic.py` - Accounting logic validation
- `compare_transport_mass_balance.py` - Compare transport mass balance across versions
- `summarize_transport_comparison.py` - Summary statistics for transport comparison

### Error Source Investigation
- `investigate_pond_equation.py` - **Critical diagnostic that found the bug!**
- `analyze_error_sources.py` - Regime-based error analysis (passthrough vs mixing)
- `compare_rk2_vs_euler.py` - RK2 vs Forward Euler comparison
- `analyze_stability_criteria.py` - Stability criteria analysis
- `trace_indexing.py` - Time-stepping index verification

### Flow Analysis
- `analyze_flow_pathways.py` - Flow routing analysis
- `investigate_storage.py` - Storage dynamics investigation

## Plotting Scripts

- `plot_hydrograph.py` - Basic hydrograph plotting
- `plot_comparison.py` - Compare model outputs
- `plot_final_tracer_results.py` - Final validation plots
- `compare_hydrographs.py` - Hydrograph comparison utility
- `compare_all_hydrographs.py` - Multi-version hydrograph comparison
- `resample_hydrograph.py` - Hydrograph resampling utility

## Alternative Model Versions

- `kvalitetCHwComm_LW.py` - Explicit (forward Euler) transport model

## Key Findings from Testing

1. **Conservative tracer testing revealed 21% mass balance error** in original model
2. **investigate_pond_equation.py identified root cause**: shallow pond instability (Courant >> 1)
3. **Stability fix reduced error to 1.5%** - a 93% improvement
4. **RK2 testing showed passthrough dominates remaining error**, not temporal discretization
5. **Error source analysis**: 53% from passthrough regime, 47% from mixing regime

## Running Tests

Most test scripts can be run directly:
```bash
python3 testing/test_fixed_model_with_tracer.py
python3 testing/diagnose_remaining_error.py
python3 testing/compare_rk2_vs_euler.py
```

Tests use the main models in the parent directory and read/write data from the `inputs/` and `outputs/` directories.

## Historical Significance

This testing framework documented the complete investigation journey from problem discovery to solution:
- Phase 1: Code review
- Phase 2: Conservative tracer test development (discovered 21% error)
- Phase 3: Variable-volume hypothesis (rejected)
- Phase 4: Pond equation investigation (found root cause)
- Phase 5: Solution implementation (achieved 1.5% error)
- Phase 6: RK2 investigation (confirmed passthrough is limiting factor)

See `../COMPLETE_INVESTIGATION_SUMMARY.md` for full details.
