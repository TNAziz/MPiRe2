#!/bin/bash
#
# Run all parameter sweeps to validate model reliability
#
# This script runs:
# 1. Degradation rate sweep (9 tests)
# 2. Sorption coefficient sweep (7 tests)
# 3. Volatilization rate sweep (7 tests)
# 4. Combined pollutant profiles (6 tests)
#
# Total: 29 model runs
# Estimated time: ~5-10 minutes (depending on system)
#

echo "======================================================================"
echo "CONTAMINANT PARAMETER SWEEP - COMPREHENSIVE TEST SUITE"
echo "======================================================================"
echo ""
echo "This will run 29 simulations to test model reliability across"
echo "different pollutant parameters."
echo ""
echo "Results will be saved to: testing/parameter_sweep/results/"
echo ""
read -p "Press Enter to continue or Ctrl+C to cancel..."
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR/../.."

echo "======================================================================"
echo "TEST 1/4: DEGRADATION RATE SWEEP"
echo "======================================================================"
python3 testing/parameter_sweep/sweep_degradation.py
if [ $? -ne 0 ]; then
    echo "ERROR: Degradation sweep failed"
    exit 1
fi

echo ""
echo "======================================================================"
echo "TEST 2/4: SORPTION COEFFICIENT SWEEP"
echo "======================================================================"
python3 testing/parameter_sweep/sweep_sorption.py
if [ $? -ne 0 ]; then
    echo "ERROR: Sorption sweep failed"
    exit 1
fi

echo ""
echo "======================================================================"
echo "TEST 3/4: VOLATILIZATION RATE SWEEP"
echo "======================================================================"
python3 testing/parameter_sweep/sweep_volatilization.py
if [ $? -ne 0 ]; then
    echo "ERROR: Volatilization sweep failed"
    exit 1
fi

echo ""
echo "======================================================================"
echo "TEST 4/4: COMBINED POLLUTANT PROFILES"
echo "======================================================================"
python3 testing/parameter_sweep/sweep_combined.py
if [ $? -ne 0 ]; then
    echo "ERROR: Combined sweep failed"
    exit 1
fi

echo ""
echo "======================================================================"
echo "ALL TESTS COMPLETE"
echo "======================================================================"
echo ""
echo "Results saved to: testing/parameter_sweep/results/"
echo ""
echo "Next steps:"
echo "  1. Review CSV files in results/ directory"
echo "  2. Check for any failures (errors > 2%)"
echo "  3. Generate visualizations (analysis tools coming soon)"
echo "  4. Document reliable parameter ranges"
echo ""
echo "======================================================================"
