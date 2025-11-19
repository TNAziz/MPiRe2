# Reactions in the Submerged Zone (SZ)

## Overview

The submerged zone (also called "saturated zone" in the code) represents the bottom portion of the bioretention cell that remains continuously saturated with water. This zone sits below the filter media and acts as a reservoir before water exits via the underdrain pipe.

---

## Physical Description

### Location and Geometry

- **Position**: Below the filter zone, at the bottom of the bioretention cell
- **Height**: Variable depth `hsz[t]` (changes with hydraulics)
- **Area**: `Abott` (bottom area of the cell)
- **Volume**: `hsz[t] × Abott`
- **Porosity**: `nsz` (from INPUT[5] in koef.txt)

### Function

The submerged zone serves several purposes:
1. **Hydraulic buffer**: Stores water temporarily before discharge
2. **Additional treatment**: Provides contact time for reactions
3. **Moisture retention**: Maintains water content in overlying filter
4. **Anaerobic potential**: Can create anoxic/anaerobic conditions

---

## Reactions Modeled in the Submerged Zone

### 1. Biodegradation ✅

**Type**: First-order decay reaction

**Equation**:
```
dC/dt = -Bio2 × C
```

Where:
- `Bio2` = Biodegradation rate constant (1/s)
- `Bio2 = Bio1` (same as filter zone)
- `Bio1 = ln(2) / (HalfBio × 86400)` where HalfBio is in days

**Implementation** (line 275):
```python
total_mass_biodegraded += 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0
```

**Physical meaning**:
- Biological degradation by microorganisms
- Could be aerobic or anaerobic depending on oxygen conditions
- First-order kinetics assume:
  - Degradation rate proportional to concentration
  - Microbial population stable or in excess
  - No substrate limitation

**Calculation details**:
- Uses factor of 0.5 for averaging over time step (Crank-Nicolson)
- Applied to dissolved concentration `cS[t]` only
- Volume = `hsz[t] × nsz × Abott` (pore volume)
- Converts to mg (×1000)

**Embedded in transport equation** (line 379):
```python
BB = ... - 0.5*Bio2*cS[t]*hsz[t]*nsz*Abott*dt
```

---

### 2. Sorption ✅

**Type**: Equilibrium or kinetic sorption to soil particles

**Parameters**:
- `Kd2`: Sorption coefficient for SZ (L/kg)
- `Kd2 = Kd1 × (foc2/foc1)` where foc = fraction organic carbon
- `fe2 = fe1`: Fraction exchangeable (same as filter)
- `alfak2 = alfak1`: Kinetic rate constant (same as filter)

**Two models used**:

#### A. Equilibrium Sorption (R > 10)

**Equation**:
```
S = (1 - fe2) × Kd2 × C
```

**Implementation** (lines 387-390):
```python
if use_equilibrium_sorption:
    next_cS = cS_star
    next_sKS = (1 - fe2) * Kd2 * next_cS
```

**Physical meaning**:
- Instantaneous equilibrium between dissolved and sorbed phases
- Linear isotherm (concentration-independent Kd)
- Sorbed mass proportional to dissolved concentration

#### B. Kinetic Sorption (R ≤ 10)

**Equation**:
```
dS/dt = alfak2 × [(1-fe2)×Kd2×C - S]
dC/dt = -(ro/nsz) × dS/dt
```

**Implementation** (lines 392-407):
```python
theta_sz = nsz  # Submerged zone porosity
gamma_sz = alfak2 * (1 - fe2) * Kd2
denom_sz = 1 + dt * alfak2 + dt * gamma_sz * ro / theta_sz

# Implicit update
next_sKS = (sKS[t] + dt * gamma_sz * cS_star) / denom_sz
delta_s_sz = next_sKS - sKS[t]
next_cS = cS_star - (ro / theta_sz) * delta_s_sz
```

**Physical meaning**:
- Finite rate mass transfer to sorption sites
- Approaches equilibrium exponentially
- Rate constant `alfak2` controls how fast equilibrium is reached

**Mass balance**:
- Mass removed from dissolved phase = mass added to sorbed phase
- Coupling coefficient: `ro/theta_sz` (bulk density / porosity)
- Implicit integration ensures stability and mass conservation

---

### 3. Volatilization ❌ NOT MODELED

**Important**: Volatilization is **NOT modeled in the submerged zone**.

**Why?**:
- Submerged zone is below the water table (no air-water interface)
- Volatilization requires exposure to air
- Only the pond surface has air-water interface

**Where volatilization occurs**:
- **Pond only** (lines 239-255):
```python
if Kvol > 0.0 and hp[t] > 0:
    concpond = concpond * np.exp(-Kvol * vreme)
```

**Physical justification**:
- SZ is fully saturated (no air phase)
- Mass transfer to gas phase requires air contact
- In reality, some volatilization could occur if SZ becomes unsaturated, but model assumes continuous saturation

---

## Comparison: Filter Zone vs. Submerged Zone Reactions

| Reaction | Filter Zone | Submerged Zone | Notes |
|----------|-------------|----------------|-------|
| **Biodegradation** | ✅ Yes (Bio1) | ✅ Yes (Bio2 = Bio1) | Same rate in both zones |
| **Sorption** | ✅ Yes (Kd1) | ✅ Yes (Kd2 = Kd1×foc2/foc1) | Adjusted for organic carbon |
| **Volatilization** | ❌ No | ❌ No | Only in pond |
| **Advection** | ✅ Yes (vertical flow) | ✅ Yes (inflow/outflow) | Different flow patterns |
| **Dispersion** | ✅ Yes | ⚠️ Simplified | SZ treated as well-mixed |

---

## Mathematical Formulation

### Submerged Zone Mass Balance

The complete mass balance equation for the submerged zone:

```
∂(θ×C + ρ×S)/∂t = Q_in×C_in - Q_out×C - Bio2×θ×C ± sorption_flux
```

Where:
- θ = nsz (porosity)
- ρ = ro (bulk density, kg/L)
- C = cS (dissolved concentration, mg/L)
- S = sKS (sorbed concentration, mg/kg)
- Q_in = Qfs (inflow from filter, m³/s)
- Q_out = Qpipe + Qinfsz (pipe discharge + infiltration, m³/s)
- Bio2 = biodegradation rate (1/s)

### Operator Splitting Implementation

**Step 1: Transport** (lines 377-384)
- Advection (inflow/outflow)
- Biodegradation
- Produces intermediate concentration `cS_star`

**Step 2: Sorption** (lines 386-410)
- Kinetic or equilibrium sorption
- Updates both dissolved (`next_cS`) and sorbed (`next_sKS`) concentrations
- Maintains mass balance

---

## Key Parameters

### From koef.txt (INPUT array)
- `ro = INPUT[0]`: Bulk density (kg/L) = 1.5
- `fe1 = INPUT[1]`: Fraction exchangeable = 0.22
- `foc1 = INPUT[2]`: Organic carbon fraction in filter = 0.042
- `foc2 = INPUT[3]`: Organic carbon fraction in SZ = 0.0035
- `nsz = INPUT[5]`: Submerged zone porosity = 0.49

### From contam.txt
- `HalfBio = contam[0]`: Biodegradation half-life (days) = 5.0
- `Kd1 = contam[1]`: Partition coefficient (L/kg)
- `alfak1 = contam[2]`: Kinetic rate constant (1/s) = 6.16e-5

### Calculated for SZ
- `Kd2 = Kd1 × foc2/foc1 = Kd1 × (0.0035/0.042) = Kd1 × 0.083`
- `Bio2 = Bio1 = ln(2)/(5.0 × 86400) = 1.60e-6 1/s`
- `fe2 = fe1 = 0.22`
- `alfak2 = alfak1 = 6.16e-5 1/s`

**Important**: Kd2 is **much lower** than Kd1 (~12× lower) because the submerged zone has less organic carbon than the filter zone.

---

## Physical Interpretation

### Biodegradation in SZ

**Rate**:
- Half-life = 5 days → Bio2 = 1.60×10⁻⁶ 1/s
- Time to 90% removal = 3.32 × half-life = 16.6 days
- Residence time in SZ typically << 16.6 days
- **Therefore**: Biodegradation has **minor impact** in SZ (small removal)

**Example calculation**:
- If τ_SZ = 1 hour = 3600 s
- Fraction remaining = exp(-Bio2 × τ) = exp(-1.60e-6 × 3600) = 0.9942
- **Only 0.6% removal** during typical residence time

### Sorption in SZ

**Reduced capacity**:
- Kd2 ≈ 0.083 × Kd1 (much lower)
- foc2 = 0.0035 vs foc1 = 0.042 (~8× less organic carbon)
- **Therefore**: SZ has **much lower sorption capacity** than filter

**Impact on retardation**:
- Filter zone: R1 = 1 + (ro × fe1 × Kd1) / nf
- SZ: R2 = 1 + (ro × fe2 × Kd2) / nsz = 1 + (ro × fe1 × Kd1 × 0.083) / nsz
- For Kd1 = 50 L/kg:
  - Filter: R1 ≈ 42
  - SZ: R2 ≈ 1 + 42 × 0.083 ≈ 4.5
  - **Much less retardation in SZ**

### Why SZ Has Less Organic Carbon

**Typical design**:
- Filter media: Engineered soil mix with added compost/organic matter
- Submerged zone: Native soil or coarse aggregate
- Organic amendment concentrated in filter for treatment
- SZ designed more for hydraulic function than treatment

---

## Implications for Treatment

### Primary Treatment Location

**Filter zone dominates**:
- ✅ Higher organic carbon → more sorption
- ✅ Longer residence time (slow vertical flow)
- ✅ Aerobic conditions → efficient biodegradation
- ✅ More reactive surface area

**SZ provides**:
- ⚠️ Limited additional treatment (low Kd2, short residence time)
- ⚠️ May be anoxic/anaerobic (O2 depleted)
- ⚠️ Could have different microbial community
- ✅ Hydraulic buffer and moisture storage

### For High Kd Contaminants

**Example: Kd1 = 100 L/kg**
- Filter: Kd1 = 100, strong sorption, high retardation
- SZ: Kd2 = 8.3, moderate sorption, medium retardation
- **Implication**: Contaminant breakthrough in SZ much faster than filter

**Mass distribution** (at steady state):
- Most mass retained in filter (high Kd1)
- Less mass in SZ (low Kd2)
- SZ acts as secondary buffer

---

## Model Limitations for SZ

### Simplifications

1. **Well-mixed assumption**: SZ treated as single compartment
   - Reality: May have concentration gradients
   - Impact: Underpredicts retention, overpredicts mixing

2. **No anoxic/anaerobic chemistry**: Uses same Bio2 as aerobic filter
   - Reality: Different redox conditions change degradation pathways
   - Impact: May overpredict or underpredict degradation depending on contaminant

3. **No volatilization**: Assumes fully saturated
   - Reality: SZ may partially drain between events
   - Impact: Underestimates removal for volatile compounds

4. **Constant porosity**: nsz doesn't change with compaction
   - Reality: May compact over time
   - Impact: Residence time may decrease in real system

5. **Simplified hydraulics**: Inflow/outflow balance
   - Reality: Complex 3D flow patterns near underdrain
   - Impact: May not capture preferential flow

---

## Recommendations

### For Accurate SZ Modeling

1. **Measure foc2**: Don't assume, measure organic carbon in SZ material
2. **Characterize biodegradation**: Test if Bio2 differs from Bio1 under anoxic conditions
3. **Monitor SZ depth**: Track hsz[t] to validate model assumptions
4. **Consider redox**: For redox-sensitive contaminants, may need separate anaerobic rate constant

### For Improved Treatment

1. **Increase foc2**: Add organic matter to SZ for more sorption
2. **Increase SZ depth**: Longer residence time for reactions
3. **Aerate SZ**: If feasible, could enhance aerobic biodegradation
4. **Monitor breakthrough**: SZ may be first to show breakthrough for mobile contaminants

---

## Summary

### Reactions in Submerged Zone:

| Reaction | Modeled? | Significance | Equation |
|----------|----------|--------------|----------|
| **Biodegradation** | ✅ Yes | ⚠️ Minor (short residence time) | dC/dt = -Bio2×C |
| **Sorption** | ✅ Yes | ⚠️ Moderate (low Kd2) | S = Kd2×C or dS/dt = k(S_eq-S) |
| **Volatilization** | ❌ No | N/A (fully saturated) | - |

### Key Takeaways:

1. **SZ is secondary treatment zone** - Filter zone does most of the work
2. **Biodegradation impact is small** - Residence time << degradation timescale
3. **Sorption is reduced** - 8-12× lower capacity than filter (less organic carbon)
4. **No volatilization** - Only occurs at pond surface
5. **Well-mixed assumption** - May not capture real spatial gradients

### Code Locations:

- **SZ transport equation**: transport.py lines 377-384
- **SZ sorption step**: transport.py lines 386-410
- **SZ biodegradation tracking**: transport.py line 275
- **Parameters**: koef.txt (nsz, foc2) and contam.txt (HalfBio, Kd1)

---

## References

For more details, see:
- OPERATOR_SPLITTING_RESULTS.md - Implementation of implicit sorption
- VERY_HIGH_KD_TESTING.md - Behavior with high Kd values
- RETARDATION_FACTOR_IMPLEMENTATION.md - Sorption model selection
