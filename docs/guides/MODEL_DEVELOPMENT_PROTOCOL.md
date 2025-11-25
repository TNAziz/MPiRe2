# Model Development and Testing Protocol

## Workflow for Implementing and Testing Model Changes

This document establishes the protocol for making changes to the MPiRe2 model while maintaining quality and preventing regressions.

---

## Overview

```
┌─────────────────┐
│  Current Model  │  ← Validated, working code
│  (Baseline)     │
└────────┬────────┘
         │
         ├─── 1. Create test branch
         │
         ├─── 2. Make changes
         │
         ├─── 3. Run test suite
         │
         ├─── 4. Compare to baseline
         │
         ├─── 5. Investigate differences
         │
         ├─── 6. Decision point:
         │       - Update baseline (improvement)
         │       - Fix code (regression)
         │       - Document (acceptable change)
         │
         └─── 7. Merge to main
```

---

## Step-by-Step Protocol

### Step 0: Initial Setup (One-Time)

**Establish baseline results from current validated model**

```bash
# 1. Ensure you're on a known-good commit
git checkout main
git pull

# 2. Run comprehensive test suite to generate baselines
python3 tools/testing/comprehensive_test_suite.py --establish-baseline

# This creates: tools/testing/baseline_results.json
```

**baseline_results.json** will contain:
```json
{
  "version": "v2.0",
  "commit": "46b8332",
  "date": "2025-11-21",
  "configuration": {
    "cell_area_m2": 280.0,
    "filter_depth_m": 0.457,
    "dt_seconds": 20.0,
    "simulation_days": 73.0
  },
  "test_results": {
    "hydraulic_only": {...},
    "conservative_tracer": {...},
    "copper_reference": {
      "removal_efficiency": 97.54,
      "effluent_mass_mg": 281.28,
      "overflow_mg": 220.88,
      "pipe_mg": 60.40,
      "filter_storage_mg": 11152.57,
      "mass_balance_error": 0.0000
    },
    ...
  }
}
```

**Commit baseline:**
```bash
git add tools/testing/baseline_results.json
git commit -m "Establish baseline test results for v2.0"
git push
```

---

### Step 1: Create Development Branch

```bash
# Create descriptive branch for your changes
git checkout -b feature/improve-sorption-kinetics
# or
git checkout -b fix/mass-balance-overflow
# or
git checkout -b refactor/simplify-transport-solver
```

**Branch naming conventions:**
- `feature/` - New functionality
- `fix/` - Bug fixes
- `refactor/` - Code restructuring (no behavior change)
- `perf/` - Performance improvements
- `test/` - Test improvements

---

### Step 2: Make Your Changes

**Example scenarios:**

#### Scenario A: Improve Numerical Method
```python
# In core/transport.py

# BEFORE:
def solve_transport(C, dt, dx, velocity):
    # Explicit Euler (first-order accurate)
    C_new = C - velocity * dt/dx * (C[1:] - C[:-1])
    return C_new

# AFTER:
def solve_transport(C, dt, dx, velocity):
    # Crank-Nicolson (second-order accurate)
    # ... improved implementation
    return C_new
```

#### Scenario B: Add New Process
```python
# In core/transport.py

# Add plant uptake mechanism
def calculate_plant_uptake(C, uptake_rate, root_density):
    """Calculate mass removed by plant uptake"""
    uptake_flux = uptake_rate * root_density * C
    return uptake_flux
```

#### Scenario C: Fix Bug
```python
# In core/hydraulics.py

# BEFORE (BUG):
overflow = max(0, volume - max_volume)  # Wrong sign!

# AFTER (FIX):
overflow = max(0, volume - max_volume)  # Corrected
```

**Document your changes:**
```python
# Add clear comments
"""
CHANGE LOG (2025-11-21):
Improved sorption kinetics to use variable-step integrator
for better accuracy with fast reaction rates.

Expected impact:
- Slightly higher removal efficiency for high alfak cases
- Better mass balance (< 0.001% error instead of 0.01%)
- 10% slower runtime

References: Smith et al. (2024) WRR
"""
```

---

### Step 3: Run Test Suite

```bash
# Run comprehensive test suite
python3 tools/testing/comprehensive_test_suite.py --compare-to-baseline

# Or run specific tests:
python3 tools/testing/comprehensive_test_suite.py --test=copper_reference
```

**What this does:**
1. Runs all tests with your modified code
2. Compares results to baseline
3. Flags any differences outside tolerance
4. Generates comparison report

---

### Step 4: Review Test Results

**Example output:**

```
================================================================================
TEST SUITE RESULTS - Comparison to Baseline
================================================================================
Baseline: v2.0 (commit 46b8332, 2025-11-21)
Current:  feature/improve-sorption-kinetics (uncommitted changes)

Test Results:
--------------------------------------------------------------------------------

[1/10] hydraulic_only
  Status: ✓ PASS - No changes detected
  All metrics within tolerance

[2/10] conservative_tracer
  Status: ✓ PASS - No changes detected
  All metrics within tolerance

[3/10] light_sorption (NO3)
  Status: ⚠ CHANGED - Within tolerance but notable differences

  Metric                 Baseline      Current       Diff        Status
  ─────────────────────────────────────────────────────────────────────
  Removal Efficiency     3.83%         4.12%        +0.29%       ✓ (±1%)
  Effluent Mass          1896.7 g      1890.5 g     -0.3%        ✓ (±10%)
  Mass Balance Error     0.0033%       0.0008%      -0.0025%     ✓ Improved!

  → Change appears to be an IMPROVEMENT (lower mass balance error)

[8/10] copper_reference (REGRESSION TEST)
  Status: ⚠ CHANGED - Differences detected

  Metric                 Baseline      Current       Diff        Status
  ─────────────────────────────────────────────────────────────────────
  Removal Efficiency     97.54%        97.68%       +0.14%       ✓ (±1%)
  Effluent Mass          281.28 mg     278.45 mg    -1.0%        ✓ (±10%)
  Filter Storage         11152.57 mg   11155.40 mg  +0.03%       ✓ (±10%)
  Mass Balance Error     0.0000%       0.0001%      +0.0001%     ✓ (<0.001%)

  → Changes are WITHIN TOLERANCE
  → Appears to be improvement (better removal, similar mass balance)

[9/10] extreme_kd
  Status: ❌ FAIL - Results outside tolerance

  Metric                 Baseline      Current       Diff        Status
  ─────────────────────────────────────────────────────────────────────
  Removal Efficiency     99.92%        89.34%       -10.58%      ❌ (±1%)
  Mass Balance Error     0.0001%       5.234%       +5.234%      ❌ (<0.001%)

  → REGRESSION DETECTED - Model broke for extreme Kd!

================================================================================
SUMMARY
================================================================================
Total Tests: 10
Passed:      7
Changed (within tolerance): 2
Failed:      1

⚠ WARNING: 1 test failed - investigate before merging!

Failed tests:
  - extreme_kd: Removal dropped 10%, mass balance error increased 5000×
```

---

### Step 5: Investigate Differences

**Decision Tree:**

```
Test Result
    │
    ├─ ✓ PASS (no changes) ──────────────→ Great! Proceed to Step 6
    │
    ├─ ⚠ CHANGED (within tolerance)
    │   │
    │   ├─ Improvement? ────────────────→ Document, proceed to Step 6
    │   │
    │   └─ Unexpected? ─────────────────→ Investigate why it changed
    │
    └─ ❌ FAIL (outside tolerance)
        │
        └─ STOP! Investigate before proceeding
```

**Investigation steps for failures:**

```bash
# 1. Check what changed in detail
python3 tools/testing/comprehensive_test_suite.py --test=extreme_kd --verbose

# 2. Look at detailed output
cat outputs/mass_balance_detailed_extreme_kd.txt

# 3. Compare to baseline
diff outputs/mass_balance_detailed_extreme_kd.txt \
     tools/testing/baseline_outputs/mass_balance_detailed_extreme_kd.txt

# 4. Check for NaN/Inf
grep -E "nan|inf|NaN|Inf" outputs/*.txt

# 5. Run in debug mode
python3 -m pdb core/transport.py
```

**Common issues and solutions:**

| Issue | Likely Cause | Solution |
|-------|--------------|----------|
| Mass balance error increased | Lost numerical precision | Check for division, underflow |
| Removal dropped significantly | Bug in sorption/removal | Check equations |
| NaN/Inf values | Division by zero | Add checks, use max(x, epsilon) |
| Changed but don't know why | Side effect of change | Review all modified code |

---

### Step 6: Decision Point

Based on test results, choose one of three paths:

#### Path A: Update Baseline (Intentional Improvement)

**When to do this:**
- ✓ All tests pass or show improvements
- ✓ You understand why results changed
- ✓ Changes are desirable (better accuracy, fixed bug)
- ✓ Mass balance errors decreased
- ✓ Physically realistic behavior

**How to do it:**
```bash
# 1. Document the improvement
cat > docs/changes/improvement_$(date +%Y%m%d).md << 'EOF'
# Improvement: Better Sorption Kinetics

## Change
Implemented variable-step integrator for sorption kinetics

## Impact
- Removal efficiency increased 0.1-0.2% (more accurate)
- Mass balance errors reduced from 0.003% to 0.001%
- Runtime increased ~10%

## Validation
All tests pass. Copper reference case:
- Before: 97.54% removal
- After: 97.68% removal (+0.14%)
- Mass balance: 0.0001% (within tolerance)

## Baseline Update
Updated baseline to reflect improved accuracy.
EOF

# 2. Update baseline
python3 tools/testing/comprehensive_test_suite.py --update-baseline

# 3. Commit changes
git add -A
git commit -m "Improve sorption kinetics with variable-step integrator

- Implemented adaptive timestepping for sorption
- Reduced mass balance errors by 3×
- All tests pass, baseline updated

Closes #123"

git push origin feature/improve-sorption-kinetics
```

#### Path B: Fix Code (Regression/Bug)

**When to do this:**
- ❌ Tests fail
- ❌ Mass balance errors increased
- ❌ Removal efficiency dropped unexpectedly
- ❌ NaN/Inf values appeared
- ❌ Results don't make physical sense

**How to do it:**
```bash
# 1. Identify the problem
# Look at the diff between baseline and current

# 2. Fix the code
# Revert problematic changes or fix the bug

# 3. Re-run tests
python3 tools/testing/comprehensive_test_suite.py --compare-to-baseline

# 4. Iterate until tests pass
# Repeat Steps 2-3

# 5. Once tests pass, commit
git add -A
git commit -m "Fix mass balance error in extreme Kd case

Bug: Division underflow caused mass balance error
Fix: Use max(concentration, 1e-20) to prevent underflow

All tests now pass against baseline."

git push origin fix/extreme-kd-underflow
```

#### Path C: Document Acceptable Change

**When to do this:**
- Results changed but within tolerance
- Change is neither improvement nor regression
- Expected side effect of modifications
- Trade-off (e.g., accuracy vs. speed)

**How to do it:**
```bash
# Document but don't update baseline
cat > docs/changes/note_$(date +%Y%m%d).md << 'EOF'
# Note: Performance Optimization Trade-off

## Change
Simplified overflow calculation for 2× speedup

## Impact
- Runtime reduced 50%
- Results unchanged for most cases
- Slight difference in edge cases (within tolerance)

## Decision
Acceptable trade-off. Baseline not updated since
behavior is essentially equivalent.
EOF

git add docs/changes/note_*.md
git commit -m "Document performance optimization trade-off"
```

---

### Step 7: Merge to Main

Once tests pass:

```bash
# 1. Merge latest main into your branch
git checkout feature/improve-sorption-kinetics
git fetch origin
git merge origin/main

# 2. Resolve any conflicts

# 3. Run tests again after merge
python3 tools/testing/comprehensive_test_suite.py --compare-to-baseline

# 4. If tests still pass, merge
git checkout main
git merge feature/improve-sorption-kinetics

# 5. Push to main
git push origin main

# 6. Tag if significant
git tag -a v2.1 -m "Improved sorption kinetics"
git push origin v2.1

# 7. Clean up branch
git branch -d feature/improve-sorption-kinetics
git push origin --delete feature/improve-sorption-kinetics
```

---

## Special Cases

### Case 1: Fixing a Bug in Baseline

If you discover the **baseline itself was wrong**:

```bash
# 1. Document the bug
cat > docs/bugs/bug_found_$(date +%Y%m%d).md << 'EOF'
# Bug Found in Baseline

## Issue
Baseline results had incorrect overflow calculation
due to bug in v2.0 code (line 234, wrong sign)

## Evidence
- Physical impossibility: negative overflow
- Literature values don't match
- Validation data shows different behavior

## Fix
Corrected sign in overflow equation

## Baseline Update
Baseline updated to reflect correct behavior.
Previous baseline was INCORRECT.
EOF

# 2. Fix bug
# Edit code...

# 3. Update baseline
python3 tools/testing/comprehensive_test_suite.py --update-baseline \
  --reason="bug-fix-v2.0-overflow"

# 4. Commit with clear message
git commit -m "Fix overflow calculation bug (baseline was incorrect)

BUG: Overflow had wrong sign since v2.0
FIX: Corrected equation in hydraulics.py:234

Baseline updated - previous baseline was WRONG.
All tests now pass with physically realistic results."
```

### Case 2: Configuration Change

If you change cell size, dt, or other configuration:

```bash
# Different cell size = different baseline needed
python3 tools/testing/comprehensive_test_suite.py --establish-baseline \
  --config="400m2_cell" \
  --output="tools/testing/baseline_400m2.json"

# Now you have two baselines:
# - baseline_results.json (280 m² reference)
# - baseline_400m2.json (400 m² configuration)
```

### Case 3: Large Refactoring

If restructuring code without changing behavior:

```bash
# 1. Run tests BEFORE refactoring
python3 tools/testing/comprehensive_test_suite.py > before_refactor.txt

# 2. Refactor code
# ... make structural changes ...

# 3. Run tests AFTER refactoring
python3 tools/testing/comprehensive_test_suite.py > after_refactor.txt

# 4. Compare - should be IDENTICAL
diff before_refactor.txt after_refactor.txt

# If identical:
# ✓ Refactoring succeeded (no behavior change)

# If different:
# ❌ Refactoring introduced bug - investigate!
```

---

## Tolerance Guidelines

### When to Use Tight Tolerances (±1%)

- Mass balance errors (should be < 0.001%)
- Conservation laws (water, mass)
- Known analytical solutions

### When to Use Loose Tolerances (±10%)

- Absolute mass values (affected by inputs)
- Storage distribution (small variations OK)
- Runtime (depends on system)

### When to Use Very Loose Tolerances (±20%)

- Edge case behaviors
- Extreme parameter ranges
- Performance metrics

---

## Cheat Sheet

```bash
# Quick reference commands

# 1. Establish baseline (first time only)
python3 tools/testing/comprehensive_test_suite.py --establish-baseline

# 2. Make changes in feature branch
git checkout -b feature/my-changes

# 3. Run tests and compare
python3 tools/testing/comprehensive_test_suite.py --compare-to-baseline

# 4a. If improved - update baseline
python3 tools/testing/comprehensive_test_suite.py --update-baseline

# 4b. If broken - fix code and re-test
# ... fix code ...
python3 tools/testing/comprehensive_test_suite.py --compare-to-baseline

# 5. Merge when tests pass
git checkout main && git merge feature/my-changes
```

---

## Summary

**The Protocol in One Sentence:**

> **Make changes → Run tests → Compare to baseline → If improved: update baseline; If broken: fix code → Merge when tests pass**

**Key Principles:**

1. ✓ **Always test against baseline** before merging
2. ✓ **Understand why results changed** before updating baseline
3. ✓ **Document changes** (improvements, bugs, trade-offs)
4. ✓ **Never update baseline to "make tests pass"** - fix code instead
5. ✓ **When in doubt, ask for review** before updating baseline

**This protocol ensures:**
- ✅ Quality is maintained
- ✅ Regressions are caught early
- ✅ Changes are intentional and documented
- ✅ Model behavior is traceable
- ✅ Confidence in results

---

## Next Steps

1. **Run Step 0** to establish your initial baseline
2. **Make a test change** to practice the workflow
3. **Document any deviations** from this protocol for your specific needs

**Baseline file location:** `tools/testing/baseline_results.json`
**Change documentation:** `docs/changes/`
**Bug reports:** `docs/bugs/`
