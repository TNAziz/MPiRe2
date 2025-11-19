# Critical Fix Guide: Submerged Zone Operator Splitting

## The Problem

The submerged zone (SZ) operator splitting implementation double-counts sorption:
- **Step 1** solves transport WITH retardation (implicitly includes sorption)
- **Step 2** applies sorption AGAIN

This is mathematically inconsistent with the filter zone implementation.

## Current Code (Lines 378-410)

```python
# STEP 1: Transport step for submerged zone
AA = np.float64(cS[t]*(hsz[t]*nsz*Abott+hsz[t]*ro*fe2*Kd2*Abott))  # ← Problem: includes retardation
BB = np.float64(0.5*(cf[n-1]*Qfs[t]+c_new[n-1]*Qfs[t+1])*dt-0.5*dt*cS[t]*Qpipe[t]-0.5*Bio2*cS[t]*hsz[t]*nsz*Abott*dt)
DD = np.float64(hsz[t+1]*nsz*Abott+ro*fe2*Kd2*Abott*hsz[t+1]+0.5*Qpipe[t+1]*dt+0.5*Bio2*hsz[t+1]*nsz*Abott*dt)  # ← Problem here too

cS_star = np.float64((AA+BB)/DD) if DD > 0 else 0.0

# STEP 2: Implicit sorption step
# ... applies sorption to cS_star ...
```

The terms `ro*fe2*Kd2` represent the retardation factor and should NOT be in Step 1.

## Recommended Fix

### Option 1: True Operator Splitting (for constant depth)

If `hsz` were constant, the fix would be straightforward:

```python
# STEP 1: Transport only (no retardation)
AA = cS[t] * hsz * nsz * Abott
BB = 0.5*(cf[n-1]*Qfs[t]+c_new[n-1]*Qfs[t+1])*dt - 0.5*dt*cS[t]*Qpipe[t] - 0.5*Bio2*cS[t]*hsz*nsz*Abott*dt
DD = hsz * nsz * Abott + 0.5*Qpipe[t+1]*dt + 0.5*Bio2*hsz*nsz*Abott*dt

cS_star = (AA + BB) / DD

# STEP 2: Sorption
# ... existing code ...
```

### Option 2: Correct Handling of Variable Depth (RECOMMENDED)

Since `hsz` changes over time, we need to be more careful:

```python
#==============================================================================
#         Saturated zone calculation (Operator Splitting with Variable Depth)
#==============================================================================
# STEP 1: Transport step for submerged zone
# Calculate total mass at time t (both dissolved and sorbed)
mass_dissolved_t = cS[t] * hsz[t] * nsz * Abott * 1000.0  # mg
mass_sorbed_t = sKS[t] * ro * hsz[t] * Abott * 1000.0  # mg
total_mass_t = mass_dissolved_t + mass_sorbed_t

# Calculate mass fluxes (mg)
mass_in = 0.5 * (cf[n-1]*Qfs[t] + c_new[n-1]*Qfs[t+1]) * dt * 1000.0
mass_out_pipe = 0.5 * dt * cS[t] * Qpipe[t] * 1000.0
mass_biodegraded = 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0

# Total mass after transport (mg)
total_mass_star = total_mass_t + mass_in - mass_out_pipe - mass_biodegraded

# Calculate average concentration in new volume (mg/L)
# Distribute total mass evenly across water and soil phases initially
total_volume_water = hsz[t+1] * nsz * Abott  # m³
total_volume_soil = hsz[t+1] * Abott  # m³ of soil

# Effective concentration if mass were uniformly distributed
# This is c_star = total_mass / (water_volume + soil_volume*R_factor)
# But we want to do operator splitting, so:

# Intermediate concentration (total mass in dissolved phase only)
if total_volume_water > 0:
    cS_star = (total_mass_star / 1000.0) / total_volume_water  # mg/L
else:
    cS_star = 0.0

cS_star = max(cS_star, 0.0)

# STEP 2: Implicit sorption step for submerged zone
if use_equilibrium_sorption:
    # Instantaneous equilibrium: partition based on Kd
    # Total concentration = c + (ro/theta)*s
    # With s = (1-fe)*Kd*c
    # So: c_total = c*(1 + (ro/theta)*(1-fe)*Kd) = c*R
    # Therefore: c = c_total / R

    theta_sz = nsz
    R_sz = 1 + (ro * fe2 * Kd2) / theta_sz

    # c_star is total concentration, partition it
    next_cS = cS_star / R_sz
    next_sKS = (1 - fe2) * Kd2 * next_cS

else:
    # Implicit kinetic sorption (existing code is correct)
    theta_sz = nsz
    gamma_sz = alfak2 * (1 - fe2) * Kd2
    denom_sz = 1 + dt * alfak2 + dt * gamma_sz * ro / theta_sz

    next_sKS = (sKS[t] + dt * gamma_sz * cS_star) / denom_sz
    delta_s_sz = next_sKS - sKS[t]
    next_cS = cS_star - (ro / theta_sz) * delta_s_sz

    if next_cS < 0:
        next_cS = 0
        next_sKS = sKS[t] + theta_sz / ro * cS_star

cS.append(max(next_cS, 0.0))
sKS.append(max(next_sKS, 0.0))
```

Wait, this is getting complicated. Let me reconsider.

### Option 3: Simpler Fix (MOST PRACTICAL)

Actually, looking at the current code more carefully, the issue is that Step 1 is solving:

```
(V_water + V_soil*R) * c_star = (V_water + V_soil*R) * c_old + fluxes
```

This bakes in the assumption that sorbed concentration is at equilibrium. Then Step 2 applies kinetic or equilibrium sorption again.

The simplest fix is to remove the retardation from Step 1 and let Step 2 handle ALL sorption:

```python
# STEP 1: Transport step for submerged zone (dissolved phase only)
# Mass balance for dissolved concentration only
AA_dissolved = cS[t] * hsz[t] * nsz * Abott  # Initial dissolved mass (volume units)
AA_sorbed_old = sKS[t] * ro * hsz[t] * Abott  # Initial sorbed mass

# Inflow/outflow (only dissolved phase flows)
BB = np.float64(0.5*(cf[n-1]*Qfs[t]+c_new[n-1]*Qfs[t+1])*dt
                - 0.5*dt*cS[t]*Qpipe[t]
                - 0.5*Bio2*cS[t]*hsz[t]*nsz*Abott*dt)

# New volume capacity (dissolved phase only)
DD = np.float64(hsz[t+1]*nsz*Abott
                + 0.5*Qpipe[t+1]*dt
                + 0.5*Bio2*hsz[t+1]*nsz*Abott*dt)

# Intermediate concentration (transport only, no sorption dynamics yet)
# We need to account for the sorbed mass changing volume
# Total mass = dissolved + sorbed
total_mass = AA_dissolved + AA_sorbed_old + BB  # Volume units

# Convert to concentration: mass / volume
# But what volume? The new volume includes both water and soil...
# This is where it gets tricky with changing depth.

# Actually, the cleanest approach:
# Convert everything to actual mass (mg), not concentration*volume
```

Hmm, this is indeed complex. Let me provide the cleanest solution.

## CLEANEST SOLUTION (Option 4)

The issue is that the current formulation mixes mass and concentration in a confusing way. Here's the cleanest fix:

```python
#==============================================================================
#         Saturated zone calculation (Operator Splitting)
#==============================================================================
# STEP 1: Transport step for submerged zone
# Work in terms of total mass (mg), not concentration

# Initial mass (mg)
mass_dissolved_old = cS[t] * hsz[t] * nsz * Abott * 1000.0
mass_sorbed_old = sKS[t] * ro * hsz[t] * Abott * 1000.0

# Mass fluxes (mg)
mass_in_flux = 0.5 * (cf[n-1]*Qfs[t] + c_new[n-1]*Qfs[t+1]) * dt * 1000.0
mass_out_flux = 0.5 * cS[t] * Qpipe[t] * dt * 1000.0
mass_bio_loss = 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0

# Total mass after transport (dissolved + sorbed, conserved)
total_mass_transported = mass_dissolved_old + mass_sorbed_old + mass_in_flux - mass_out_flux - mass_bio_loss

# Assume sorbed mass stays constant during transport step (operator splitting assumption)
mass_sorbed_star = mass_sorbed_old

# All the mass change goes to dissolved phase
mass_dissolved_star = total_mass_transported - mass_sorbed_star

# Convert to concentration (mg/L)
volume_sz = hsz[t+1] * nsz * Abott  # m³
cS_star = mass_dissolved_star / (volume_sz * 1000.0) if volume_sz > 0 else 0.0
cS_star = max(cS_star, 0.0)

# STEP 2: Sorption step
# Now handle sorption kinetics/equilibrium
# (Existing Step 2 code is fine, but needs to account for sKS properly)

if use_equilibrium_sorption:
    # Instantaneous equilibrium sorption
    # Note: We need to conserve total mass while repartitioning
    total_mass = mass_dissolved_star + mass_sorbed_star  # mg

    # At equilibrium: sKS = (1-fe2)*Kd2*cS
    # Total mass = cS*V_water + sKS*ro*V_soil
    #            = cS*V_water + (1-fe2)*Kd2*cS*ro*V_soil
    #            = cS*(V_water + (1-fe2)*Kd2*ro*V_soil)
    # So: cS = total_mass / (V_water + (1-fe2)*Kd2*ro*V_soil)

    V_water = hsz[t+1] * nsz * Abott * 1000.0  # L
    V_soil = hsz[t+1] * Abott  # m³
    denominator = V_water + (1-fe2)*Kd2*ro*V_soil*1000.0  # L

    next_cS = total_mass / denominator if denominator > 0 else 0.0
    next_sKS = (1 - fe2) * Kd2 * next_cS

else:
    # Implicit kinetic sorption
    # This is trickier because we need to solve coupled ODEs
    # Use the existing implicit solution but start from sorbed mass, not concentration

    theta_sz = nsz
    gamma_sz = alfak2 * (1 - fe2) * Kd2
    denom_sz = 1 + dt * alfak2 + dt * gamma_sz * ro / theta_sz

    # Update sorbed concentration (implicit)
    next_sKS = (mass_sorbed_star/(ro*hsz[t+1]*Abott) + dt * gamma_sz * cS_star) / denom_sz

    # Mass balance
    delta_s_sz = next_sKS - mass_sorbed_star/(ro*hsz[t+1]*Abott)
    next_cS = cS_star - (ro / theta_sz) * delta_s_sz

    if next_cS < 0:
        next_cS = 0
        next_sKS = mass_sorbed_star / (ro*hsz[t+1]*Abott)

cS.append(max(next_cS, 0.0))
sKS.append(max(next_sKS, 0.0))
```

This is cleaner but still complex due to the variable depth issue.

## PRAGMATIC RECOMMENDATION

Given the complexity and the fact that:
1. Submerged zone has low Kd (Kd2 ≈ 0.083 × Kd1)
2. Short residence time in SZ
3. Most sorption happens in filter zone

**The practical impact of this bug is likely SMALL for typical cases.**

However, it should still be fixed for correctness. The cleanest approach is **Option 4** above, which explicitly tracks mass and handles the volume change properly.

## Testing the Fix

After implementing the fix, verify:

```bash
python3 transport.py
```

Check that mass balance error doesn't increase (should actually improve for kinetic cases).

Compare results for:
- Kd = 0.827 L/kg (baseline)
- Kd = 8.274 L/kg (moderate)
- Kd = 50 L/kg (high)

Mass balance error should be similar or better than current implementation.
