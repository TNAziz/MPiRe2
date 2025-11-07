# CRITICAL ISSUE: Incomplete Mass Balance Tracking for Non-Conservative Tracers

## Problem Summary

The transport model's mass balance equation does **NOT fully account for all removal pathways** when non-conservative tracers are used. This creates apparent "mass balance errors" that are actually untracked removal processes.

## Current Mass Balance Equation

```
Initial + In = Out + Stored + Reacted + Error
```

Where:
- **Initial**: Starting mass in system (usually 0)
- **In**: Mass entering via inflow
- **Out**: Mass leaving via pipe, overflow, and infiltration
- **Stored**: Mass remaining in pond, filter water, filter soil, SZ water, SZ soil
- **Reacted**: Mass removed by reactions
- **Error**: Apparent mass balance closure error

## What IS Being Tracked

### ✅ Tracked in "Reacted" (lines 208-215)

1. **Biodegradation in Filter**:
   ```python
   for i in range(n):
       Bio = Bio1 if i <= 1 else Bio2
       mass_lost_in_cell = Bio * cf[i] * dt * (s[t] * nf * dz * Abott) * 1000.0
       total_mass_reacted += mass_lost_in_cell
   ```

2. **Biodegradation in Submerged Zone**:
   ```python
   total_mass_reacted += 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0
   ```

## What is NOT Being Tracked

### ❌ NOT Tracked (Hidden in "Error")

1. **Volatilization from Pond (Kvol)**:
   ```python
   # Line 196: Concentration is reduced, but mass loss not tracked!
   concpond = concpond * np.exp(-Kvol*vreme)
   ```

   The mass that volatilizes is:
   ```
   mass_volatilized = mass_pond_before - mass_pond_after_volatilization
   ```

   This is **NOT added to total_mass_reacted**!

2. **Photodegradation** (if HalfPhoto is used):
   - Not visible in current code
   - May be lumped into Bio term or not implemented

3. **Hydrolysis** (if HalfHydro is used):
   - Not visible in current code
   - May be lumped into Bio term or not implemented

4. **Volatilization from Filter/SZ** (if applicable):
   - Not implemented or tracked

## Impact on Parameter Sweep Tests

### When Using Conservative Tracer (Kvol=0, Bio=0)
✅ **No Problem**: All removal pathways are zero, mass balance should close

### When Using Non-Conservative Tracer with Volatilization (Kvol>0)
❌ **Problem**:
- Volatilization removes mass from pond
- This mass "disappears" from the system
- It's NOT counted in "Reacted"
- It appears as a "mass balance error"

**Example**:
- Input: 1000 mg
- Biodegraded: 50 mg (tracked ✓)
- Volatilized: 100 mg (NOT tracked ❌)
- Stored + Out: 850 mg
- Apparent error: 1000 - (850 + 50) = 100 mg
- **But this isn't an error - it's untracked volatilization!**

### When Using Realistic Pollutant with Multiple Removal Processes
❌❌ **Major Problem**:
- If pollutant has Kvol=1e-7 (moderate volatilization)
- And HalfBio=10h (moderate biodegradation)
- Volatilization could contribute 10-30% of total removal
- But it will show up as "mass balance error"
- **Parameter sweep will FAIL tests even though model is correct!**

## Evidence in Current Code

Looking at transport.py:

```python
# Line 191-196: Volatilization is applied
if Kvol>0.0:
    if cin[t]>0.0:
        vreme = vreme+dt
    else:
        vreme = 0.0
    concpond=concpond*np.exp(-Kvol*vreme)

# Line 208-215: Only biodegradation is tracked
for i in range(n):
    Bio = Bio1 if i <= 1 else Bio2
    mass_lost_in_cell = Bio * cf[i] * dt * (s[t] * nf * dz * Abott) * 1000.0
    total_mass_reacted += mass_lost_in_cell  # ← Only Bio tracked!

# Line 337: Mass balance equation
mass_balance_error = (total_initial_mass + total_mass_in) -
                     (total_mass_out + final_total_mass_stored + total_mass_reacted)
                     # ← Volatilization NOT in total_mass_reacted!
```

## Fix Required

The model needs to track ALL removal processes:

```python
total_mass_reacted = 0.0
total_mass_biodegraded = 0.0
total_mass_volatilized = 0.0
total_mass_photodegraded = 0.0
total_mass_hydrolyzed = 0.0

# In time loop:
# 1. Track volatilization from pond
if Kvol > 0.0 and hp[t] > 0:
    mass_pond_before_vol = cp[t] * hp[t] * Ap * 1000.0
    # Apply volatilization
    concpond = concpond * np.exp(-Kvol*dt)
    mass_pond_after_vol = concpond * hp[t] * Ap * 1000.0
    mass_volatilized = mass_pond_before_vol - mass_pond_after_vol
    total_mass_volatilized += mass_volatilized

# 2. Track biodegradation (already done)
total_mass_biodegraded += [filter + SZ biodegradation]

# 3. Total reacted
total_mass_reacted = total_mass_biodegraded + total_mass_volatilized + ...
```

## Implications for Parameter Sweep

### Current Parameter Sweep Tests Will Be MISLEADING

1. **sweep_volatilization.py** - Tests Kvol from 0 to 1e-6:
   - ❌ Higher Kvol will show LARGER "errors"
   - ❌ Tests will FAIL even though model is working correctly
   - ❌ Will conclude "high volatilization is unreliable" (WRONG!)

2. **sweep_combined.py** - Tests realistic pollutants:
   - ❌ "Volatile Organic (BTEX)" profile will FAIL
   - ❌ Will show 10-30% "error" that's actually untracked volatilization
   - ❌ Will incorrectly reject realistic pollutant parameters

3. **sweep_degradation.py** - May be okay IF volatilization kept at baseline:
   - ✅ Only tests Bio term which IS tracked
   - But if baseline has Kvol>0, still problematic

## Recommended Actions

### Immediate (Before Running Parameter Sweeps):

1. **Fix the mass balance tracking** in transport.py:
   - Add tracking for volatilization
   - Add tracking for other removal processes
   - Update mass balance equation

2. **Update output** to show breakdown:
   ```
   Total Mass Reacted: XX mg
     - Biodegraded: XX mg
     - Volatilized: XX mg
     - Photodegraded: XX mg (if applicable)
   ```

3. **Verify with conservative tracer** (Kvol=0, Bio=0):
   - Should have ~1.5% error (known numerical error)
   - Confirms baseline accuracy

4. **Verify with volatile tracer** (Kvol>0, Bio=0):
   - Should STILL have ~1.5% error
   - If much larger, confirms volatilization not tracked

### Medium-term:

1. **Document the issue** in parameter sweep results
2. **Create corrected version** of mass balance tracking
3. **Re-run parameter sweeps** with corrected tracking
4. **Compare results** to understand impact

### Long-term:

1. **Validate against analytical solutions** for simple cases
2. **Compare with literature** (expected removal for different Kvol)
3. **Uncertainty analysis** accounting for numerical vs physical errors

## Test to Confirm Issue

Run two simulations:
1. Conservative tracer: Kvol=0, Bio=0
2. Volatile tracer: Kvol=1e-7, Bio=0

If error increases significantly in #2, confirms volatilization is untracked.

## Summary

**The current mass balance does NOT include volatilization losses!**

This means:
- ❌ Parameter sweep tests will give FALSE FAILURES for volatile pollutants
- ❌ Cannot distinguish between numerical errors and untracked removal
- ❌ Model might be more accurate than it appears
- ✅ Need to fix tracking before running comprehensive parameter sweeps

**This is a critical issue that must be fixed before parameter sweep results can be trusted.**
