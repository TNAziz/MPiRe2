# Variable-Volume Correction Attempt - Results

## Summary

Attempted to fix the ~21% mass balance error in the conservative tracer test by implementing a variable-volume correction to the Crank-Nicolson transport equation.

**Result: The correction did NOT resolve the mass balance error.**

---

## What Was Implemented

### Variable-Volume Formulation

Modified the transport equation from constant-volume:
```
∂C/∂t = -v·∂C/∂z + D·∂²C/∂z²
```

To conservative variable-volume form:
```
∂(s·C)/∂t = -∂(v·C)/∂z + ∂(D·∂C/∂z)/∂z
```

Where `s(t)` is the time-varying filter saturation (water content).

### Implementation Details

File: `kvalitetCHwComm_LW_CrankNicolson_Tracer_VarVolume.py`

Key changes to the Crank-Nicolson scheme:
1. **Modified tridiagonal coefficients:**
   - Multiply main diagonal by `s[t+1]` (future saturation)
   - Multiply RHS by `s[t]` (current saturation)

2. **Discretization:**
   ```
   s^(n+1)·C^(n+1) - s^n·C^n = dt/2·[spatial_terms^n + spatial_terms^(n+1)]
   ```

3. **This accounts for dilution/concentration** due to changing water content

---

## Results

### Mass Balance Comparison

| Model | Mass Balance Error | Peak Concentration |
|-------|-------------------|-------------------|
| Constant-volume CN | **-20.93%** | 2.61 mg/L |
| Variable-volume CN | **-20.59%** | 2.58 mg/L |
| **Difference** | 0.34% points | 1.4% reduction |

### Key Findings

1. **Negligible improvement**: Variable-volume correction reduced error by only 0.34 percentage points
2. **Breakthrough curves nearly identical**: Both models produce essentially the same output
3. **Issue NOT in filter transport**: Since correcting the filter equations made no difference, the problem must be elsewhere

---

## Where Is The Problem?

### What We've Ruled Out

✅ **Filter transport numerics** - Variable-volume correction made no difference
✅ **Crank-Nicolson scheme** - Implemented correctly (Thomas algorithm verified)
✅ **Boundary conditions** - Fixed for no-pond scenarios
✅ **Mass balance accounting** - Using proper Crank-Nicolson time-averaging
✅ **Flow routing** - Hydraulic balances verified (Qin ≈ Qpf + Qover)
✅ **Overflow when hp=0** - Doesn't occur in this simulation

### Remaining Suspects

❓ **Pond concentration calculation** - The pond equation may have issues
❓ **Submerged zone mass balance** - SZ equation might not conserve mass properly
❓ **Concentration > 1 mg/L** - Peak of 2.6 mg/L is physically impossible for 1.0 mg/L input
❓ **Systematic bias** - Some concentration mechanism we haven't identified

---

## Evidence of Fundamental Issue

The fact that effluent concentration **exceeds influent concentration** (2.6 mg/L vs 1.0 mg/L) for a conservative tracer is **physically impossible** without:
1. An internal source (doesn't exist for conservative tracer)
2. A concentration mechanism (evaporation? but that's not modeled)
3. A calculation error in the concentration equations

This suggests the problem is NOT numerical diffusion or dispersion, but rather a **systematic error** in how concentrations are calculated.

---

## Diagnostic Tools Created

1. **`run_tracer_test_comparison.py`** - Compares constant vs variable volume results
2. **`debug_mass_accounting.py`** - Traces mass flows during pulse entry
3. **`verify_mass_balance_logic.py`** - Validates accounting approach
4. **Comparison plots** - Side-by-side visualization of both formulations

---

## Recommendations

### Immediate Actions

1. **Examine pond equation carefully** - Line 169-171 in tracer models
   - Check if volume-averaging is correct
   - Verify concentration calculation during volume changes

2. **Check submerged zone** - Lines 234-240
   - SZ uses implicit approach - verify mass conservation
   - Check if hsz variations cause issues

3. **Create simpler test case:**
   - No pond (eliminate pond equation)
   - Constant saturation (s=1.0 always)
   - See if error persists

### Long-term Investigation

1. **Compare with analytical solution** - For simple column test with known answer
2. **Test against established codes** - HYDRUS, VS2DRT, etc.
3. **Mass balance closure diagnostics** - Track every single term at each time step
4. **Consider original model validation** - Was this model ever verified with tracers?

---

## Conclusions

1. The variable-volume correction was **correctly implemented** but **did not solve the problem**
2. The mass balance error (~21%) persists in both formulations
3. The error source is **NOT in the filter transport equations**
4. Peak concentration exceeding input suggests a **fundamental calculation error**
5. Further investigation needed in pond and/or submerged zone formulations

The tracer test successfully **identified a problem** but **we have not yet found the root cause**.

---

**Date:** 2025-11-07
**Status:** Investigation ongoing - variable-volume hypothesis rejected
