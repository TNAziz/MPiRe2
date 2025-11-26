# Mass Balance Diagnostic Findings Summary

## Test Results

| Test | Kd (L/kg) | HalfBio (h) | Kvol (m/s) | Mass Balance Error | Comment |
|------|-----------|-------------|------------|-------------------|---------|
| **Baseline** | 0.827 | 5.0 | 4×10⁻¹⁰ | **-0.03%** | ✅ Excellent |
| **No Sorption** | 0.0 | 5.0 | 4×10⁻¹⁰ | **+1.58%** | ✅ Good |
| **Conservative + High Kd** | 50.0 | 0.0 | 0.0 | **-134.27%** | ❌ CATASTROPHIC |
| **High Kd + Reactions** | 50.0 | 5.0 | 4×10⁻¹⁰ | **-134.41%** | ❌ CATASTROPHIC |

## Key Findings

###  1. **The Error is NOT from Biodegradation**

Comparing tests 3 and 4:
- Conservative tracer (no reactions): -134.27% error
- With biodegradation: -134.41% error
- **Difference**: Only 0.14%

**Conclusion**: Biodegradation tracking is correct. The massive error occurs even without any reactions.

### 2. **The Error is CAUSED by High Sorption (Kd)**

- Kd = 0.827 L/kg → -0.03% error ✅
- Kd = 0.0 L/kg → +1.58% error ✅
- Kd = 50.0 L/kg → -134% error ❌

**The error scales dramatically with Kd!**

### 3. **Mass is Being "Created" in Sorbed Phase**

For the Kd=50 case:
```
Total Input:  1,616 mg
Total Stored: 2,635 mg  ← 1,000 mg more than input!
```

**This is physically impossible** - you can't store more mass than you put in.

### 4. **Theoretical Equilibrium Analysis**

With Kd=50 and final effluent concentration C=0.023 mg/L:
- Equilibrium sorbed concentration: S_eq = (1-fe) × Kd × C = 0.895 mg/kg
- Total filter soil mass: 9,771 kg
- **Potential sorbed mass at full equilibrium: 8,744 mg**

This is **5.4 times the total input mass!**

### 5. **The Filter is a Mass Sink with High Kd**

The issue: With high Kd, the filter has enormous capacity to sorb pollutants. If the kinetic sorption model doesn't properly conserve mass during the sorption process, it can "create" mass.

## Root Cause Analysis

### Hypothesis: Sorption Mass Balance Error

The sorption kinetic equation updates sorbed concentration:
```python
sk[i] = skp[i] + dt * alfak * (S_eq - sk[i])
```

Where `S_eq = (1-fe) * Kd * cf[i]`

Meanwhile, the dissolved concentration is reduced in the Crank-Nicolson scheme:
```python
d[i] -= (A_i / R + Bio * cf[i]) * dt * (1/R)
```

Where:
- `A_i = alfak * ro * (sek_i - skp[i]) / (s[t] * nf)`
- `R = 1 + ro*fe*Kd/nf` (retardation factor)

### The Problem

**Mass leaving dissolved phase:**
```
dM_dissolved = A_i * dt/R * V_water * 1000
             = [alfak * ro * (S_eq - sk) / (s*nf)] * dt/R * (s*nf*dz*Abott) * 1000
             = alfak * ro * (S_eq - sk) * dt/R * dz * Abott * 1000
```

**Mass entering sorbed phase:**
```
dM_sorbed = dsk * M_soil
          = alfak * (S_eq - sk) * dt * (ro * 1000 * dz * Abott)
          = alfak * ro * 1000 * (S_eq - sk) * dt * dz * Abott
```

**These are NOT equal!**

The sorbed phase gains R times more mass than the dissolved phase loses!

For Kd=50, R ≈ 170, so:
- Dissolved loses: X/170 mg
- Sorbed gains: X mg
- **Net "creation"**: X - X/170 ≈ X mg

This accumulates over many time steps and many cells, creating the massive error.

## Why Baseline Works

With Kd=0.827:
- R = 1 + (1500 kg/m³ × 0.22 × 0.827 L/kg) / 0.4 = 1.68
- Error factor: R ≈ 1.68 (small)

With Kd=50:
- R = 1 + (1500 × 0.22 × 50) / 0.4 = 412
- Error factor: R ≈ 412 (huge!)

## The Fix

The issue is that the retardation factor R is being applied incorrectly to the sorption term in the concentration equation.

### Current Code (WRONG):
```python
A_i = 1 / (s[t] * nf) * Aprim_i
d[i] -= (A_i / R + Bio * cf[i]) * dt * (1/R)
```

This applies R to BOTH the sorption term (A_i) AND the overall equation.

### Corrected Code:
```python
A_i = 1 / (s[t] * nf) * Aprim_i
d[i] -= A_i * dt  # Sorption WITHOUT retardation division
d[i] -= Bio * cf[i] * dt / R  # Biodegradation WITH retardation
```

### Rationale

The sorption term `A_i` already accounts for the mass transfer between dissolved and sorbed phases. It should directly reduce the dissolved concentration without being divided by R again.

The biodegradation term DOES need R because degradation acts on both dissolved and sorbed phases (through equilibrium).

## Validation Plan

After implementing the fix:

1. ✅ Test with Kd=0 (should still work)
2. ✅ Test with baseline Kd=0.827 (should improve)
3. ✅ Test with Kd=50 conservative tracer (should fix the -134% error)
4. ✅ Test with Kd=50 with reactions (should also fix)
5. ✅ Run full parameter sweep to verify all Kd values

## Expected Outcomes

| Test | Current Error | Expected After Fix |
|------|--------------|-------------------|
| Kd=0 | +1.58% | +1.58% (unchanged) |
| Kd=0.827 | -0.03% | <0.1% (improved) |
| Kd=50 conservative | -134% | <2% (fixed!) |
| Kd=50 with reactions | -134% | <2% (fixed!) |

## References

- MASS_BALANCE_REVIEW.md - Initial analysis
- transport.py:266-272 - Sorption implementation
- Testing results above
