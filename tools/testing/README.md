# Testing Tools

Test frameworks and validation scripts.

## Files

- **run_quick_test.py** - Quick 3-case validation test
- **run_pollutant_test_matrix.py** - Full 9-pollutant test matrix
- **test_mass_conservation.py** - Mass conservation validation
- **test_sorption_capacity.py** - Sorption capacity tests
- **sensitivity_analysis.py** - Sensitivity analysis framework
- **quick_sensitivity_test.py** - Quick sensitivity check

## Usage

```bash
# Run quick validation test
python3 tools/testing/run_quick_test.py --yes

# Run full test matrix
python3 tools/testing/run_pollutant_test_matrix.py
```

## Output

Test results saved to `outputs/` with suffixes indicating test case
