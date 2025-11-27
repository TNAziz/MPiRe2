# Nutrient Modeling Files - HPC Review

**Location**: `hpc/` folder
**Purpose**: Nitrogen and phosphorus fate modeling for bioretention Monte Carlo simulations
**Status**: HPC-ready for cluster computing

---

## Overview

The nutrient modeling files extend MPiRe2 to simulate **nitrogen and phosphorus cycling** in bioretention cells, including:
- **Nitrification** (NH₄⁺ → NO₃⁻)
- **Denitrification** (NO₃⁻ → N₂)
- **Plant uptake** (NH₄⁺ and NO₃⁻)
- **Organic carbon dynamics** (DOC biodegradation)
- **Sorption** (NH₄⁺ and DOC to media)
- **Oxygen consumption**

This represents a **significant enhancement** beyond the base contaminant transport model.

---

## Files

### 1. **NutrientHPC_v012525.py** (665 lines)

**Purpose**: Core nutrient fate model - nitrogen cycling and dissolved oxygen dynamics

**Key Features**:

#### Nitrogen Transformations:
```python
def fRf_nh4(i, C_nh4, k_nit, Fm_nh4, Km_nh4, A_root, V_l):
    """
    NH4+ reaction term:
    - Nitrification: NH4+ → NO3- (consumes O2)
    - Plant uptake: Monod kinetics
    """
    R_nit = -k_nit * C_nh4
    PU = -(Fm_nh4 * C_nh4 / (Km_nh4 + C_nh4)) * A_root / V_l
    return R_nit + PU
```

```python
def fRf_no3(i, C_nh4_tminus1, k_nit, c_o2_i, K_o2, ...):
    """
    NO3- reaction term:
    - Nitrification: NH4+ → NO3- (produces NO3-)
    - Denitrification: NO3- → N2 (anoxic, needs DOC)
    - Plant uptake: Monod kinetics
    """
    R_nit = k_nit * C_nh4_tminus1

    if c_o2_i > 0:
        Of = K_o2 / (K_o2 + c_o2_i)  # Oxygen inhibition factor
        bDOCf = (c_doc + bDOCd*dt) / (c_doc + bDOCd*dt + KbDOC)  # DOC availability
        R_denit = -k_denit * Of * bDOCf * c_no3

    PU = -(Fm_no3 * c_no3 / (Km_no3 + c_no3)) * A_root / V_l

    return R_nit + R_denit + PU
```

#### Oxygen Dynamics:
```python
def fRf_o2(i, C_o2_tminus1, C_nh4_iminus1, k_o2, k_nit, ...):
    """
    O2 reaction term:
    - Respiration: -k_o2 * C_o2
    - Nitrification consumption: -2 * k_nit * C_nh4 (2 mol O2 per mol NH4)
    - Plant root oxygen release: lambda * (C_o2_root - C_o2)
    """
    R_o2 = -k_o2 * C_o2_tminus1 - 2 * k_nit * C_nh4_iminus1

    if C_o2_tminus1 > C_o2_root:
        PU = lamda * (C_o2_root - C_o2_tminus1) / root_radius
    else:
        PU = 0.0

    return R_o2 + PU
```

#### Dissolved Organic Carbon (DOC):
```python
def fRf_doc(i, C_doc_tminus1, k_doc):
    """
    DOC degradation (electron donor for denitrification)
    """
    return -k_doc * C_doc_tminus1

def fbDOCd(i, bDOCd):
    """
    Biodegradable DOC production rate
    """
    return bDOCd
```

#### Sorption Processes:
```python
def fsorp(k_ads, k_des, cl, cs, V_l, V_s, ro, i):
    """
    Kinetic sorption for NH4+ and DOC
    - Adsorption: liquid → solid phase
    - Desorption: solid → liquid phase
    """
    R_ads = -k_ads * cl * V_l
    R_des = k_des * cs * V_s * ro
    return R_ads + R_des
```

**Numerical Methods**:
- Same advection-dispersion framework as contaminant transport
- Central differencing for spatial derivatives
- Backward time stepping for stability
- Peclet number checks (`get_Pe()`)

**Compartments Modeled**:
1. **Pond** - Mixing reservoir
2. **Filter** - Multi-layer (n cells) with reactions
3. **Submerged zone** - Saturated storage zone

---

### 2. **MPiRe BRC MC Nutrient_052925.py** (415 lines)

**Purpose**: Monte Carlo runner for nutrient parameter uncertainty analysis

**Key Features**:

#### Structure:
```python
def run(dir, MCIndex, JobName):
    """
    Run single nutrient simulation for Monte Carlo

    Inputs:
    - dir: Working directory
    - MCIndex: Index for parameter sampling
    - JobName: Identifier for this run
    """
```

#### Parameter Sources:
1. **Hydraulic parameters**: `MPiRe Parameters Input.xlsx` (shared with contaminant model)
2. **Nutrient parameters**: `Nutrient Model Input.xlsx` (new, media-specific)
3. **Monte Carlo samples**: `MCNutrientStartingConditions2.csv`

#### Species Tracked:
- **O₂** (dissolved oxygen)
- **NH₄⁺** (ammonium)
- **NO₃⁻** (nitrate)
- **DOC** (dissolved organic carbon)

#### Workflow:
1. Load hydraulic conditions from `Hydro.run()`
2. For each media type:
   - Extract nutrient parameters
   - Run `Nut.run()` for nutrient fate
   - Calculate removal efficiencies
3. Save results to CSV

#### Output Metrics:
- Influent/effluent concentrations
- Removal efficiency (%)
- Mass balance errors
- Pathway breakdowns (plant uptake, nitrification, denitrification, sorption)

---

### 3. **Nutrient Model Input.xlsx** (34 KB)

**Purpose**: Media-specific nutrient transformation parameters

**Structure**: 6 sheets (one per media type)
- Base
- Biochar
- GAC
- Zeolite
- Iron Filings
- Wood Chips

**Parameters** (38 total per media):

| Parameter | Unit | Description |
|-----------|------|-------------|
| **Oxygen** | | |
| `D_o2` | m²/s | O₂ diffusion coefficient |
| `K_o2` | mg/L | Half-saturation constant for O₂ inhibition |
| `k_o2` | 1/s | O₂ consumption rate (respiration) |
| `lamda` | m/s | Root oxygen transfer coefficient |
| `c_o2_root` | mg/L | Root surface O₂ concentration |
| **Ammonium** | | |
| `D_nh4` | m²/s | NH₄⁺ diffusion coefficient |
| `kads_nh4` | 1/s | NH₄⁺ adsorption rate |
| `kdes_nh4` | 1/s | NH₄⁺ desorption rate |
| `Fm_nh4` | kg/m²/s | Max NH₄⁺ plant uptake rate |
| `Km_nh4` | kg/L | Half-saturation for NH₄⁺ uptake (Monod) |
| **Nitrate** | | |
| `D_no3` | m²/s | NO₃⁻ diffusion coefficient |
| `Fm_no3` | kg/m²/s | Max NO₃⁻ plant uptake rate |
| `Km_no3` | kg/L | Half-saturation for NO₃⁻ uptake (Monod) |
| **DOC** | | |
| `D_doc` | m²/s | DOC diffusion coefficient |
| `fb_doc` | - | Fraction biodegradable DOC |
| `bDOCd` | mg/L/s | Biodegradable DOC production rate |
| `KbDOC` | mg/L | Half-saturation for DOC availability |
| `k_doc` | 1/s | DOC degradation rate |
| `kads_doc` | 1/s | DOC adsorption rate |
| `kdes_doc` | 1/s | DOC desorption rate |
| **Reaction Rates** | | |
| `k_nit` | 1/s | Nitrification rate (NH₄⁺ → NO₃⁻) |
| `k_denit` | 1/s | Denitrification rate (NO₃⁻ → N₂) |
| `k_denit_pz` | 1/s | Denitrification rate in pond zone |

**Example values (Base media)**:
- `k_nit`: Variable (user-defined, typically 0.001-0.1 1/s)
- `k_denit`: Variable (typically 0.0001-0.01 1/s)
- `Fm_nh4`: 7×10⁻¹⁰ kg/m²/s (plant uptake)
- `K_o2`: 2.18 mg/L (oxygen half-saturation)

---

### 4. **Nut_array_submit.sh** & **Nutsubmit.sh**

**Purpose**: Job submission scripts for HPC cluster

**Nut_array_submit.sh**:
```bash
#!/bin/bash
#SBATCH --job-name=nutrient_mc
#SBATCH --array=1-10000         # Monte Carlo array size
#SBATCH --time=02:00:00
#SBATCH --mem=4G
#SBATCH --cpus-per-task=1

python "MPiRe BRC MC Nutrient_052925.py" ${SLURM_ARRAY_TASK_ID}
```

Enables parallel execution of thousands of nutrient simulations on HPC cluster.

---

## Scientific Basis

### Nitrogen Cycle Modeled:

```
             Influent NH₄⁺
                  ↓
         ┌────────┴─────────┐
         │                  │
    Plant Uptake      Nitrification
         │            (aerobic, -2O₂)
         │                  ↓
         │           Influent NO₃⁻
         │                  ↓
         │         ┌────────┴─────────┐
         │         │                  │
         │    Plant Uptake    Denitrification
         │         │         (anoxic, +DOC)
         │         │                  ↓
         ↓         ↓                 N₂↑
    Biomass    Biomass           (gas loss)
```

### Key Processes:

1. **Nitrification** (aerobic):
   - NH₄⁺ + 2O₂ → NO₃⁻ + H₂O + 2H⁺
   - Rate: `k_nit * C_nh4`
   - Requires oxygen (aerobic zone only)

2. **Denitrification** (anoxic):
   - NO₃⁻ + DOC → N₂ + CO₂ + H₂O
   - Rate: `k_denit * Of * bDOCf * C_no3`
   - Oxygen inhibition factor: `Of = K_o2 / (K_o2 + C_o2)`
   - Requires organic carbon (electron donor)

3. **Plant Uptake** (Monod kinetics):
   - NH₄⁺: `Fm_nh4 * C_nh4 / (Km_nh4 + C_nh4)`
   - NO₃⁻: `Fm_no3 * C_no3 / (Km_no3 + C_no3)`
   - Removes nutrients to biomass

4. **Sorption** (kinetic):
   - NH₄⁺ adsorption to media (cation exchange)
   - DOC adsorption to organic matter

---

## Comparison to Base Model

### Base MPiRe2 (Contaminant Transport):
- **Species**: Generic contaminant (C)
- **Processes**: Sorption, biodegradation, volatilization
- **Complexity**: Single species, linear processes

### Nutrient Extension:
- **Species**: O₂, NH₄⁺, NO₃⁻, DOC (4 coupled species)
- **Processes**: Nitrification, denitrification, plant uptake, sorption, respiration
- **Complexity**: Coupled multi-species reactions with redox conditions
- **New physics**:
  - Oxygen-limited reactions
  - Anoxic zone denitrification
  - Plant-mediated processes
  - Organic carbon as electron donor

**Equations are COUPLED**:
- Nitrification consumes O₂ and NH₄⁺, produces NO₃⁻
- Denitrification consumes O₂ (inhibition), NO₃⁻, and DOC
- Plant uptake competes for NH₄⁺ and NO₃⁻

---

## Use Cases

### Monte Carlo Uncertainty Analysis:
1. Sample nutrient parameters from distributions
2. Run 1000s of simulations on HPC cluster
3. Quantify uncertainty in:
   - NH₄⁺ removal efficiency
   - NO₃⁻ removal efficiency
   - Denitrification effectiveness
   - Plant uptake contribution

### Media Comparison:
- Test 6 media types for nutrient removal
- Identify best media for:
  - Nitrification (Base vs. Biochar)
  - Denitrification (Wood Chips with high DOC)
  - Ion exchange (Zeolite for NH₄⁺)

### Design Optimization:
- Evaluate submerged zone depth for denitrification
- Optimize filter depth for nitrification
- Balance aerobic/anoxic zones

---

## Integration with Main Repository

### Current Status:
- **Location**: `hpc/` folder (HPC-specific implementations)
- **Separation**: Nutrient model is separate from main `core/` transport model
- **Purpose**: Monte Carlo uncertainty analysis on cluster

### Differences from `core/` Models:

| Feature | core/ | hpc/ Nutrient |
|---------|-------|---------------|
| **Species** | Single contaminant | 4 coupled (O₂, NH₄, NO₃, DOC) |
| **Reactions** | Biodegradation, sorption | Nitrification, denitrification, plant uptake |
| **Complexity** | Linear | Nonlinear, redox-dependent |
| **Purpose** | General contaminant | Nitrogen cycling |
| **Environment** | Local runs | HPC cluster |

### Potential Future Integration:

To integrate nutrient modeling into the main repository:

1. **Create** `core/nutrients.py` - Port nutrient model from HPC
2. **Add** nutrient-specific input files to `data/inputs/`
3. **Extend** `analysis/` scripts for nutrient sensitivity
4. **Document** in `docs/guides/NUTRIENT_MODELING_GUIDE.md`

This would enable **local nutrient simulations** without HPC cluster access.

---

## Validation Needs

The nutrient model should be validated against:
1. **Field data**: NH₄⁺ and NO₃⁻ influent/effluent measurements
2. **Literature benchmarks**: Typical bioretention nitrification/denitrification rates
3. **Mass balance**: N-species conservation
4. **Sensitivity**: Identify most influential parameters

**Key metrics**:
- NH₄⁺ removal efficiency (target: >70%)
- NO₃⁻ production vs. removal (balance nitrification/denitrification)
- N₂ gas loss estimate (denitrification effectiveness)

---

## Relation to FUTURE_ADD-ONS.md

**Good news**: The nutrient modeling functionality described in [FUTURE_ADD-ONS.md](../../FUTURE_ADD-ONS.md) as "future work" **already exists** in these HPC files!

### Already Implemented:
✅ Nitrification (NH₄⁺ → NO₃⁻)
✅ Denitrification (NO₃⁻ → N₂)
✅ Plant uptake (Monod kinetics)
✅ Oxygen dynamics
✅ DOC as electron donor
✅ Kinetic sorption for NH₄⁺

### Still Needed (from FUTURE_ADD-ONS):
❌ Phosphorus removal (precipitation, sorption)
❌ Temperature dependence (θ correction for rates)
❌ pH tracking (affects speciation)
❌ Seasonal variation (growing season factor)

---

## Recommendations

### Short-Term:
1. **Document** nutrient model parameters in main `docs/guides/`
2. **Test** nutrient model with known benchmark cases
3. **Validate** against field data if available

### Medium-Term:
1. **Port** nutrient model from `hpc/` to `core/nutrients.py`
2. **Create** nutrient parameter database similar to contaminant database
3. **Add** nutrient test cases to `analysis/` scripts

### Long-Term:
1. **Couple** nutrient and contaminant models (metal-phosphate precipitation)
2. **Add** phosphorus cycle
3. **Implement** temperature and pH tracking
4. **Develop** GUI for nutrient scenario testing

---

## Summary

The nutrient modeling files in `hpc/` represent a **sophisticated extension** of MPiRe2 for **nitrogen cycling** in bioretention cells. Key features:

- **4 coupled species**: O₂, NH₄⁺, NO₃⁻, DOC
- **Complex reactions**: Nitrification, denitrification, plant uptake
- **Redox-dependent**: Oxygen inhibition of denitrification
- **Media-specific**: 6 media types with unique parameters
- **HPC-ready**: Monte Carlo uncertainty quantification

This goes **far beyond** the base contaminant transport model and addresses a critical need for nutrient removal prediction in green infrastructure design.

---

**Last Updated**: 2025-11-26
**Reviewed By**: Claude (AI Assistant)
