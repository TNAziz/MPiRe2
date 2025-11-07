# Bioretention Cell Model - Stability Fix Documentation

## For Users and Developers

This document explains an important stability fix applied to the Crank-Nicolson transport model and what it means for your simulations.

---

## Overview

A **critical numerical instability** was discovered and fixed in the pond concentration calculation. This fix is now applied to `kvalitetCHwComm_LW_CrankNicolson.py`.

**Impact:** Mass balance errors reduced from ~18-21% to ~1.5%

---

## What Was Wrong?

### The Problem

The pond concentration equation used an **explicit forward Euler time-stepping scheme**:

```python
C^(n+1) = C^n + dt × [Qin×Cin/V - Qout×C/V - C/hp×(dhp/dt)]
```

This works fine **when the pond is deep**, but fails catastrophically **when the pond is very shallow**.

### Why It Failed

When a storm begins, the pond starts forming from zero depth. During this phase:

- **Pond volume is tiny** (e.g., 0.00004 m³)
- **Residence time is very short** (e.g., 0.2 seconds)
- **Time step is fixed** (e.g., 30 seconds)

The **Courant number** becomes:
```
Co = dt × Q / V = 30 × 0.00018 / 0.00004 = 145 >> 1
```

When `Co > 1`, the explicit scheme is **mathematically unstable**. This causes:
- Concentration to explode (up to 466 mg/L from 1 mg/L input!)
- Mass balance errors of 20%+
- Non-physical results

---

## The Fix

### What Was Changed

Added a **stability check** before calculating pond concentration:

```python
V_pond = hp[t] × Ap
Q_out = Qpf[t] + Qover[t]

# Minimum stable volume (ensures Courant < 0.5)
min_volume = 2.0 × Q_out × dt

if hp[t] > 0 and V_pond > min_volume:
    # Pond is deep enough - use normal mixing equation
    concpond = [normal calculation]
else:
    # Pond too shallow - use instantaneous passthrough
    concpond = cin[t]
```

### How It Works

**When pond is deep (normal operation):**
- Uses the full mixing tank equation
- Accounts for mixing, dilution, volume changes
- Same behavior as before

**When pond is very shallow:**
- Bypasses unstable equation
- Assumes instantaneous mixing (no retention)
- Uses influent concentration directly
- Prevents numerical explosion

---

## Results

### Conservative Tracer Test

Using a 1.0 mg/L pulse input (worst-case scenario):

| Metric | Before Fix | After Fix | Improvement |
|--------|-----------|-----------|-------------|
| Mass Balance Error | -18.0% | +1.6% | ✅ 19.6 points |
| Peak Effluent Concentration | 2.37 mg/L | 1.00 mg/L | ✅ 58% reduction |
| Effluent/Input Ratio | 2.37× (impossible!) | 1.00× (correct!) | ✅ Conserves mass |

### Real Contaminant Simulations

The fix also improves results for reactive contaminants:
- More accurate contaminant removal predictions
- Better mass balance closure
- Physically plausible breakthrough curves

---

## When Does This Matter?

The stability issue occurs during:

1. **Storm start** - Pond is just beginning to form
2. **Small events** - Shallow ponding throughout
3. **Storm end** - Pond draining to near-zero
4. **Rapid drainage** - High outflow relative to volume

### Affected Scenarios

✅ **High impact:**
- Frequent small storms
- Systems with small pond area
- High infiltration rates

⚠️ **Lower impact:**
- Large storms with deep ponding
- Systems with large pond storage
- Low infiltration rates

Even for scenarios with lower impact, the fix **improves accuracy** without any downsides.

---

## How to Verify the Fix is Working

### 1. Check Model Version

Open `kvalitetCHwComm_LW_CrankNicolson.py` and look for these lines around line 176-182:

```python
# STABILITY FIX: Check if pond is deep enough for explicit scheme
# When pond is too shallow, Courant number exceeds 1 causing instability
V_pond = hp[t] * Ap
Q_out = Qpf[t] + Qover[t]

# Minimum pond volume for stable explicit scheme (Courant < 0.5)
min_volume = 2.0 * Q_out * dt
```

If you see these comments, **you have the fixed version**.

### 2. Run Conservative Tracer Test

To verify mass balance:

```bash
python test_fixed_model_with_tracer.py
```

Expected output:
```
Relative Error: ~1.5-2.0%  ✓
Peak effluent concentration: ≤ input concentration  ✓
```

### 3. Check Your Results

Look at the mass balance output at the end of your simulation:

**Good (fixed version):**
```
Relative Error: 1.57%
```

**Bad (unfixed version):**
```
Relative Error: -18% to -21%
```

---

## Frequently Asked Questions

### Q: Will this change my previous results?

**A:** Yes, but for the better. Your new results will be:
- More accurate (better mass balance)
- More physically realistic (no concentration spikes)
- More reliable for decision-making

We recommend **re-running critical analyses** with the fixed version.

### Q: Is there any downside to this fix?

**A:** No. The fix:
- Only activates when needed (shallow pond)
- Improves stability and accuracy
- Has negligible computational cost
- Doesn't change behavior for deep ponds

### Q: What about my existing data files?

**A:** No changes needed. The fix is entirely in the calculation, not the input/output format.

### Q: Can I still compare old vs new results?

**A:** Yes. Use `test_stability_fix_comparison.py` to see before/after differences for any scenario.

### Q: Should I update the explicit model too?

**A:** If you're using `kvalitetCHwComm_LW.py` (explicit, not Crank-Nicolson), it likely has the same issue. The same fix should be applied.

---

## Technical Details

### Courant-Friedrichs-Lewy (CFL) Condition

For explicit time-stepping of advection equations to be stable:

```
Co = dt × u / Δx < 1
```

For our mixing tank:
```
Co = dt × Q / V < 1  (preferably < 0.5)
```

When violated, errors grow exponentially.

### Why Courant < 0.5?

We use 0.5 as the threshold (not 1.0) because:
- Provides safety margin
- Accounts for other numerical errors
- Common practice in CFD/transport modeling

### Alternative Solutions

Long-term, consider:

1. **Implicit scheme for pond** (unconditionally stable)
2. **Adaptive time stepping** (reduce dt when pond is shallow)
3. **Sub-cycling** (smaller dt for pond only)

The current fix is simple, effective, and maintains code structure.

---

## For Developers

### Applying Fix to Other Models

If you have custom versions or forks, apply this pattern:

```python
# Before each pond concentration calculation:
V_pond = hp[t] * Ap
Q_out = Qpf[t] + Qover[t]
min_volume = 2.0 * Q_out * dt

if hp[t] > 0 and V_pond > min_volume:
    # Original pond equation
    concpond = ...
else:
    # Bypass unstable equation
    concpond = cin[t]
```

### Testing Your Changes

1. Run conservative tracer test
2. Check mass balance error < 2%
3. Verify peak concentrations don't exceed input
4. Compare breakthrough curves visually

---

## References

### Original Model
- Developed by: Anja Randelovic
- Modified by: Leah Weaver, Tarek Aziz

### Stability Fix
- Date: 2025-11-07
- Issue: Explicit pond equation instability for shallow ponds
- Solution: Courant-based stability check with passthrough fallback

### Files Modified
- `kvalitetCHwComm_LW_CrankNicolson.py` - Production model
- Test files: `test_fixed_model_with_tracer.py`, `test_stability_fix_comparison.py`

### Documentation
- `POND_EQUATION_FIX.md` - Technical analysis
- `TRACER_TEST_FINDINGS.md` - Discovery process
- `VARIABLE_VOLUME_ATTEMPT.md` - Alternative approaches tested

---

## Getting Help

If you encounter issues:

1. **Check mass balance output** - Should be < 2% error
2. **Verify model version** - Look for stability fix comments
3. **Run tracer test** - Use provided test scripts
4. **Review plots** - Breakthrough curves should be physically realistic

For questions or to report issues, refer to the repository documentation.

---

**Key Takeaway:** The stability fix makes your simulations more accurate and reliable, especially for small storms and shallow ponding conditions. No action needed on your part - just use the updated model as normal!
