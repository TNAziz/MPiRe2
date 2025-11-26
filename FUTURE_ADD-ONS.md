# Future Add-Ons and Enhancement Roadmap

**Purpose**: Planned enhancements and future development directions for MPiRe2

**Status**: Conceptual planning - not yet implemented

---

## Overview

This document outlines potential future enhancements to expand MPiRe2's capabilities beyond the current contaminant transport focus. These additions would enhance the model's applicability for different pollutant types, improve user accessibility, and enable integration with watershed modeling frameworks.

---

## 1. Nutrient Removal Modeling

### Current Status
- ✓ General contaminant transport (metals, organics, VOCs)
- ✓ Sorption (equilibrium and kinetic)
- ✓ Biodegradation (first-order decay)
- ✓ Volatilization
- ✗ **Nutrient-specific processes not implemented**

### Proposed Enhancement: Nitrogen Cycling

**Add nitrogen transformation processes:**

#### Nitrification
- **Process**: NH₄⁺ → NO₂⁻ → NO₃⁻ (two-step aerobic oxidation)
- **Key parameters**:
  - Nitrification rate constant (kₙᵢₜ, day⁻¹)
  - Temperature dependence (θₙᵢₜ)
  - Oxygen threshold (DO > 2 mg/L)
  - pH dependence (optimal: 7.5-8.5)
- **Implementation location**: Filter media (aerobic zone)
- **Governing equations**:
  ```
  dNH₄/dt = -kₙᵢₜ₁ · θ^(T-20) · f(DO) · f(pH) · NH₄
  dNO₂/dt = kₙᵢₜ₁ · NH₄ - kₙᵢₜ₂ · NO₂
  dNO₃/dt = kₙᵢₜ₂ · NO₂
  ```

#### Denitrification
- **Process**: NO₃⁻ → NO₂⁻ → NO → N₂O → N₂ (sequential anaerobic reduction)
- **Key parameters**:
  - Denitrification rate constant (kₐₑₙᵢₜ, day⁻¹)
  - Temperature dependence (θₐₑₙᵢₜ)
  - Oxygen threshold (DO < 0.5 mg/L)
  - Organic carbon requirement (electron donor)
- **Implementation location**: Submerged zone (anaerobic zone)
- **Governing equations**:
  ```
  dNO₃/dt = -kₐₑₙᵢₜ · θ^(T-20) · f(DO) · f(C_org) · NO₃
  ```

#### Plant Uptake
- **Process**: NH₄⁺ and NO₃⁻ assimilation by vegetation
- **Key parameters**:
  - Uptake rate (Uₙ, mg/m²/day)
  - Growing season factor (seasonal variation)
  - Nutrient concentration limitation (Monod kinetics)

#### Additional Considerations
- **Spatial zones**:
  - Aerobic filter (top layers): Nitrification dominant
  - Submerged zone (saturated): Denitrification potential
  - Internal anoxic microsites: Mixed processes
- **Mass balance**:
  - Track all N species: NH₄⁺, NO₂⁻, NO₃⁻, organic N, N₂ gas
  - Verify nitrogen mass closure
- **Temperature effects**:
  - Critical for reaction rates (use θ correction)
  - Seasonal performance variation

---

### Proposed Enhancement: Phosphorus Removal

**Add phosphorus retention mechanisms:**

#### Sorption to Media
- **Process**: PO₄³⁻ adsorption to media particles
- **Key parameters**:
  - P sorption capacity (Sₘₐₓ, mg P/kg)
  - Langmuir isotherm constants (KL, b)
  - Media composition dependence (Fe, Al, Ca content)
- **Implementation**: Extend current sorption module
- **Governing equations**:
  ```
  S = (Sₘₐₓ · b · C) / (1 + b · C)  # Langmuir isotherm
  ```

#### Precipitation
- **Process**: Formation of insoluble P minerals
- **Mechanisms**:
  - Ca-phosphate precipitation (in high-pH media)
  - Fe/Al-phosphate precipitation (acidic conditions)
  - Struvite formation (if NH₄⁺ and Mg²⁺ present)
- **Key parameters**:
  - Solubility products (Ksp)
  - pH dependence
  - Competing ion effects

#### Plant Uptake
- **Process**: P assimilation by vegetation
- **Key parameters**:
  - Uptake rate (Uₚ, mg/m²/day)
  - Tissue P content at harvest

#### Media-Specific Enhancements
- **Amended media types**:
  - **Iron filings**: Enhanced P sorption via Fe(OH)₃ surfaces
  - **Steel slag**: High Ca for precipitation
  - **Water treatment residuals (WTR)**: High Al/Fe oxides
- **Capacity tracking**:
  - Monitor cumulative P loading
  - Predict breakthrough based on Sₘₐₓ
  - Alert when capacity approaches saturation

---

### Implementation Requirements

**New input files:**
- `data/inputs/nutrients.txt` - N/P species concentrations
- `data/inputs/nutrient_params.txt` - Reaction rate constants

**New output files:**
- `outputs/nitrogen_balance.csv` - NH₄, NO₂, NO₃, N₂ mass tracking
- `outputs/phosphorus_balance.csv` - PO₄, sorbed P, precipitated P
- `outputs/nutrient_profiles.csv` - Depth-resolved nutrient profiles

**Model modifications:**
- Extend transport equations for multiple coupled species
- Add redox zonation (aerobic/anoxic/anaerobic layers)
- Temperature tracking (affects all reaction rates)
- pH tracking (affects speciation and reactions)

**Validation data needs:**
- Nutrient concentration time series (influent/effluent)
- Temperature time series
- Media analysis (P capacity, Fe/Al content)
- Plant biomass and tissue nutrient content

---

## 2. Case Manager Front-End

### Current Status
- ✗ **Manual input file editing required**
- ✗ **No graphical user interface**
- ✗ **Limited accessibility for non-programmers**

### Proposed Enhancement: Web-Based GUI

**Develop a user-friendly interface for model setup and execution:**

#### Input Management
- **Hydrograph editor**:
  - Upload CSV files or paste data
  - Visual preview of inflow time series
  - Unit conversion (L/s ↔ m³/s ↔ cfs)
  - Temporal resampling tools
- **Pollutograph editor**:
  - Multiple contaminant species
  - Event mean concentration (EMC) calculator
  - First flush patterns
  - Background concentration settings
- **Design parameters**:
  - Interactive cell geometry builder
  - Media property selector (predefined media types)
  - Visual pond/filter/SZ schematic
  - Parameter range validation

#### Scenario Management
- **Project organization**:
  - Create/save/load project files
  - Multiple scenario comparison
  - Parameter sets library
- **Batch simulation**:
  - Queue multiple runs
  - Progress monitoring
  - Result comparison matrix

#### Visualization Dashboard
- **Real-time plotting**:
  - Hydrograph (influent vs. effluent)
  - Pollutograph (concentration time series)
  - Mass balance pie charts
  - Water balance Sankey diagrams
- **Export options**:
  - High-resolution figures (PNG, SVG, PDF)
  - Data tables (CSV, Excel)
  - Summary reports (PDF)

---

### Technical Implementation

**Technology stack options:**

1. **Web-based (Python + Flask/Django)**
   - Backend: Flask/Django server
   - Frontend: React or Vue.js
   - Visualization: Plotly or D3.js
   - **Pros**: Platform-independent, modern UI, easy updates
   - **Cons**: Requires server setup, internet dependency (unless local)

2. **Desktop application (Python + Qt)**
   - Framework: PyQt5 or PySide6
   - Visualization: Matplotlib embedded
   - **Pros**: Standalone executable, no internet needed, native performance
   - **Cons**: Platform-specific builds, larger file size

3. **Jupyter-based (Python + Voilà)**
   - Framework: Jupyter notebooks + Voilà dashboards
   - Widgets: ipywidgets for interactivity
   - **Pros**: Minimal development, leverage existing Python ecosystem
   - **Cons**: Less polished UI, requires Python installation

**Recommended approach**: Start with web-based (Flask + React) for maximum accessibility

---

### Feature Roadmap

**Phase 1: Basic Interface**
- [ ] Input file upload (hydrograph, pollutograph, design)
- [ ] Visual parameter editor
- [ ] Run simulation button
- [ ] View output plots

**Phase 2: Advanced Features**
- [ ] Scenario comparison
- [ ] Sensitivity analysis launcher
- [ ] Interactive plot zoom/pan
- [ ] Export functionality

**Phase 3: Professional Tools**
- [ ] Project database (store all runs)
- [ ] Calibration wizard (auto-fit to observed data)
- [ ] Uncertainty quantification (Monte Carlo integration)
- [ ] Report generator (automated PDF summaries)

---

## 3. EPA SWMM Integration

### Current Status
- ✗ **Standalone model only**
- ✗ **No watershed-scale coupling**
- ✗ **Manual hydrograph/pollutograph preparation**

### Proposed Enhancement: SWMM-to-MPiRe2 Connector

**Enable direct integration with EPA Storm Water Management Model (SWMM):**

#### Use Case
Urban stormwater modeling workflow:
1. **SWMM**: Watershed hydrology and routing
   - Subcatchment runoff generation
   - Pipe network hydraulics
   - Pollutant buildup/washoff
2. **MPiRe2**: Detailed bioretention treatment
   - Fine-scale contaminant fate processes
   - Media-specific removal mechanisms
   - Long-term capacity tracking

#### Integration Approach

**Option 1: File-Based Coupling (Simple)**
- **Workflow**:
  1. Run SWMM model to generate runoff at LID location
  2. Export SWMM results to MPiRe2-compatible format
  3. Run MPiRe2 with SWMM-derived inputs
  4. Post-process results
- **Implementation**:
  - Python script to parse SWMM output files
  - Automatic format conversion (SWMM units → MPiRe2 units)
  - Time series alignment and resampling
- **Pros**: No code changes to either model, flexible
- **Cons**: Manual workflow, no real-time feedback

**Option 2: API-Based Coupling (Advanced)**
- **Workflow**:
  1. Call SWMM engine via PySWMM Python library
  2. Extract node/link flows at each timestep
  3. Pass flows to MPiRe2 as boundary conditions
  4. Return treated effluent to SWMM network
- **Implementation**:
  - Use PySWMM for programmatic SWMM control
  - Timestep synchronization between models
  - Bidirectional data exchange
- **Pros**: Seamless integration, dynamic feedback
- **Cons**: Complex implementation, tight coupling

**Option 3: SWMM-LID Override (Hybrid)**
- **Workflow**:
  1. Define bioretention cell in SWMM as generic LID
  2. Use SWMM's built-in LID routing for hydraulics
  3. Extract LID inflow/outflow from SWMM
  4. Run MPiRe2 offline for detailed contaminant fate
  5. Compare SWMM-LID vs. MPiRe2 treatment predictions
- **Implementation**:
  - SWMM handles watershed hydrology
  - MPiRe2 provides enhanced treatment simulation
  - Results comparison to validate SWMM-LID assumptions
- **Pros**: Leverages SWMM strengths, adds MPiRe2 detail
- **Cons**: Separate model runs, manual result merging

---

### Technical Details

#### Data Exchange Format
**SWMM outputs needed by MPiRe2:**
- Inflow hydrograph (m³/s or L/s, dt = user-defined)
- Pollutant concentrations (mg/L for each species)
- Rainfall time series (for PET calculations)

**SWMM output file parsing:**
```python
import swmm.toolkit as swmm

# Open SWMM output file
swmm.open("watershed_model.out")

# Extract node inflow time series
node_id = "BRC_Inlet"  # Bioretention inlet node
times, flows = swmm.get_series('NODE', node_id, 'INFLOW')

# Extract pollutant concentrations
pollutant_name = "Copper"
times, concs = swmm.get_series('NODE', node_id, pollutant_name)

# Format for MPiRe2
write_mpire_hydrograph(times, flows, "data/inputs/hydrograph_swmm.txt")
write_mpire_pollutograph(times, concs, "data/inputs/Cin_swmm.txt")
```

#### Unit Conversions
| SWMM Default | MPiRe2 Required | Conversion |
|--------------|-----------------|------------|
| Flow: CFS (ft³/s) | m³/s | × 0.028317 |
| Concentration: mg/L | mg/L | × 1.0 (no conversion) |
| Time: hours or minutes | seconds | × 3600 or × 60 |
| Rainfall: in/hr | m/s | × 7.056e-6 |

---

### Integration Workflow Example

**Scenario**: Model a bioretention cell treating runoff from a 5-acre commercial parking lot

**Step 1**: Build SWMM watershed model
- Define subcatchment (5 acres, 90% impervious)
- Route runoff to bioretention inlet node
- Specify pollutants (TSS, Copper, Zinc)

**Step 2**: Run SWMM to generate boundary conditions
```bash
# Run SWMM model
swmm5 parking_lot.inp parking_lot.rpt parking_lot.out

# Extract bioretention inflow
python extract_swmm_bc.py --node BRC_Inlet --output data/inputs/
```

**Step 3**: Configure MPiRe2 with SWMM-derived inputs
```bash
# Verify input files created
ls data/inputs/
# hydrograph_swmm.txt  (from SWMM node inflow)
# Cin_swmm_Copper.txt  (from SWMM pollutant routing)
```

**Step 4**: Run MPiRe2 for detailed treatment simulation
```bash
python core/hydraulics.py
python core/transport.py
```

**Step 5**: Compare results
- SWMM-LID prediction: Simple removal curve
- MPiRe2 prediction: Mechanistic fate (sorption, biodegradation, overflow)
- Evaluate: Does SWMM-LID adequately capture performance?

---

### Implementation Priorities

**Phase 1: Basic File Exchange** (Low effort, high value)
- [ ] Create SWMM output parser script
- [ ] Automatic unit conversion
- [ ] Validate format compatibility
- [ ] Document workflow in user guide

**Phase 2: PySWMM Integration** (Medium effort)
- [ ] Develop Python wrapper for SWMM→MPiRe2 calls
- [ ] Timestep synchronization
- [ ] Batch processing for multiple LID locations
- [ ] Error handling and logging

**Phase 3: Bidirectional Coupling** (High effort)
- [ ] Return MPiRe2 effluent to SWMM network
- [ ] Dynamic feedback (if treatment capacity exceeded)
- [ ] Joint calibration framework
- [ ] Performance benchmarking

---

## 4. Additional Future Enhancements

### Short-Term (< 1 year)
- **Multi-layer media**: Different media properties by depth
- **Clogging model**: Reduce Ks over time based on TSS accumulation
- **Plant evapotranspiration**: Dynamic ET based on vegetation type
- **Winter operation**: Freeze-thaw effects, reduced biological activity

### Medium-Term (1-3 years)
- **3D spatial heterogeneity**: Horizontal flow variations
- **Microbial community dynamics**: Nitrifier/denitrifier populations
- **Aging effects**: Media degradation, foc decline over decades
- **Maintenance optimization**: Predict when media replacement needed

### Long-Term (3+ years)
- **Machine learning emulator**: Fast surrogate model for Monte Carlo
- **Multi-objective optimization**: Trade-offs between cost, performance, footprint
- **Climate change scenarios**: Future precipitation patterns
- **Life cycle assessment integration**: Environmental footprint beyond treatment

---

## Contributing

Interested in implementing any of these features? See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

**Contact**: Submit feature requests via GitHub Issues

---

## References

### Nutrient Removal
- EPA (2021). *Stormwater Best Management Practices: Bioretention*
- Hunt et al. (2012). *Nitrogen removal in bioretention*. *Water Environment Research*, 84(1), 3-11.
- Li & Davis (2014). *Phosphorus retention in bioretention media*. *Environmental Science & Technology*, 48(8), 4519-4527.

### SWMM Integration
- EPA (2015). *Storm Water Management Model User's Manual Version 5.1*
- Rossman (2015). *SWMM Reference Manual Volume II - Hydraulics*
- McDonnell et al. (2020). *PySWMM: Python wrapper for SWMM5*

### Bioretention Modeling
- Randelovic et al. (2016). *Multi-phase reactive transport model for bioretention*. *Water Research*, 95, 217-228.
- Gülbaz & Kazezyılmaz-Alhan (2017). *Experimental investigation on heavy metal removal in bioretention*. *Journal of Environmental Management*, 202, 528-538.

---

**Document Status**: Living document - updated as new enhancement ideas emerge

**Last Updated**: 2025-11-25
