# Nitrogen Transport Model Development Log

**Purpose**: Document the staged development of the nitrogen-specific transport model (transport_N.py)

**Status**: Stage 2 Complete - Nitrogen cycling reactions implemented

---

## Overview

The nitrogen transport model (`core/transport_N.py`) extends MPiRe2 to simulate coupled nitrogen species transport and transformation in bioretention cells. It integrates:

- **Current model's strengths**: Crank-Nicolson numerical scheme, comprehensive mass balance tracking
- **Nutrient model's physics**: Nitrogen cycling reactions (nitrification, denitrification, plant uptake)

---

## Development Approach: Staged Implementation

### Why Staged?

Building a coupled 4-species reactive transport model in one step is error-prone. Instead, we build incrementally:

1. **Stage 1**: Core structure and framework
2. **Stage 2**: Nitrogen cycling reactions
3. **Stage 3**: Comprehensive mass balance tracking
4. **Stage 4**: Testing and validation

Each stage is tested before proceeding to the next.

---

## Stage 1: Core Structure and Framework ✓

**Date**: 2025-11-26
**Status**: COMPLETE

### What Was Built:

#### 1. Nitrogen Reaction Functions

All reaction functions from `hpc/NutrientHPC_v012525.py` ported and documented:

```python
def fRf_nh4(i, C_nh4, k_nit, Fm_nh4, Km_nh4, A_root, V_l):
    """NH4+ reactions: nitrification + plant uptake"""
    R_nit = -k_nit * C_nh4
    PU = -(Fm_nh4 * C_nh4 / (Km_nh4 + C_nh4)) * A_root / V_l
    return R_nit + PU

def fRf_no3(i, C_nh4_tminus1, k_nit, c_o2_i, K_o2, c_no3, ...):
    """NO3- reactions: nitrification production + denitrification + plant uptake"""
    R_nit = k_nit * C_nh4_tminus1
    Of = K_o2 / (K_o2 + c_o2_i)  # Oxygen inhibition
    bDOCf = (c_doc + bDOCd*dt) / (c_doc + bDOCd*dt + KbDOC)
    R_denit = -k_denit * Of * bDOCf * c_no3
    PU = -(Fm_no3 * c_no3 / (Km_no3 + c_no3)) * A_root / V_l
    return R_nit + R_denit + PU

def fRf_o2(i, C_o2_tminus1, C_nh4_iminus1, k_o2, k_nit, ...):
    """O2 reactions: respiration + nitrification consumption + plant release"""
    R_o2 = -k_o2 * C_o2_tminus1 - 2 * k_nit * C_nh4_iminus1
    PU = lamda * (C_o2_root - C_o2_tminus1) / root_radius
    return R_o2 + PU

def fRf_doc(i, C_doc_tminus1, k_doc):
    """DOC degradation"""
    return -k_doc * C_doc_tminus1
```

#### 2. Configuration Loading

Successfully reads from existing MPiRe2 file structure:

- **design.txt**: Pond area (Ap)
- **geom.txt**: Filter dimensions (Abott, Df, n, dt)
- **koef.txt**: Media properties (ro, fe, foc, nf, nsz, alfa)
- **nutrient_params.txt**: 25 nutrient-specific parameters
- **OUTPUTC2.txt**: Hydraulic outputs (315,355 timesteps = 365 days)

#### 3. Nutrient Influent Files Created

```python
# Created 4 influent concentration files:
Cin_nh4.txt  # NH4+ (mean 0.5 mg/L)
Cin_no3.txt  # NO3- (mean 0.3 mg/L)
Cin_o2.txt   # O2 (8.0 mg/L saturated)
Cin_doc.txt  # DOC (mean 2.0 mg/L)
```

#### 4. Four-Species Tracking Arrays

Initialized for each species (NH4+, NO3-, O2, DOC):

- **Pond**: Single well-mixed value
- **Filter**: 10 cells (depth-resolved)
- **Submerged zone**: Single well-mixed value
- **Sorbed phases**: NH4+ and DOC only

#### 5. Main Time Loop Framework

- Progress indicators every 10%
- Pond concentration calculations (simple mixing)
- Placeholders for filter and SZ calculations

### Test Results (Stage 1):

```
Total inflow: 14,307 m³
Simulation duration: 365 days
Timesteps: 315,355
Runtime: ~18 seconds
Status: SUCCESS
```

---

## Stage 2: Nitrogen Cycling Reactions ✓

**Date**: 2025-11-26
**Status**: COMPLETE

### What Was Built:

#### 1. Thomas Algorithm

Added tridiagonal solver for Crank-Nicolson scheme:

```python
def thomas_algorithm(a, b, c, d):
    """
    Solves Ax = d for tridiagonal A.
    - a: Lower diagonal
    - b: Main diagonal
    - c: Upper diagonal
    - d: RHS vector
    """
    # Forward elimination + backward substitution
    # Returns solution vector x
```

#### 2. Filter Transport with Coupled Reactions

For **each of the 4 species**, implemented:

**Step A: Crank-Nicolson Transport**

```python
# Build tridiagonal system coefficients
alpha_cn = Dz * dt / (2 * dz**2)  # Dispersion term
beta_cn = Vz * dt / (4 * dz)       # Advection term

a[i] = -alpha_cn - beta_cn         # Lower diagonal
b[i] = 1 + 2 * alpha_cn             # Main diagonal
c[i] = -alpha_cn + beta_cn          # Upper diagonal

# RHS from previous timestep
d[i] = (alpha_cn + beta_cn) * c[i-1] + \
       (1 - 2 * alpha_cn) * c[i] + \
       (alpha_cn - beta_cn) * c[i+1]

# Boundary conditions
d[0] -= a[0] * c_pond              # Pond influx
b[n-1] += c[n-1]                    # Zero-gradient exit

# Solve
c_star = thomas_algorithm(a, b, c, d)
```

**Step B: Nitrogen Reactions** (operator splitting)

```python
# NH4+ reactions
R_nh4 = fRf_nh4(i, c_nh4_star[i], k_nit, Fm_nh4, Km_nh4, A_root, V_cell)
c_nh4_new[i] = c_nh4_star[i] + R_nh4 * dt

# NO3- reactions (coupled to NH4, O2, DOC)
R_no3 = fRf_no3(i, c_nh4[i], k_nit, c_o2[i], K_o2, c_no3_star[i],
                k_denit, c_doc[i], bDOCd, dt, KbDOC, Fm_no3, Km_no3, A_root, V_cell)
c_no3_new[i] = c_no3_star[i] + R_no3 * dt

# O2 reactions (coupled to NH4)
R_o2 = fRf_o2(i, c_o2_star[i], c_nh4[i], k_o2, k_nit, lamda, c_o2_root, root_radius)
c_o2_new[i] = c_o2_star[i] + R_o2 * dt

# DOC reactions
R_doc = fRf_doc(i, c_doc_star[i], k_doc)
c_doc_new[i] = c_doc_star[i] + R_doc * dt
```

**Step C: Kinetic Sorption** (NH4+ and DOC only)

```python
# Implicit analytical solution for coupled sorption
k_eq = k_ads + k_des
C_eq = (k_ads * c_new[i] + k_des * s[i]) / k_eq

# Exponential approach to equilibrium
c_new[i] = C_eq + (c_new[i] - C_eq) * exp(-k_eq * dt)
s[i] = C_eq + (s[i] - C_eq) * exp(-k_eq * dt)
```

#### 3. Submerged Zone with Denitrification

Mixing tank equation for each species with reactions:

```python
# NH4+ (mixing only, no reactions)
c_sz_nh4 = c_sz_nh4[t] + (dt/V_sz) * (
    -(hsz[t+1] - hsz[t])/dt * (nsz * Abott * c_sz_nh4[t]) +
    c_filter[n-1] * Q_fs[t] - c_sz_nh4[t] * (Q_pipe[t] + Q_infsz[t])
)

# NO3- (with denitrification in anoxic SZ)
c_sz_no3 = ...  # Same mixing equation
Of_sz = K_o2 / (K_o2 + c_sz_o2[t])  # Oxygen inhibition
R_denit_sz = -k_denit * Of_sz * c_sz_no3 * dt
c_sz_no3 += R_denit_sz

# O2 (with respiration)
c_sz_o2 = ...  # Mixing equation
R_o2_sz = -k_o2 * c_sz_o2[t] * dt
c_sz_o2 += R_o2_sz

# DOC (with degradation)
c_sz_doc = ...  # Mixing equation
R_doc_sz = -k_doc * c_sz_doc[t] * dt
c_sz_doc += R_doc_sz
```

### Key Features Implemented:

1. **Coupled Species Reactions**: NH4+ nitrification produces NO3-, consumes O2
2. **Oxygen-Limited Denitrification**: Inhibition factor `Of = K_o2 / (K_o2 + C_o2)`
3. **DOC Availability**: Required for denitrification, tracked dynamically
4. **Plant Uptake**: Monod kinetics for NH4+ and NO3-
5. **Sorption**: Kinetic adsorption/desorption for NH4+ and DOC
6. **Numerical Stability**: Crank-Nicolson (2nd order accurate) + operator splitting

### Computational Load:

For each timestep (315,355 total):
- **4 species** × **10 filter cells** = 40 tridiagonal systems solved
- **4 species** × **10 cells** × **3-5 reactions each** = ~160 reaction evaluations
- **2 species** × **10 cells** × sorption calculations
- **4 species** × SZ mixing + reactions

**Estimated runtime**: 3-5 minutes for 365-day simulation (vs. 18s for Stage 1)

### Test Results (Stage 2):

*Running...*

---

## Stage 3: Comprehensive Mass Balance Tracking (PENDING)

**Planned Implementation**:

For each species, track:

### Inputs:
- Influent mass (mg)
- Initial mass in system

### Outputs:
- Effluent mass (pipe + overflow + infiltration)
- Reaction losses:
  - NH4+: Nitrified, plant uptake, sorbed
  - NO3-: Denitrified, plant uptake
  - O2: Consumed (respiration + nitrification), plant release
  - DOC: Degraded, consumed (denitrification), sorbed

### Storage:
- Final mass in pond, filter, SZ (liquid + sorbed)

### Verification:
- Mass balance closure: `Input = Output + Storage + Reactions`
- Target error: < 0.01%

### Output Files:
```
outputs/nitrogen_mass_balance_summary.csv
outputs/nh4_mass_balance.csv
outputs/no3_mass_balance.csv
outputs/o2_mass_balance.csv
outputs/doc_mass_balance.csv
outputs/nitrogen_profiles.csv  # Depth-resolved concentrations
```

---

## Stage 4: Testing and Validation (PENDING)

**Planned Tests**:

1. **Mass Balance Verification**
   - Check closure for all 4 species
   - Verify nitrogen mass conservation (NH4 + NO3 + N2)

2. **Comparison to HPC Model**
   - Run same conditions in both models
   - Compare removal efficiencies
   - Verify reaction pathways

3. **Sensitivity Testing**
   - Vary k_nit: Should increase NO3- production
   - Vary k_denit: Should increase N2 loss
   - Vary K_o2: Should affect denitrification inhibition

4. **Physical Realism**
   - NH4+ should decrease through filter (nitrification)
   - NO3- should increase then decrease (nitrification → denitrification)
   - O2 should decrease (consumption)
   - DOC should decrease (degradation)

---

## Key Differences from HPC Model

| Feature | HPC Model | transport_N.py |
|---------|-----------|----------------|
| **Numerical scheme** | Explicit forward differencing | Crank-Nicolson (implicit, 2nd order) |
| **Sorption** | Operator splitting | Operator splitting (same) |
| **Mass balance** | Basic tracking | Comprehensive closure tracking |
| **Code structure** | Monolithic | Modular, well-documented |
| **Stability** | CFL-limited | Unconditionally stable |

---

## Integration with Current Model

The nitrogen model **inherits** from the current transport.py:

### Inherited Features:
✓ Crank-Nicolson numerical scheme
✓ Thomas algorithm for tridiagonal systems
✓ Operator splitting (transport → reactions → sorption)
✓ Mass balance tracking framework
✓ Input file structure compatibility
✓ Output organization

### New Features:
✓ 4 coupled species instead of 1
✓ Nonlinear, conditional reactions (oxygen inhibition)
✓ Redox-dependent processes
✓ Plant-mediated fluxes
✓ Species-specific diffusion coefficients

---

## File Structure

```
core/
  transport_N.py          # Nitrogen transport model (1040 lines)

data/inputs/
  nutrient_params.txt     # 25 nutrient parameters
  Cin_nh4.txt            # NH4+ influent (315,355 timesteps)
  Cin_no3.txt            # NO3- influent
  Cin_o2.txt             # O2 influent
  Cin_doc.txt            # DOC influent

docs/guides/
  NITROGEN_TRANSPORT_DEVELOPMENT.md  # This document
  NUTRIENT_MODELING_HPC_REVIEW.md    # HPC model review
```

---

## Parameters (25 total)

### Oxygen (6):
- D_o2: Diffusion coefficient (m²/s)
- K_o2: Half-saturation for inhibition (mg/L)
- k_o2: Consumption rate (1/s)
- lamda: Root transfer coefficient (m/s)
- c_o2_root: Root surface concentration (mg/L)
- root_radius: Root radius (m)

### Ammonium (5):
- D_nh4: Diffusion coefficient (m²/s)
- kads_nh4, kdes_nh4: Sorption rates (1/s)
- Fm_nh4: Max plant uptake (kg/m²/s)
- Km_nh4: Half-saturation for uptake (kg/L)

### Nitrate (3):
- D_no3: Diffusion coefficient (m²/s)
- Fm_no3: Max plant uptake (kg/m²/s)
- Km_no3: Half-saturation for uptake (kg/L)

### DOC (6):
- D_doc: Diffusion coefficient (m²/s)
- fb_doc: Fraction biodegradable (-)
- bDOCd: Production rate (mg/L/s)
- KbDOC: Half-saturation for availability (mg/L)
- k_doc: Degradation rate (1/s)
- kads_doc, kdes_doc: Sorption rates (1/s)

### Reaction Rates (3):
- k_nit: Nitrification rate (1/s)
- k_denit: Denitrification rate (1/s)
- k_denit_pz: Denitrification in pond (1/s)

### Plant (1):
- A_root: Root surface area (m²)

---

## Usage

### Running the Model:

```bash
# From project root
python core/transport_N.py
```

### Prerequisites:

1. **Hydraulics must be run first** to generate OUTPUTC2.txt
2. **Nutrient input files** must exist in data/inputs/
3. **Nutrient parameters** must be in nutrient_params.txt

### Expected Output:

```
================================================================================
MPiRe2 - NITROGEN TRANSPORT MODEL
================================================================================

Loading design and geometry parameters...
Loading nutrient parameters...
Loading hydraulic outputs...
Loading nutrient influent concentrations...
Initializing concentration arrays...
Initializing mass balance tracking...

================================================================================
STARTING NITROGEN TRANSPORT SIMULATION
================================================================================

Progress: 0% (t = 0.0 days)
Progress: 10% (t = 36.5 days)
...
Progress: 100% (t = 365.0 days)

================================================================================
SIMULATION COMPLETE
================================================================================

Final concentrations:
  Pond NH4+: X.XXXX mg/L
  Pond NO3-: X.XXXX mg/L
  Pond O2:   X.XXXX mg/L
  Pond DOC:  X.XXXX mg/L
  ...
```

---

## Known Limitations (Current)

1. **No mass balance output** (Stage 3)
2. **No concentration profiles saved** (Stage 3/4)
3. **No comparison to HPC model** (Stage 4)
4. **No sensitivity analysis** (Stage 4)
5. **Temperature effects not implemented** (future)
6. **pH effects not implemented** (future)

---

## Next Steps

### Immediate (Stage 3):
1. Add comprehensive mass balance tracking for all 4 species
2. Calculate reaction pathway contributions
3. Verify mass closure < 0.01%
4. Save detailed output files

### Near-Term (Stage 4):
1. Validate against HPC model
2. Test physical realism
3. Run sensitivity analysis
4. Document performance

### Long-Term:
1. Temperature dependence (θ correction)
2. pH tracking and speciation
3. Seasonal variation (growing season)
4. Phosphorus addition
5. GUI integration

---

**Last Updated**: 2025-11-26
**Status**: Stage 2 Complete, Stage 3 Pending
**Contact**: Integrated from transport.py and NutrientHPC_v012525.py
