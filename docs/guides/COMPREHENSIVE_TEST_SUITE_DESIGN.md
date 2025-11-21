# Test Suite Design for MPiRe2 Model Quality Assurance

## Current Testing Status

### Existing Tests (tools/testing/)

1. **run_quick_test.py** - 3 pollutants (NO3, Copper, Lead)
2. **run_pollutant_test_matrix.py** - 9 pollutants spanning Kd range
3. **test_mass_conservation.py** - Analytical mass conservation check
4. **test_sorption_capacity.py** - Long-term capacity assessment
5. **sensitivity_analysis.py** - Parameter sensitivity
6. **quick_sensitivity_test.py** - Quick sensitivity check

### Gaps in Current Testing

❌ **No pure hydraulic test** (without transport)
❌ **No conservative tracer** (Kd=0, no sorption)
❌ **No explicit biodegradation test** (halfbio < ∞)
❌ **No volatilization test** (Kvol > 0)
❌ **No combined process test** (sorption + degradation + volatilization)
❌ **No regression tests** (known results to compare against)

---

## Proposed Test Suite

### **Test Suite Goals:**
1. **Fast execution** (<5 minutes total)
2. **Comprehensive coverage** (all major processes)
3. **Regression protection** (catch breaking changes)
4. **Clear pass/fail criteria**
5. **Easy to run** (single command)

---

## Test Categories

### 1. **Hydraulic Test** (No Transport)

**Purpose**: Validate water balance without pollutants

**Test Parameters:**
```python
{
    'name': 'hydraulic_only',
    'description': 'Pure water balance test',
    'duration': '7.3 days',  # 10% of full simulation
    'expected_results': {
        'overflow_fraction': 0.02,  # 2% overflow for 280 m² cell
        'pipe_fraction': 0.89,
        'infiltration_fraction': 0.0,  # Lined system
        'ET_fraction': '<0.01',
        'mass_balance_error': '<0.001%',
    }
}
```

**What it validates:**
- Pond water balance
- Filter saturation dynamics
- Submerged zone behavior
- Overflow vs. pipe discharge split
- Evapotranspiration calculation

**Pass criteria:**
- ✓ Mass balance error < 0.001%
- ✓ No negative water depths
- ✓ Saturation stays within [0, 1]

---

### 2. **Conservative Tracer Test** (Kd=0)

**Purpose**: Validate advection/dispersion without sorption

**Test Parameters:**
```python
{
    'name': 'conservative_tracer',
    'pollutant': 'Conservative',
    'Kd': 0.0,  # No sorption
    'halfbio': 1e10,  # No degradation
    'Kvol': 0.0,  # No volatilization
    'alfak': 0.0,
    'description': 'Pure advection-dispersion test',
    'expected_results': {
        'removal_efficiency': 0.0,  # No removal mechanisms
        'effluent_fraction': 1.0,  # All mass exits
        'storage_fraction': 0.0,  # No retention
        'mass_balance_error': '<0.001%',
    }
}
```

**What it validates:**
- Advection (transport by flow)
- Dispersion/diffusion
- Numerical stability
- Mass tracking accuracy

**Pass criteria:**
- ✓ Removal = 0% (±0.5%)
- ✓ Effluent ≈ Influent
- ✓ Storage ≈ 0 mg
- ✓ Mass balance error < 0.001%

---

### 3. **Lightly Sorptive Tracer Test** (Low Kd)

**Purpose**: Validate kinetic sorption for mobile pollutants

**Test Parameters:**
```python
{
    'name': 'light_sorption',
    'pollutant': 'Nitrate',
    'Kd': 0.5,  # Low sorption
    'halfbio': 1e10,
    'Kvol': 0.0,
    'alfak': 0.001,  # Kinetic sorption
    'description': 'Lightly sorptive pollutant (kinetic model)',
    'expected_results': {
        'removal_efficiency': '3-12%',  # Modest retention
        'sorption_model': 'kinetic',  # R < 10
        'filter_storage': '>0',
        'mass_balance_error': '<0.01%',
    }
}
```

**What it validates:**
- Kinetic sorption (two-site model)
- Sorption rate (alfak)
- Model selection (kinetic vs equilibrium)
- Breakthrough behavior

**Pass criteria:**
- ✓ Uses kinetic model (R < 10)
- ✓ Removal 3-12%
- ✓ Some storage in filter
- ✓ Mass balance error < 0.01%

---

### 4. **Highly Sorptive Tracer Test** (High Kd)

**Purpose**: Validate equilibrium sorption for immobile pollutants

**Test Parameters:**
```python
{
    'name': 'high_sorption',
    'pollutant': 'Lead',
    'Kd': 800.0,  # Strong sorption
    'halfbio': 1e10,
    'Kvol': 0.0,
    'alfak': 0.001,
    'description': 'Highly sorptive metal (equilibrium model)',
    'expected_results': {
        'removal_efficiency': '>95%',
        'sorption_model': 'equilibrium',  # R > 10
        'filter_storage': 'high',
        'pipe_breakthrough': '<1%',
        'mass_balance_error': '<0.001%',
        'closure_method': 'required',  # Concentrations underflow
    }
}
```

**What it validates:**
- Equilibrium sorption (instantaneous)
- Retardation factor calculation
- Closure-based mass tracking (high Kd)
- Near-complete retention

**Pass criteria:**
- ✓ Uses equilibrium model (R > 10)
- ✓ Removal > 95%
- ✓ Filter stores most mass
- ✓ Negligible pipe breakthrough
- ✓ Closure method handles underflow

---

### 5. **Biodegradation Test**

**Purpose**: Validate first-order degradation

**Test Parameters:**
```python
{
    'name': 'biodegradation',
    'pollutant': 'Atrazine',
    'Kd': 6.7,  # Moderate sorption
    'halfbio': 54.0,  # 54-day half-life
    'Kvol': 0.0,
    'alfak': 0.001,
    'description': 'Biodegradable pesticide',
    'expected_results': {
        'removal_efficiency': '>50%',  # Sorption + degradation
        'biodegraded_fraction': '>20%',
        'stored_fraction': '>10%',
        'effluent_fraction': '<50%',
        'mass_balance_error': '<0.01%',
    }
}
```

**What it validates:**
- First-order decay (halfbio)
- Degradation in dissolved phase
- Interaction with sorption
- Mass accounting for degraded mass

**Pass criteria:**
- ✓ Biodegraded mass > 0
- ✓ Total removal > sorption alone would give
- ✓ Degradation rate matches half-life
- ✓ Mass balance: Input = Output + Stored + Degraded

---

### 6. **Volatilization Test**

**Purpose**: Validate volatilization loss

**Test Parameters:**
```python
{
    'name': 'volatilization',
    'pollutant': 'Benzene',
    'Kd': 5.0,
    'halfbio': 1e10,
    'Kvol': 0.02,  # Moderate volatilization (1/d)
    'alfak': 0.001,
    'description': 'Volatile organic compound',
    'expected_results': {
        'removal_efficiency': '>10%',
        'volatilized_fraction': '>5%',
        'mass_balance_error': '<0.01%',
    }
}
```

**What it validates:**
- Volatilization rate (Kvol)
- Pond surface loss
- Mass tracking for volatilized mass

**Pass criteria:**
- ✓ Volatilized mass > 0
- ✓ Removal > sorption alone
- ✓ Mass balance includes volatilization

---

### 7. **Combined Processes Test**

**Purpose**: Validate all processes together

**Test Parameters:**
```python
{
    'name': 'combined_all',
    'pollutant': 'PAH',
    'Kd': 1000.0,  # High sorption
    'halfbio': 100.0,  # Slow degradation
    'Kvol': 0.001,  # Slight volatilization
    'alfak': 0.001,
    'description': 'All fate processes active',
    'expected_results': {
        'removal_efficiency': '>90%',
        'biodegraded_fraction': '>0',
        'volatilized_fraction': '>0',
        'stored_fraction': '>80%',
        'mass_balance_error': '<0.01%',
    }
}
```

**What it validates:**
- Operator splitting correctness
- Process interaction
- Total mass accounting

**Pass criteria:**
- ✓ All removal pathways have mass > 0
- ✓ Total mass balance closes
- ✓ No negative masses

---

### 8. **Mass Balance Regression Test**

**Purpose**: Detect changes in model behavior

**Test Parameters:**
```python
{
    'name': 'regression_reference',
    'pollutant': 'Copper',
    'Kd': 200.0,
    'halfbio': 1e10,
    'Kvol': 0.0,
    'alfak': 1.16667e-06,
    'description': 'Reference case with known results',
    'expected_results': {
        # These are from validated run (280 m² cell)
        'removal_efficiency': 97.54,  # ±1%
        'effluent_mass_mg': 281.28,  # ±10%
        'overflow_mg': 220.88,  # ±10%
        'pipe_mg': 60.40,  # ±20%
        'stored_mg': 11152.57,  # ±10%
        'mass_balance_error': '<0.001%',
    }
}
```

**What it validates:**
- No regression from known-good results
- Reproducibility
- Numerical precision

**Pass criteria:**
- ✓ All metrics within tolerance of reference values

---

### 9. **Extreme Parameter Test**

**Purpose**: Test numerical stability at extremes

**Test Parameters:**
```python
{
    'name': 'extreme_kd',
    'pollutant': 'Extreme',
    'Kd': 13_270_000,  # Extremely high Kd (BaP/GAC)
    'halfbio': 1e10,
    'Kvol': 0.0,
    'alfak': 0.001,
    'description': 'Stress test for numerical stability',
    'expected_results': {
        'removal_efficiency': '>99.9%',
        'concentration_underflow': True,
        'closure_method_used': True,
        'no_nan_inf': True,
        'mass_balance_error': '<0.01%',
    }
}
```

**What it validates:**
- Numerical stability
- Underflow handling
- Closure method robustness
- No NaN/Inf values

**Pass criteria:**
- ✓ No crashes
- ✓ No NaN or Inf in results
- ✓ Mass balance maintained via closure
- ✓ All mass stored (essentially irreversible)

---

### 10. **Short Pulse Test**

**Purpose**: Test dynamic response to pulse input

**Test Parameters:**
```python
{
    'name': 'pulse_response',
    'input': 'Single pulse at t=10hr, duration=1hr',
    'pollutant': 'Tracer',
    'Kd': 20.0,  # Moderate
    'description': 'Impulse response for model calibration',
    'expected_results': {
        'peak_time': 'within 5-10 hours',
        'peak_attenuation': '>50%',
        'tail_persistence': '>24 hours',
        'mass_recovery': '>95%',
    }
}
```

**What it validates:**
- Transient response
- Peak attenuation
- Breakthrough curve shape
- Tailing behavior

**Pass criteria:**
- ✓ Peak occurs after pulse
- ✓ Concentration decreases monotonically after peak
- ✓ Total mass recovered

---

## Implementation Structure

### File: `tools/testing/comprehensive_test_suite.py`

```python
#!/usr/bin/env python3
"""
Comprehensive Test Suite for MPiRe2 Model Quality Assurance

Run this suite after any model change to ensure:
1. Hydraulic balance is maintained
2. Transport processes work correctly
3. Mass balance closes properly
4. No regression from known results

Runtime: ~5-10 minutes for all tests
"""

import sys
from pathlib import Path
_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_root))

from test_definitions import TEST_SUITE
from test_runner import run_test_suite
from test_reporter import generate_report

def main():
    print("="*80)
    print("COMPREHENSIVE MODEL TEST SUITE")
    print("="*80)
    print()

    # Run all tests
    results = run_test_suite(TEST_SUITE)

    # Generate report
    report = generate_report(results)

    # Print summary
    print_summary(report)

    # Exit with appropriate code
    if report['all_passed']:
        print("\n✅ ALL TESTS PASSED")
        sys.exit(0)
    else:
        print(f"\n❌ {report['num_failed']} TESTS FAILED")
        sys.exit(1)
```

---

## Test Execution Strategy

### Option 1: Full Suite
```bash
python3 tools/testing/comprehensive_test_suite.py
# Runs all 10 tests (~5-10 min)
```

### Option 2: Quick Check
```bash
python3 tools/testing/comprehensive_test_suite.py --quick
# Runs tests 1-5 only (~2-3 min)
```

### Option 3: Specific Category
```bash
python3 tools/testing/comprehensive_test_suite.py --category=sorption
# Runs tests 3-4 only
```

### Option 4: Regression Only
```bash
python3 tools/testing/comprehensive_test_suite.py --regression
# Runs test 8 only (~1 min)
```

---

## Pass/Fail Criteria

### Universal Criteria (all tests)
- ✓ **No crashes or errors**
- ✓ **No NaN or Inf values**
- ✓ **Mass balance error < threshold**
- ✓ **No negative masses**
- ✓ **Saturation within [0, 1]**

### Test-Specific Criteria
Each test has specific expected ranges (see above)

---

## Output Format

### Console Output
```
================================================================================
COMPREHENSIVE MODEL TEST SUITE
================================================================================

[1/10] Running: hydraulic_only...
  ✓ Mass balance: 0.0001% error
  ✓ Overflow fraction: 2.1% (expected: 2%)
  ✓ No negative depths
  Status: PASS (1.2s)

[2/10] Running: conservative_tracer...
  ✓ Removal: 0.2% (expected: 0%)
  ✓ Effluent = Influent (99.8% recovery)
  ✓ Mass balance: 0.0003% error
  Status: PASS (1.5s)

...

[8/10] Running: regression_reference...
  ⚠ Removal: 96.8% (expected: 97.5±1%)
  ✓ Effluent: 285 mg (expected: 281±28 mg)
  ✓ Mass balance: 0.0001% error
  Status: PASS (1.4s)

...

================================================================================
SUMMARY
================================================================================
Total Tests: 10
Passed: 10
Failed: 0
Runtime: 8.3 minutes

✅ ALL TESTS PASSED
```

### Report File (`test_results.json`)
```json
{
  "timestamp": "2025-11-21T14:30:00",
  "total_tests": 10,
  "passed": 10,
  "failed": 0,
  "runtime_seconds": 498,
  "tests": [
    {
      "name": "hydraulic_only",
      "status": "pass",
      "runtime": 1.2,
      "metrics": {
        "mass_balance_error": 0.0001,
        "overflow_fraction": 0.021
      }
    },
    ...
  ]
}
```

---

## Integration with CI/CD

### GitHub Actions Example
```yaml
name: Model Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Install dependencies
        run: pip install numpy matplotlib pandas
      - name: Run test suite
        run: python3 tools/testing/comprehensive_test_suite.py
```

---

## Next Steps

1. **Implement test_definitions.py** - Define all test cases
2. **Implement test_runner.py** - Execute tests and collect results
3. **Implement test_reporter.py** - Generate reports
4. **Establish reference values** - Run current model to get baselines
5. **Document** - Add to docs/guides/

---

## Benefits

✅ **Quality Assurance** - Catch breaking changes before deployment
✅ **Regression Protection** - Ensure model behavior stays consistent
✅ **Fast Feedback** - 5-10 minute runtime
✅ **Comprehensive** - Covers all major processes
✅ **Easy to Use** - Single command execution
✅ **Good Documentation** - Clear pass/fail criteria

Would you like me to implement this test suite?
