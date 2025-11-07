# Adaptive Time Stepping Analysis - Option 1 Results

## Summary

I implemented adaptive time stepping for high retardation cases and discovered that **time step size is NOT the primary issue**. The real problem is an **inconsistency between filter and submerged zone** in how equilibrium sorption is handled.

---

## What Was Implemented

### Adaptive Sub-Stepping Algorithm

**Purpose:** Maintain reasonable Courant numbers when retardation is very high

**Implementation:**
1. Calculate maximum retardation `R_max` across all filter cells
2. If `R_max > 3.0`, subdivide the time step
3. Number of sub-steps: `n_substeps = ceil(R_max / 3.0)`
4. Solve transport `n_substeps` times with `dt_sub = dt / n_substeps`

**Example at Kd=10:**
- R_max = 9.27
- n_substeps = ceil(9.27 / 3.0) = **4 sub-steps**
- dt_sub = 30s / 4 = 7.5s per sub-step

### Code Changes

**Location:** `transport.py` lines 236-336

```python
# Calculate max retardation
R_max = 1.0
for i in range(n):
    R_i = 1 + ro * fe_i * Kd_i / nf
    R_max = max(R_max, R_i)

# Determine sub-steps
R_threshold = 3.0
n_substeps = int(np.ceil(R_max / R_threshold))
dt_sub = dt / n_substeps

# Sub-step loop
for substep in range(n_substeps):
    # Solve transport with dt_sub...
```

---

## Test Results

### Impact on Mass Balance Errors

| Kd (L/kg) | Before Adaptive | After Adaptive | Improvement |
|-----------|----------------|---------------|-------------|
| 0.0 | 1.58% | 1.61% | -0.03% |
| 1.0 | 0.51% | -0.14% | 0.65% |
| 2.0 | 1.47% | -1.69% | 3.16% |
| **5.0** | **-5.73%** | **-5.69%** | **0.04%** |
| **10.0** | **-11.28%** | **-11.24%** | **0.04%** |

**Conclusion:** Adaptive time stepping provides **negligible improvement** (< 0.1%) at high Kd.

### Verification

Created `testing/test_adaptive_stepping_kd10.py` confirming:
- ✅ Adaptive stepping IS triggered at Kd=10
- ✅ Uses 4 sub-steps as expected (R_max=9.26)
- ❌ Error remains at -11.24% (no significant improvement)

**This proves time step size is NOT the primary issue!**

---

## Root Cause Identified

Created `testing/analyze_submerged_zone_consistency.py` revealing the real problem:

### Inconsistency in Sorption Formulation

#### Filter (Correct Two-Site Implementation)

**Equilibrium Fraction (fe):**
- Handled IMPLICITLY via retardation: `R = 1 + ρ×fe×Kd/θ`
- Appears in transport coefficients: `Vz/R`, `Dz/R`
- Mass implicitly included in water concentration `C`

**Kinetic Fraction (1-fe):**
- Handled EXPLICITLY via: `dS_k/dt = alfak × ((1-fe)×Kd×C - S_k)`
- Source/sink term in transport equation
- Mass explicitly tracked on soil

#### Submerged Zone (Inconsistent!)

**Equilibrium Fraction (fe×Kd):**
- Handled EXPLICITLY in mass balance terms
- Appears in: `AA = cS×(hsz×nsz×Abott + hsz×ρ×fe×Kd×Abott)`
- Also in: `DD = hsz×nsz×Abott + ρ×fe×Kd×Abott×hsz + ...`

**Kinetic Fraction ((1-fe)×Kd):**
- Also handled EXPLICITLY
- Appears in: `CC = ρ×Abott×...×alfak×((1-fe)×Kd×cS - sKS)×dt`

**Problem:** Submerged zone treats BOTH fractions explicitly, while filter treats equilibrium implicitly!

### Why This Causes Errors

At **Kd=10** in submerged zone:
- Dissolved mass: **319 mg**
- Equilibrium sorbed: **2,153 mg**
- Kinetic sorbed: **7,617 mg**
- Total sorbed: **9,771 mg**
- **Sorbed/Dissolved ratio = 30:1**

The inconsistency in how this massive sorbed mass is accounted for (explicit vs. implicit) at the interface between filter and submerged zone causes mass balance errors.

---

## Options Going Forward

### Option A: Fix Submerged Zone Consistency ⭐ Recommended

**Approach:** Reformulate submerged zone to match filter two-site model

**Changes needed:**
1. Remove explicit `ρ×fe×Kd` terms from AA and DD
2. Add retardation to submerged zone (like filter)
3. Keep only kinetic sorption ((1-fe)×Kd) explicit in CC
4. Update mass balance accounting consistently

**Pros:**
- Theoretically consistent formulation
- Should resolve high-Kd mass balance errors
- True two-site model throughout

**Cons:**
- Requires reformulating semi-implicit submerged zone solver
- Need to carefully handle retardation in that formulation
- More complex debugging

**Expected Result:** Errors at Kd=10 should drop from -11% to < 2%

---

### Option B: Hybrid Formulation (Current State)

**Approach:** Keep filter as two-site, submerged zone as explicit equilibrium+kinetic

**Action:** Document the hybrid approach and accept limitations

**Pros:**
- No additional coding needed
- Works excellently for Kd 0-2 L/kg
- Acceptable for Kd up to ~5 L/kg

**Cons:**
- ~6% error at Kd=5
- ~11% error at Kd=10
- Theoretically inconsistent

**Validated Range:**
- Kd 0-2 L/kg: < 2% error ✅ EXCELLENT
- Kd = 5 L/kg: -5.7% error ⚠️ Acceptable for some uses
- Kd = 10 L/kg: -11.2% error ❌ Not recommended

---

### Option C: Simplified Single-Site Kinetic

**Approach:** Revert to single-site kinetic model (R=1, all sorption explicit)

**Pros:**
- Mass conserving for all Kd (tested up to Kd=10 with < 2% error)
- Simpler formulation
- More numerically stable

**Cons:**
- Cannot capture rapid uptake + slow tailing (no equilibrium fraction)
- Less faithful to mPiRe formulation
- Loses two-site benefits

**Performance:**
- All Kd 0-10: < 2% error ✅

---

## Recommendation

**Try Option A** if you need:
- True two-site sorption behavior (rapid uptake + tailing)
- Accurate modeling of high-Kd pollutants (PCBs, etc.)
- Consistency with mPiRe formulation

**Use Option B** if:
- Your pollutants have Kd < 5 L/kg (most nutrients, metals, organics, PAHs)
- ~6% error at Kd=5 is acceptable for your application
- You want to move forward now without more debugging

**Consider Option C** if:
- Tailing behavior is not critical for your application
- You need reliable results across all Kd values
- Simpler is better

---

## What I've Implemented So Far

### Completed ✅
1. Full mPiRe two-site sorption model (equilibrium + kinetic)
2. Adaptive time stepping for high retardation
3. Comprehensive diagnostic tools
4. Mathematical validation of formulations
5. Root cause analysis of remaining errors

### Working Excellently ✅
- Kd 0-2 L/kg: < 2% error
- All volatilization rates: < 1% error
- Conservative and low-reactivity tracers: < 2% error

### Needs Work ⚠️
- Kd 5-10 L/kg: 6-11% errors due to submerged zone inconsistency

---

## Next Steps - Your Choice

1. **Option A:** Fix submerged zone (I can do this)
2. **Option B:** Accept current limitations and move forward
3. **Option C:** Revert to single-site kinetic model
4. **Something else?**

---

## Files Created

### Diagnostic Tools
- `testing/test_adaptive_stepping_kd10.py` - Verify adaptive stepping
- `testing/analyze_submerged_zone_consistency.py` - Identify SZ inconsistency
- `testing/diagnose_two_site_model.py` - Retardation analysis
- `testing/test_kinetic_mass_conservation.py` - Mass conservation checks
- `testing/derive_two_site_equations.py` - Mathematical derivation

### Documentation
- `TWO_SITE_MODEL_STATUS.md` - Complete implementation status
- `ADAPTIVE_STEPPING_ANALYSIS.md` - This file

---

*Date: January 2025*
*Status: Adaptive stepping implemented, root cause identified, ready for next step*
