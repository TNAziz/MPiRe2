# Mass Balance Calculation Review - transport.py

**Date**: 2025-11-18
**Issue**: High Kd values (>8 L/kg) produce large negative mass balance errors (-18% to -134%)

## Overview

This document reviews the mass balance calculation in `transport.py` to verify all mass pathways are properly accounted for.

---

## Mass Balance Equation

The fundamental equation is:

```
Initial Mass + Mass In = Mass Out + Mass Stored + Mass Removed + Error
```

Rearranged:
```
Error = (Initial + In) - (Out + Stored + Removed)
```

Implemented on **line 357**:
```python
mass_balance_error = (total_initial_mass + total_mass_in) -
                     (total_mass_out + final_total_mass_stored + total_mass_reacted)
```

✅ **Equation structure is correct**

---

## Detailed Pathway Analysis

### 1. MASS IN ✅

**Initial Mass** (lines 168-174):
```python
mass_initial_pond = cBack * (hp[0] * Ap) * 1000.0
mass_initial_filter_water = cBack * (s_initial * nf * Df * Abott) * 1000.0
mass_initial_filter_soil = skBack * (ro * 1000.0) * (Df * Abott)
mass_initial_sz_water = cBack * (nsz * hsz[0] * Abott) * 1000.0
mass_initial_sz_soil = skBack * (ro * 1000.0) * (hsz[0] * Abott)
```
✅ Accounts for all compartments (pond, filter water, filter soil, SZ water, SZ soil)

**Influent Mass** (line 219):
```python
total_mass_in += Qin[t] * cin[t] * dt * 1000.0
```
✅ Correctly accumulates influent mass

---

### 2. MASS OUT ✅

**Line 220-223**:
```python
total_mass_out_pipe += Qpipe[t] * cS[t] * dt * 1000.0        # Pipe outflow
total_mass_out_overflow += Qover[t] * cp[t] * dt * 1000.0    # Overflow
total_mass_out_infp += Qinfp[t] * cp[t] * dt * 1000.0        # Pond infiltration
total_mass_out_infsz += Qinfsz[t] * cS[t] * dt * 1000.0      # SZ infiltration
```

✅ All outflow pathways accounted for:
- Pipe (from SZ)
- Overflow weir (from pond)
- Pond infiltration (from pond)
- SZ infiltration (from SZ)

---

### 3. MASS STORED (FINAL) ⚠️

**Pond** (line 338):
```python
mass_stored_pond = cp[-1] * final_pond_volume_m3 * 1000.0
```
✅ Correct

**Filter Water** (lines 340-341):
```python
final_filter_water_volume_m3 = s[-1] * nf * dz * Abott
mass_stored_filter_water = np.sum(cf) * final_filter_water_volume_m3 * 1000.0
```

**⚠️ POTENTIAL ISSUE**: This multiplies the SUM of all n concentrations by the volume of ONE cell.

**Expected calculation**:
- Each cell i has concentration `cf[i]` and volume `s[-1] * nf * dz * Abott`
- Total mass = Σ(cf[i] * cell_volume) = np.sum(cf) * dz * nf * s[-1] * Abott * 1000.0

**Current calculation**:
- Uses `dz` in `final_filter_water_volume_m3`
- Result: np.sum(cf) * dz * nf * s[-1] * Abott * 1000.0

✅ **Actually correct!** (same result)

**Filter Soil (Sorbed)** (line 343):
```python
mass_stored_filter_soil = np.sum(skp) * (ro * 1000.0) * (dz * Abott)
```

Expected: Σ(skp[i] * ro * dz * Abott * 1000.0) for i in range(n)
Current: np.sum(skp) * ro * dz * Abott * 1000.0
✅ Correct

**Submerged Zone Water** (line 346):
```python
mass_stored_sz_water = cS[-1] * final_sz_volume_m3 * 1000.0
```
✅ Correct

**Submerged Zone Soil (Sorbed)** (line 348):
```python
mass_stored_sz_soil = sKS[-1] * (ro * 1000.0) * (hsz[-1] * Abott)
```
✅ Correct

---

### 4. MASS REMOVED ⚠️

**Volatilization** (lines 196-212):
```python
mass_pond_before_vol = concpond * hp[t] * Ap * 1000.0
# Apply volatilization
concpond = concpond * np.exp(-Kvol*vreme)
mass_pond_after_vol = concpond * hp[t] * Ap * 1000.0
mass_volatilized_this_step = mass_pond_before_vol - mass_pond_after_vol
total_mass_volatilized += mass_volatilized_this_step
```
✅ Correctly tracks mass lost via volatilization

**Biodegradation in Filter** (lines 226-229):
```python
for i in range(n):
    Bio = Bio1 if i <= 1 else Bio2
    mass_lost_in_cell = Bio * cf[i] * dt * (s[t] * nf * dz * Abott) * 1000.0
    total_mass_biodegraded += mass_lost_in_cell
```

**🔴 CRITICAL ISSUE IDENTIFIED**:

This calculation uses `cf[i]`, which is the concentration **before** the Crank-Nicolson update. However, the transport equation with retardation is:

```
R * ∂C/∂t = ... - λ * C
```

Where R = 1 + ρ*Kd/θ is the retardation factor.

This means: `∂C/∂t = -λ * C / R`

**But the actual mass removed from the system is**:
```
dm/dt = -λ * C * V_water
```

Because biodegradation acts on dissolved molecules, and when they degrade, sorbed molecules desorb to maintain equilibrium.

**The current code tracks mass as**:
```python
mass_lost = Bio * cf[i] * dt * V_water
```

This is **correct** for tracking system-level mass removal.

**However**, the concentration update in the Crank-Nicolson scheme (line 272) uses:
```python
d[i] -= (A_i / R + Bio * cf[i]) * dt * (1/R)
```

This applies `Bio * cf[i] / R` to reduce the concentration.

**Question**: Is `cf[i]` the value before or after the implicit solve?

Looking at line 286: `cf = c_new`, so `cf` gets updated after each time step.

At line 228, `cf[i]` is the concentration from the **previous** time step (before the current update).

**⚠️ POTENTIAL INCONSISTENCY**:
- Concentration is reduced by `Bio * cf[i] * dt / R`
- Mass tracker assumes removal of `Bio * cf[i] * dt * V_water`

For high Kd (high R), this creates a mismatch!

**Example with Kd = 50 L/kg**:
- R ≈ 170 (typical values)
- Concentration changes by: `ΔC = -Bio * cf[i] * dt / 170`
- Mass changes by: `ΔM = -Bio * cf[i] * dt * V * 1000` (in tracking)
- But concentration-based mass change would be: `ΔM = -Bio * cf[i] * dt / 170 * V * 1000`

**This means the mass tracker is overcounting biodegradation by a factor of R!**

Wait, let me reconsider...

Actually, for biodegradation, the **total** mass removed from the system is:
```
dm_total/dt = -λ * C * V_water
```

Where C is dissolved concentration. This is because:
1. Dissolved molecules degrade at rate λ*C*V_water
2. Sorbed molecules desorb to replace them
3. Net system loss is λ*C*V_water

So line 228 is **correct**.

But then where does the error come from?

---

**Biodegradation in Submerged Zone** (line 232):
```python
total_mass_biodegraded += 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0
```

**❓ QUESTION**: Why the 0.5 factor?

Looking at the SZ equation (line 293):
```python
BB = ... - 0.5*Bio*cS[t]*hsz[t]*nsz*Abott*dt
```

The 0.5 appears in the SZ implicit scheme, likely representing averaging between time steps.

**⚠️ POTENTIAL ISSUE**: If the SZ equation uses implicit averaging (0.5 factor), the mass tracker should also use 0.5. This appears consistent.

However, the SZ equation also doesn't include a retardation factor for biodegradation!

**Line 295**:
```python
DD = ... + 0.5*Bio*hsz[t+1]*nsz*Abott*dt
```

No `/R` factor here either.

---

## Summary of Findings

### ✅ Correctly Implemented:
1. All inflow pathways tracked
2. All outflow pathways tracked (pipe, overflow, pond infiltration, SZ infiltration)
3. Initial mass in all compartments (pond, filter water/soil, SZ water/soil)
4. Final mass in all compartments
5. Volatilization mass tracking
6. Mass balance equation structure

### 🔴 Critical Issues Identified:

#### **Issue 1: Retardation Factor Inconsistency**

The biodegradation mass tracking does **NOT** appear to account for the retardation factor properly.

**Theory**:
- With retardation, dissolved concentration changes as: `∂C/∂t = -λ*C/R`
- But total mass removed from system is: `dm/dt = -λ*C*V_water` (not divided by R)
- This is because sorbed molecules desorb when dissolved molecules degrade

**Code**:
- Concentration update (line 272): Uses `Bio * cf[i] / R` ✅ Correct
- Mass tracking (line 228): Uses `Bio * cf[i] * V` ✅ **Should be correct**

**But**: Are we double-counting? The concentration reduction already accounts for biodegradation. Then we're tracking it separately in mass balance.

Let me verify the logic:
1. Crank-Nicolson solver reduces `cf[i]` by biodegradation and sorption
2. Mass tracker separately calculates biodegraded mass
3. Mass balance uses: Out + Stored + **Biodegraded**

**Wait! The stored mass includes sorbed mass!**

When a molecule biodegrades:
- It leaves the dissolved pool
- Sorbed molecules desorb to replace it
- Those desorbed molecules then also biodegrade
- Net result: Total mass decreases

So the mass balance should be:
```
Initial + In = Out + Stored_final + Biodegraded
```

Where `Stored_final` includes the sorbed mass at the final time.

But during the simulation, as biodegradation occurs:
- Total mass = Dissolved + Sorbed
- Both decrease due to biodegradation

The tracking on line 228 calculates the rate based on dissolved concentration:
```python
mass_lost = Bio * cf[i] * dt * V_water
```

But this is the rate at which **dissolved** mass is lost to biodegradation.

The sorbed mass also decreases! At equilibrium: `S = Kd * C`

So when C decreases by biodegradation:
- dC/dt = -λ*C/R (concentration equation)
- dS/dt = Kd * dC/dt = -λ*Kd*C/R (sorbed concentration)

Total mass change:
```
d(Total)/dt = d(C*V_water + S*ρ*V_soil)/dt
            = V_water * dC/dt + ρ*V_soil * dS/dt
            = V_water * (-λ*C/R) + ρ*V_soil * (-λ*Kd*C/R)
            = -λ*C/R * (V_water + ρ*Kd*V_soil)
            = -λ*C/R * V_water * (1 + ρ*Kd/θ)
            = -λ*C/R * V_water * R
            = -λ*C*V_water
```

So the total mass removal rate is indeed `-λ*C*V_water`, which is what line 228 calculates!

✅ **Mass tracking is theoretically correct**

---

#### **Issue 2: Using Old Concentrations**

Line 228 uses `cf[i]`, which is the concentration from the **previous** time step.

For better accuracy, should use the **average** of old and new concentrations (consistent with Crank-Nicolson):
```python
mass_lost_in_cell = Bio * (cf[i] + c_new[i])/2 * dt * (s[t] * nf * dz * Abott) * 1000.0
```

But `c_new` is calculated after this loop (line 281), so we can't use it here.

**⚠️ This could introduce errors, especially for large time steps or high biodegradation rates**

---

#### **Issue 3: Timing of Mass Flux Calculations**

**Line 220-223**: Outflows use concentrations at time `t`:
```python
total_mass_out_pipe += Qpipe[t] * cS[t] * dt * 1000.0
```

But `cS[t]` is the concentration **before** updating to `cS[t+1]`.

For Crank-Nicolson consistency, should use average:
```python
total_mass_out_pipe += Qpipe[t] * (cS[t] + cS[t+1])/2 * dt * 1000.0
```

Currently, mass fluxes are calculated using **old** concentrations, which can cause accumulating errors.

---

#### **Issue 4: Filter Storage Volume Calculation**

**Line 340**:
```python
final_filter_water_volume_m3 = s[-1] * nf * dz * Abott
```

This is the volume of **ONE cell**, but then multiplied by `np.sum(cf)` which sums over **all cells**.

Result: `np.sum(cf) * s[-1] * nf * dz * Abott * 1000.0`

This is actually correct because:
- Cell i has concentration cf[i] and volume `s[-1] * nf * dz * Abott`
- Total mass = Σ(cf[i]) * volume_per_cell

✅ **No issue here**

---

## Recommended Fixes

### Fix 1: Use Averaged Concentrations for Mass Fluxes (High Priority)

**Problem**: Outflow masses use old concentrations (time t), not averaged.

**Solution**: Update mass flux calculations to use Crank-Nicolson averaging:

```python
# After line 297 (after cS[t+1] is calculated):
# Calculate averaged concentration for mass flux
cS_avg = (cS[t] + cS[t+1]) / 2 if len(cS) > t+1 else cS[t]
```

Then use `cS_avg` in flux calculations.

**However**, this requires restructuring the code since fluxes are calculated **before** the new concentration is computed.

**Alternative**: Move mass flux calculations to **after** concentration updates.

---

### Fix 2: Use Averaged Concentrations for Biodegradation (Medium Priority)

**Problem**: Biodegradation uses cf[i] from previous time step.

**Solution**: Calculate biodegradation **after** Crank-Nicolson solve using averaged concentration:

```python
# After line 286: cf = c_new
for i in range(n):
    Bio = Bio1 if i <= 1 else Bio2
    cf_avg = (cf_old[i] + cf[i]) / 2  # Average old and new
    mass_lost_in_cell = Bio * cf_avg * dt * (s[t] * nf * dz * Abott) * 1000.0
    total_mass_biodegraded += mass_lost_in_cell
```

Need to save `cf_old` before updating.

---

### Fix 3: Verify SZ Biodegradation Factor (Medium Priority)

**Question**: Should the 0.5 factor in SZ biodegradation (line 232) be there?

**Investigation needed**: Check if this is consistent with the SZ implicit scheme.

---

### Fix 4: Add Retardation to SZ Biodegradation (Low Priority - if applicable)

If the SZ also has retardation, the biodegradation term in the SZ equation should include it.

Current (line 293):
```python
BB = ... - 0.5*Bio*cS[t]*hsz[t]*nsz*Abott*dt
```

With retardation:
```python
R_sz = 1 + ro*fe2*Kd2/nsz
BB = ... - 0.5*Bio/R_sz*cS[t]*hsz[t]*nsz*Abott*dt
```

**But** the mass tracking should still use the non-retarded rate (as discussed above).

---

## Testing Recommendations

1. **Test with Kd=0** (no sorption):
   - Should have R=1 (no retardation)
   - Mass balance should be very accurate
   - Verify errors are < 0.1%

2. **Test with Bio=0** (no biodegradation):
   - Eliminate biodegradation tracking uncertainty
   - Focus on sorption mass balance
   - High Kd should still conserve mass

3. **Test with conservative tracer** (Kd=0, Bio=0, Kvol=0):
   - No reactions, no sorption
   - Mass balance should be near-perfect
   - Baseline for numerical accuracy

4. **Add detailed diagnostics**:
   - Track mass in each compartment at each time step
   - Output: time, mass_pond, mass_filter_water, mass_filter_soil, mass_sz_water, mass_sz_soil
   - Plot mass evolution to see where discrepancies occur

---

## Conclusion

The mass balance calculation in `transport.py` **correctly accounts for all major pathways**:
- ✅ All inflows (initial + influent)
- ✅ All outflows (pipe, overflow, infiltration)
- ✅ All storage compartments (pond, filter, SZ; water + soil)
- ✅ All removal mechanisms (biodegradation, volatilization)

**However, there are timing/averaging inconsistencies**:
- ⚠️ Mass fluxes use OLD concentrations instead of Crank-Nicolson averaged values
- ⚠️ Biodegradation tracking uses OLD concentrations instead of averaged values

These inconsistencies could accumulate over time and cause the observed errors, especially:
- When Kd is high (large changes in sorbed mass)
- When time steps are large
- When reaction rates are significant

**The -134% error for Kd=50 L/kg is likely due to accumulated numerical errors from using old concentrations in flux calculations, compounded by high retardation.**

**Next Steps**:
1. Implement averaged concentration usage (Fix 1 & 2)
2. Run test suite with different Kd values
3. Add time-resolved mass tracking diagnostics
4. Verify SZ biodegradation implementation (Fix 3)
