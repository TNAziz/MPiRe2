# MPiRe2 Code Architecture Review

## Overview

This repository contains a **bioretention cell hydraulic and water quality modeling system**. The model simulates how stormwater flows through and is treated by a bioretention cell (rain garden), including both hydraulic behavior and contaminant transport/removal.

## Core Model Files

### 1. **hydraulics.py** (625 lines)
**Purpose**: Simulates water movement through the bioretention system

**What it does**:
- Solves water balance equations for three interconnected zones:
  - **Pond** (surface ponding area)
  - **Filter** (porous media with vegetation)
  - **Submerged Zone** (saturated zone at the bottom)

**Key Components**:

#### Input Files Read:
- `hydrograph_resampled.txt` - Inflow time series (m³/s)
- `PET.txt` - Potential evapotranspiration data
- `koeficijenti.txt` - Hydraulic coefficients
- `design.txt` - System geometry (areas, depths, weir parameters)
- `koef.txt` - Additional coefficients

#### Water Flow Calculations:
1. **Pond flows** (lines 525-534):
   - `Qpf` - Percolation from pond to filter
   - `Qinfp` - Infiltration from pond to surrounding soil
   - `Qover` - Overflow (using weir equation)

2. **Filter flows** (lines 538-546):
   - `Qfs` - Flow from filter to submerged zone
   - `Qet` - Evapotranspiration from filter
   - `Qhc` - Capillary rise from submerged zone to filter
   - Tracks moisture content `s` (saturation level)

3. **Submerged zone flows** (lines 550-553):
   - `Qpipe` - Underdrain pipe outflow
   - `Qinfsz` - Infiltration to native soil

#### Key Functions:
- `regulaBIOR()` (lines 249-327): Regula-falsi method to solve pond water balance implicitly
- `cQpf()`, `cQfs()`, etc.: Calculate individual flow components based on hydraulic head, permeability, and moisture conditions
- `biorHV()`, `biorVH()`: Convert between volume and depth in pond

#### Output:
- `OUTPUTC2.txt` - Complete time series of all flows and water levels

---

### 2. **transport.py** (697 lines)
**Purpose**: Simulates contaminant fate and transport through the bioretention system

**What it does**:
- Reads hydraulic results from `hydraulics.py`
- Solves advection-dispersion-reaction equations for contaminant transport
- Tracks dissolved and sorbed contaminant phases
- Accounts for biodegradation, volatilization, and sorption

**Key Components**:

#### Numerical Method: **Crank-Nicolson Implicit Scheme**
- Second-order accurate in time and space
- Unconditionally stable (unlike explicit schemes)
- Uses **operator splitting** for complex reactions

#### Input Files Read:
- `OUTPUTC2.txt` - Hydraulic results from hydraulics.py
- `Cin.txt` - Influent contaminant concentration time series
- `contam.txt` - Contaminant properties (Kd, half-life, volatilization rate)
- `koef.txt`, `geom.txt`, `design.txt` - System parameters

#### Transport Processes Modeled:

1. **Pond concentration** (lines 263-299):
   - Mixing tank equation with inflow/outflow
   - **Stability check** (lines 269-276): Prevents numerical instability when pond is very shallow
   - Volatilization loss (exponential decay)

2. **Filter transport** (lines 334-486):
   - Discretized into `n` vertical cells (1D column)
   - Uses **Thomas algorithm** (lines 12-35) to solve tridiagonal system
   - **Two-step operator splitting**:
     - **Step 1**: Transport (advection-dispersion-biodegradation)
     - **Step 2**: Sorption (kinetic or equilibrium)

3. **Sorption modeling** (lines 410-486):
   - **Adaptive sorption model** based on retardation factor R = 1 + (ρ·fe·Kd)/n
   - If R > 10: Uses **equilibrium sorption** (instantaneous)
   - If R ≤ 10: Uses **kinetic sorption** with implicit solution
   - Tracks both dissolved (cf) and sorbed (skp) concentrations

4. **Submerged zone** (lines 488-562):
   - Similar operator splitting approach
   - Equilibrium or kinetic sorption based on model selection

#### Mass Balance Tracking (lines 228-567):
- Comprehensive tracking of:
  - Mass in/out through all pathways
  - Biodegradation (first-order decay)
  - Volatilization from pond
  - Storage in dissolved and sorbed phases
- **Two calculation methods**:
  - Concentration-based (can underflow for high Kd)
  - **Closure-based** (cumulative mass flows - more accurate)

#### Output Files:
- `outC.txt` - Concentration in submerged zone (mg/L)
- `outM.txt` - Mass flux in underdrain (mg/s)
- `outCpond.txt` - Pond concentration (debugging)

---

## Key Design Features

### 1. **Stability Fixes** (Critical!)
**Location**: `transport.py` lines 263-276

The code includes a critical fix for numerical instability:
- When pond depth is very shallow (hp → 0), explicit schemes can become unstable
- **Solution**: Check if pond volume > minimum volume for stable Courant number
- If unstable: Use instantaneous passthrough instead of mixing equation
- **Result**: Mass balance error reduced from 18% to ~1.5%

### 2. **Adaptive Sorption Model**
**Location**: `transport.py` lines 155-196

Automatically selects between:
- **Equilibrium sorption** (R > 10): Faster, more accurate for high sorption
- **Kinetic sorption** (R ≤ 10): Captures non-equilibrium dynamics

### 3. **Implicit Numerical Schemes**
- Hydraulics: Uses **regula-falsi** (implicit root finding) for pond water balance
- Transport: Uses **Crank-Nicolson** (implicit) + **Thomas algorithm** for stability

### 4. **Operator Splitting**
**Location**: `transport.py` lines 334-486

Separates complex coupled processes:
1. First solve transport (advection-dispersion-biodegradation)
2. Then solve sorption (kinetic exchange between dissolved and sorbed phases)
3. Allows stable implicit treatment of each process separately

---

## Data Flow

```
Input Files                   Hydraulics Model              Transport Model              Output Files
────────────                  ────────────────              ───────────────              ────────────
hydrograph.txt      ──────>
PET.txt             ──────>   hydraulics.py      ───>      OUTPUTC2.txt    ───>
design.txt          ──────>   (Water balance)
koef.txt            ──────>

Cin.txt             ──────────────────────────>            transport.py     ───>       outC.txt
contam.txt          ──────────────────────────>            (Contaminant              outM.txt
                                                            transport)                 outCpond.txt
```

---

## Supporting Files

### Helper Module:
- **project_paths.py**: Centralizes file path management for inputs/outputs

### Analysis Scripts (Root Directory):
- `analyze_sensitivity_results.py` - Sensitivity analysis
- `estimate_20year_capacity.py` - Long-term sorption capacity analysis
- `comprehensive_mass_tracking.py` - Detailed mass balance tracking
- `investigate_55_percent_error.py` - Diagnostic tool for mass balance errors
- Various debugging scripts (`debug_*.py`, `verify_*.py`)

### Testing Directory:
Contains validation tests, comparison scripts, and diagnostic tools:
- Conservative tracer tests
- Stability criterion analysis
- Parameter sweep tools
- Comparison between numerical schemes (Crank-Nicolson vs others)

---

## Model Assumptions & Limitations

### Assumptions:
1. **1D vertical transport** in filter (no lateral dispersion)
2. **Uniform properties** within each vertical cell
3. **Instantaneous mixing** in pond (CSTR approximation)
4. **First-order biodegradation** kinetics
5. **Linear sorption** (Freundlich with n=1)

### Known Limitations (Documented):
1. **Optimistic bias** - Model may overestimate long-term performance
   - See: `MODEL_ASSUMPTIONS_OPTIMISTIC_BIAS.md`
2. **Nutrient removal** - Does NOT properly model nutrient transformations
   - See: `NUTRIENT_REMOVAL_LIMITATIONS.md`
3. **Sorption capacity** - Filter media has finite capacity that saturates over time
   - See: `SORPTION_CAPACITY_LIMITATIONS.md`

---

## Numerical Stability Criteria

### Courant Number (Advection):
- Co = V·dt/dz < 1 (preferably < 0.5)
- Checked in pond stability fix

### Peclet Number (Dispersion):
- Pe = V·dz/D < 2 for accurate dispersion

### Retardation Stability:
- Implicit kinetic sorption is stable for all R
- Equilibrium sorption used when R > 10 for better accuracy

---

## Code Quality Observations

### Strengths:
✅ **Well-documented fixes**: Recent improvements are thoroughly documented
✅ **Comprehensive validation**: Extensive testing framework
✅ **Mass balance tracking**: Rigorous accounting of all mass flows
✅ **Numerical stability**: Critical fixes implemented and validated
✅ **Modular design**: Separation of hydraulics and transport models

### Areas for Potential Improvement:
⚠️ **Code organization**: Some functions are very long (regulaBIOR is 79 lines)
⚠️ **Magic numbers**: Some hardcoded values (e.g., CUTT threshold on line 213)
⚠️ **Comments**: Original code has sparse comments (improvements added recently)
⚠️ **Unit tests**: Testing is primarily integration tests, not unit tests
⚠️ **Code duplication**: Similar calculations for filter and submerged zone

### Performance:
- Both models use vectorized numpy operations where possible
- Simulation speed is reasonable for typical time series lengths
- No obvious performance bottlenecks identified

---

## Execution Instructions

1. **Run hydraulic simulation**:
   ```bash
   python hydraulics.py
   ```
   - Generates `outputs/OUTPUTC2.txt`

2. **Run transport simulation**:
   ```bash
   python transport.py
   ```
   - Requires `OUTPUTC2.txt` from step 1
   - Generates `outC.txt`, `outM.txt`, `outCpond.txt`

3. **Validate results**:
   ```bash
   python testing/test_fixed_model_with_tracer.py
   ```

---

## Recent Development History

Based on commit messages and documentation:
- **Critical stability fix** (November 2025): Fixed pond concentration instability
- **Sorption model improvements**: Added equilibrium sorption for high Kd
- **Mass balance tracking**: Enhanced cumulative mass flow tracking
- **20-year capacity analysis**: Long-term performance evaluation
- **Comprehensive testing**: Validation framework development

---

## Summary

This is a **mature, scientifically rigorous model** for bioretention cell performance. The code shows evidence of careful numerical analysis, extensive validation, and iterative improvement. The recent stability fixes and comprehensive documentation demonstrate a commitment to accuracy and reproducibility.

The model is suitable for:
- Research on bioretention hydraulics and pollutant removal
- Design optimization studies
- Sensitivity analysis of design parameters
- Long-term performance prediction (with documented limitations)

**Key Takeaway**: This is production-quality research code with strong numerical foundations, comprehensive validation, and honest documentation of limitations.
