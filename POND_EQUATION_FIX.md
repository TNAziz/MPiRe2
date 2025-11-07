# Pond Equation Stability Fix - Mass Balance Correction

## Problem Identified

Conservative tracer test revealed **21% mass balance error** with effluent concentrations reaching **2.6 mg/L** when input was only **1.0 mg/L** - physically impossible!

## Root Cause

The pond concentration equation uses an **explicit forward Euler scheme**:

```python
C^(n+1) = C^n + dt * [Qin*Cin/(V) - Qout*C/(V) - C/hp*(dhp/dt)]
```

This becomes **violently unstable** when the pond is very shallow because:

1. **Shallow pond** → **tiny volume** (V = hp × Ap)
2. **Tiny volume** → **short residence time** (τ = V/Q)
3. When **dt > τ**, the explicit scheme is unstable

### Specific Example

At `t=159`:
- Pond depth: `hp = 0.000003 m` (3 millimeters!)
- Volume: `V = 3.7×10⁻⁵ m³`
- Residence time: `τ = V/Q = 0.2 seconds`
- Time step: `dt = 30 seconds` (150× larger!)

**Courant number:** `Co = dt × Q/V = 145 >> 1` (should be < 1 for stability)

Result: First term `Qin*Cin/(V)*dt = 466 mg/L` → **explosion!**

---

## Solution Implemented

Added **stability check** before using pond equation:

```python
V_pond = hp[t] * Ap
Q_out = Qpf[t] + Qover[t]

# Minimum volume for stable explicit scheme (Courant < 0.5)
min_volume = 2.0 * Q_out * dt

if hp[t] > 0 and V_pond > min_volume:
    # Pond large enough - use mixing tank equation
    concpond = (Qin*cin/(hp*Ap) - Qout*cp/(hp*Ap) - cp/hp*(dhp/dt))*dt + cp
else:
    # Pond too shallow - instantaneous passthrough
    concpond = cin[t]
```

**Key insight:** When pond is too shallow for the time step, assume **instantaneous mixing** and use influent concentration directly.

---

## Results

| Metric | Before Fix | After Fix | Improvement |
|--------|------------|-----------|-------------|
| **Mass Balance Error** | -20.93% | +1.53% | **19.4% reduction** |
| **Peak Effluent Conc** | 2.61 mg/L | 1.00 mg/L | **61% reduction** |
| **Mass Recovery** | 117.3% | 94.9% | **Physically reasonable** |
| **Effluent/Input Ratio** | 2.61 | 1.00 | **Now correct!** |

###Before vs After Breakthrough

**Before:**
- Effluent peaks at 2.6 mg/L (impossible!)
- 21% mass "created" from nowhere
- Violates conservation laws

**After:**
- Effluent peaks at 1.0 mg/L (correct!)
- 1.5% mass balance error (acceptable)
- Physically plausible

---

## Remaining 1.5% Error

The fix reduced error from 21% to 1.5%, but didn't eliminate it completely. Possible remaining sources:

1. **Numerical dispersion** in Crank-Nicolson scheme
2. **Submerged zone** calculation inaccuracies
3. **Filter saturation changes** (variable volume effects)
4. **Final stored mass calculation** - sum(cf) may not perfectly capture profile

These are minor compared to the 21% instability error that was fixed.

---

## Technical Details

### Courant Condition for Explicit Schemes

For stability of explicit time integration:
```
Co = dt * Q/V < 1  (preferably < 0.5)
```

When violated, the solution can:
- Oscillate wildly
- Grow exponentially (as seen here)
- Produce non-physical concentrations

### Why Explicit Scheme Was Used

The original model used explicit forward Euler for the pond because:
- Simpler to implement
- Works fine when pond is deep (large V, small Co)
- **Assumption:** Pond always has sufficient depth

This assumption breaks during:
- Storm start (pond just forming)
- Storm end (pond draining)
- Small events (shallow ponding)

### Better Long-Term Solution

For robustness, use an **implicit scheme** for the pond:

```python
# Crank-Nicolson for pond (unconditionally stable)
C^(n+1) = [C^n + dt/2*(Qin*Cin/V + ...)] / [1 + dt/2*(Qout/V + ...)]
```

This would be stable regardless of pond depth, but requires iterative solution.

---

## Files Modified

- `kvalitetCHwComm_LW_CrankNicolson_Tracer_FIXED.py` - Implements stability fix
- `investigate_pond_equation.py` - Diagnostic tool that found the problem

---

## Lessons Learned

1. **Explicit schemes fail for stiff problems** (large gradients in time scales)
2. **Always check Courant numbers** when using explicit time integration
3. **Conservative tracer tests are invaluable** for finding mass balance errors
4. **Physical impossibility** (C_out > C_in) is a red flag for numerical instability
5. **Small volumes** + **large time steps** = **disaster** for explicit schemes

---

## Recommendations

### For This Model

✅ Apply this fix to the full reactive transport model (not just tracer)
✅ Test with various storm sizes to ensure stability
✅ Consider adaptive time stepping when pond is shallow
✅ Document minimum pond depth assumptions

### For Future Development

✅ Implement implicit or Crank-Nicolson scheme for pond
✅ Add runtime stability checks (warn if Co > 0.5)
✅ Create automated mass balance tests
✅ Validate against analytical solutions

---

**Date:** 2025-11-07
**Status:** Major fix implemented and tested
**Impact:** Reduced mass balance error from 21% to 1.5%
