# Critical Bug Report: Equilibrium Sorption Mass Balance Error

## Executive Summary

**CRITICAL BUG IDENTIFIED**: The equilibrium sorption implementation in `transport.py` violates mass conservation, causing up to 59% mass balance errors for high-Kd scenarios.

**Root Cause**: Operator splitting transports only dissolved concentration (`cf`) while leaving sorbed mass (`sk`) behind, then re-partitions without accounting for the sorbed mass.

**Impact**: All simulations with `R > 100` (equilibrium mode) have incorrect mass balance.

---

## Detailed Analysis

### The Bug

**Location**: `transport.py` lines 321-387 (Filter calculations with operator splitting)

**Current (INCORRECT) Implementation:**
```python
# Step 1: Transport dissolved concentration only
for i in range(n):
    (Vz, Dz, R) = transport(...)  # R is calculated but NOT USED!

    # Crank-Nicolson coefficients use Vz and Dz (unretarded)
    alpha_cn = Dz * dt / (2 * dz**2)
    beta_cn = Vz * dt / (4 * dz)

    # Right-hand side uses cf[i] (dissolved only)
    d[i] = (alpha_cn + beta_cn) * cf[i-1] + \
           (1 - 2 * alpha_cn) * cf[i] + \
           (alpha_cn - beta_cn) * cf[i+1]

# Solve for c_star (intermediate concentration)
c_star = solve_tridiagonal(a, b, c_vec, d)

# Step 2: Partition c_star into dissolved and sorbed
for i in range(n):
    R_effective = 1 + (ro * (1 - fe) * Kd) / theta
    c_new[i] = c_star[i] / R_effective      # Dissolved
    sk[i] = (1 - fe) * Kd * c_new[i]        # Sorbed
```

**Why This Is Wrong:**
- `c_star` comes from transporting only the dissolved phase (`cf`)
- The sorbed mass (`sk[i] * ro/theta`) is NOT included in the transport step
- When re-partitioning `c_star`, the code "forgets" about the sorbed mass that was left behind
- Result: **Sorbed mass disappears** from the system without being transported or accounted for

---

### Mass Balance Tracking

Running `python3 transport.py` with debug output for GAC + Benzo[a]pyrene (Kd = 13,270,337 L/kg):

```
DEBUG: Cumulative mass balance during simulation:
  t=1.67h: In=123.72, Out=0.00, Stored=14.93, Removed=0.00, Error=108.79 mg
  t=3.33h: In=885.05, Out=218.75, Stored=295.67, Removed=1.13, Error=369.50 mg
  t=5.00h: In=1609.39, Out=653.91, Stored=257.05, Removed=5.29, Error=693.14 mg
  t=6.67h: In=1613.32, Out=653.91, Stored=41.83, Removed=5.44, Error=912.14 mg
  t=8.33h: In=1613.32, Out=653.91, Stored=0.00, Removed=5.44, Error=953.97 mg
```

**Observations:**
1. Error accumulates continuously throughout simulation
2. Between t=5h and t=8.33h, stored mass decreases from 257 mg to 0 mg
3. But "Out" doesn't increase proportionally (stays at 653.91 mg)
4. **Mass is vanishing** without being accounted for

---

## The Correct Implementation

For equilibrium sorption with operator splitting, there are two valid approaches:

### Option 1: Include Retardation in Transport (Simpler)

Transport the dissolved concentration with retarded velocity and diffusion:

```python
# Retarded transport coefficients
V_retarded = Vz / R
D_retarded = Dz / R

alpha_cn = D_retarded * dt / (2 * dz**2)
beta_cn = V_retarded * dt / (4 * dz)

# Transport cf with retardation
# ... (rest of Crank-Nicolson)

# After transport, update sorbed concentration using equilibrium
for i in range(n):
    sk[i] = (1 - fe) * Kd * cf[i]
```

**Pros:**
- Simple modification (just divide V and D by R)
- Physically correct (contaminant moves slower due to sorption)
- Mass conservative

**Cons:**
- Mixes transport and reaction (not true operator splitting)

### Option 2: True Operator Splitting with Total Concentration (More Complex)

Transport **total** concentration, then partition:

```python
# Step 1: Calculate total concentration (dissolved + sorbed)
c_total = np.zeros(n)
for i in range(n):
    c_total[i] = cf[i] + (ro / theta) * skp[i]  # Total mass per unit water volume

# Step 2: Transport total concentration
for i in range(n):
    (Vz, Dz, R) = transport(...)

    alpha_cn = Dz * dt / (2 * dz**2)
    beta_cn = Vz * dt / (4 * dz)

    c_total_prev_i_minus_1 = c_total[i-1] if i > 0 else cp[t] + (ro/theta)*skp_pond
    c_total_prev_i_plus_1 = c_total[i+1] if i < n-1 else c_total[i]

    d[i] = (alpha_cn + beta_cn) * c_total_prev_i_minus_1 + \
           (1 - 2 * alpha_cn) * c_total[i] + \
           (alpha_cn - beta_cn) * c_total_prev_i_plus_1
    d[i] -= Bio * cf[i] * dt  # Biodegradation on dissolved phase only

# Solve for c_star_total
c_star_total = solve_tridiagonal(a, b, c_vec, d)

# Step 3: Partition total concentration into dissolved and sorbed
for i in range(n):
    R_effective = 1 + (ro * (1 - fe) * Kd) / theta
    c_new[i] = c_star_total[i] / R_effective
    sk[i] = (1 - fe) * Kd * c_new[i]

    # Verify: c_new[i] + (ro/theta)*sk[i] should equal c_star_total[i]
```

**Pros:**
- True operator splitting
- Conceptually clean separation of transport and reaction
- Mass conservative by construction

**Cons:**
- More complex implementation
- Need to handle boundary conditions for c_total

---

## Recommended Fix

**Use Option 1 (Retarded Transport)** because:
1. Simpler to implement (minimal code changes)
2. Physically correct and well-established in literature
3. Already being used in submerged zone (lines 428-520)
4. Easier to verify correctness

### Implementation Steps:

1. Modify Crank-Nicolson coefficients to include retardation:
   ```python
   alpha_cn = (Dz / R) * dt / (2 * dz**2)
   beta_cn = (Vz / R) * dt / (4 * dz)
   ```

2. After transport, update sorbed concentration:
   ```python
   for i in range(n):
       sk[i] = (1 - fe) * Kd * c_new[i]
   ```

3. Remove the separate equilibrium partitioning step (lines 366-387)

---

## Verification Plan

After implementing the fix:

1. **Run test_mass_conservation.py** - Should still pass (formula is correct)
2. **Run extreme Kd scenario** (GAC + Benzo[a]pyrene) - Mass balance error should drop from 59% to <5%
3. **Run sensitivity analysis** - All 25 scenarios should show reasonable mass balance
4. **Compare with kinetic sorption** - For high Kd, kinetic and equilibrium should give similar results

---

## Additional Notes

### Why Wasn't This Caught Earlier?

1. For **low to moderate Kd** (R < 100), kinetic sorption is used, which doesn't have this bug
2. The equilibrium mode is only triggered for **extreme Kd** (R > 100), which is rare
3. The mass balance formula (line 381-383) is mathematically **correct** - the bug is in how `c_star` is calculated
4. The submerged zone uses equilibrium correctly (already includes retardation), but filter zone doesn't

### Impact Assessment

**Affected scenarios** (from sensitivity analysis):
- All scenarios with Kd > ~100 L/kg (~30% of database)
- Particularly severe for GAC, Biochar, and highly sorptive contaminants (PAHs, heavy metals)
- Errors range from 10% (moderate Kd) to 60% (extreme Kd)

### Related Issues

This bug is **separate from** the `fe` parameter issue fixed earlier:
- **fe bug**: Wrong parameter value (fe=1.0 instead of 0.0) → Fixed
- **This bug**: Incorrect transport formulation for equilibrium sorption → Needs fix

---

## References

1. Zheng, C., & Bennett, G. D. (2002). *Applied Contaminant Transport Modeling* (2nd ed.). Wiley.
2. Bear, J. (1972). *Dynamics of Fluids in Porous Media*. Dover.
3. Valocchi, A. J. (1985). Validity of the local equilibrium assumption for modeling sorbing solute transport through homogeneous soils. *Water Resources Research*, 21(6), 808-820.

---

**Report prepared**: 2025-11-19
**Code version**: MPiRe2 with recent stability fixes
**Test case**: GAC + Benzo[a]pyrene (Kd = 13,270,337 L/kg, R ≈ 50 million)
