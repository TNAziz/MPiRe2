# Hydraulic Conditions for Contaminant Sensitivity Analysis

## Overview

The contaminant sensitivity analysis uses **real stormwater data from 2018** representing a full year of operation with actual storm events and dry periods.

---

## Simulation Conditions

### Temporal Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| **Duration** | 365.0 days | 1 full year |
| **Timestep (dt)** | 100 seconds | Numerical integration interval |
| **Total timesteps** | 315,355 | Entire simulation |
| **Data source** | 2018 field monitoring | Real stormwater runoff and pollutographs |

---

## Hydrologic Inputs

### Inflow Hydrograph ([hydrograph_resampled.txt](data/inputs/hydrograph_resampled.txt))

**Source**: 2018 field data from stormwater monitoring site

| Metric | Value |
|--------|-------|
| **Total inflow volume** | 14,307 m³/year |
| **Peak flow rate** | 277.49 L/s (0.277 m³/s) |
| **Mean flow (wet periods)** | 10.459 L/s |
| **Active timesteps** | ~13,679 (4.3% of year) |
| **Dry periods** | 95.7% of timesteps (intermittent storms) |

**Characteristics**:
- Represents **intermittent storm events** with dry periods between
- Not a continuous flow system
- Peak flows occur during major storm events
- Long dry periods between storms (typical urban stormwater)

### Influent Concentration ([Cin.txt](data/inputs/Cin.txt))

**Pollutant**: Generic contaminant (representative of metals/organics)

| Metric | Value |
|--------|-------|
| **Event mean concentration** | 0.461 mg/L |
| **Peak concentration** | 0.74 mg/L |
| **Mean (all timesteps)** | 0.020 mg/L |
| **Pattern** | Concentrations occur only during runoff events |

**Total contaminant load**:
- **Annual input**: ~9.86 kg (9,861 g) over entire year
- Based on flow × concentration × time integration

### Evapotranspiration ([PET.txt](data/inputs/PET.txt))

**Source**: Typical potential evapotranspiration for site climate

- Used for water balance in filter media
- Affects saturation state between storms
- Minor influence on contaminant transport (water loss only)

---

## Bioretention Cell Design

### Geometry ([geom.txt](data/inputs/geom.txt))

| Parameter | Value | Unit |
|-----------|-------|------|
| **Cell area (Abott)** | 280.0 | m² |
| **Filter depth (Df)** | 0.457 | m (18 inches) |
| **Vertical cells (n)** | 10 | - |
| **Cell height** | 0.0457 | m (4.57 cm each) |

### Pond Design ([design.txt](data/inputs/design.txt))

| Parameter | Value | Unit | Description |
|-----------|-------|------|-------------|
| **Pond area (Ap)** | 280.0 | m² | Surface ponding area |
| **Pond perimeter** | 315.8 | m | (appears high - check if valid) |
| **Initial pond depth** | 0.0 | m | Starts dry |
| **Weir height (h_W)** | 0.4572 | m | 18 inches (overflow level) |
| **Weir width** | 0.2 | m | Overflow weir opening |
| **Weir coefficient (C_W)** | 1.84 | - | Standard sharp-crested weir |

### Submerged Zone ([design.txt](data/inputs/design.txt))

| Parameter | Value | Unit | Description |
|-----------|-------|------|-------------|
| **SZ depth (Dsz)** | 0.3048 | m | 12 inches |
| **Pipe elevation** | 0.0 | m | Bottom of SZ |
| **SZ infiltration** | 0.0 | m/s | No exfiltration (lined) |

### Filter Media Properties ([koef.txt](data/inputs/koef.txt))

| Parameter | Value | Unit | Description |
|-----------|-------|------|-------------|
| **Bulk density (ρ_b)** | 1.5 | g/cm³ | Filter media density |
| **Hydraulic conductivity (Ks)** | 0.220 | m/s | Very high (sandy media) |
| **Porosity (nf)** | 0.40 | - | 40% pore space |
| **Wilting point (WP)** | 0.22 | - | Minimum moisture |
| **Field capacity (FC)** | 0.37 | - | Retention capacity |
| **Organic carbon (foc1)** | 0.05 | - | 5% organic content |

**Key derived properties**:
- **Saturated pore volume**: 280 m² × 0.457 m × 0.40 = **51.2 m³**
- **Filter residence time** (at mean flow): 51.2 m³ ÷ 0.0105 m³/s = **81.4 minutes** (1.4 hours)
- **Darcy velocity** (mean): 0.0105 m³/s ÷ 280 m² = **3.75 × 10⁻⁵ m/s** = 0.038 mm/s
- **Pore velocity** (mean): 3.75 × 10⁻⁵ ÷ 0.40 = **9.38 × 10⁻⁵ m/s** = 0.094 mm/s
- **Vertical travel time**: 0.457 m ÷ (9.38 × 10⁻⁵ m/s) = **4,873 s** = 81.2 min

---

## Operating Characteristics

### Typical Storm Response

**During storm event**:
1. **Ponding phase**: Water accumulates on surface (0 to 0.457 m depth)
2. **Infiltration**: Water percolates through filter at rate controlled by Ks
3. **Overflow**: If inflow > infiltration capacity, overflow occurs over weir
4. **Treatment**: Contaminants removed by sorption, biodegradation, volatilization during residence

**Between storms (dry period)**:
1. **Drainage**: Pond drains completely into filter
2. **Percolation**: Filter drains into submerged zone and underdrain
3. **Evapotranspiration**: Some water lost from media
4. **System resets**: Ready for next storm

### Flow Partitioning

**Three outflow pathways**:

1. **Underdrain pipe**:
   - Treated water that percolated through entire filter
   - Contaminants removed by sorption + biodegradation
   - Primary desired pathway

2. **Overflow weir**:
   - Untreated bypass when inflow > infiltration capacity
   - Occurs during peak storm flows
   - Contaminants receive minimal treatment (surface pond contact only)

3. **Infiltration** (if applicable):
   - Zero in this configuration (lined system)
   - No exfiltration to surrounding soil

### Contaminant Transport Processes

**Active during storms**:
- **Advection**: Contaminant moves with water through filter
- **Sorption**: Contaminant partitions to solid media (controlled by Kd)
- **Biodegradation**: Microbial transformation (controlled by t_½)
- **Volatilization**: Transfer to atmosphere from pond (controlled by Kvol)

**Active between storms**:
- **Continued sorption**: Equilibration to media
- **Biodegradation**: Continued microbial activity (if aerobic)
- **Desorption**: Some reversible release (if kinetic model)

---

## Sensitivity Analysis Implications

### What Varies

The **contaminant sensitivity analysis** varies **only contaminant properties**:
- Kd (sorption strength)
- t_½ (biodegradation rate)
- Kvol (volatilization rate)
- alpha_k (sorption kinetics)

### What Stays Constant

All **hydraulic conditions remain fixed**:
- ✓ Same 2018 inflow hydrograph (all 27 simulations)
- ✓ Same cell geometry (280 m², 0.457 m depth)
- ✓ Same media properties (Ks = 0.22 m/s, nf = 0.40)
- ✓ Same pond design (weir at 0.457 m)

**This isolates the effect of contaminant properties on treatment performance.**

### Expected Hydraulic Behavior

**Consistent across all simulations**:
- Peak pond depths: ~0.3-0.5 m (depending on storm size)
- Total outflow volume: ~14,307 m³ (same as inflow, water balance)
- Overflow events: ~same number and timing
- Residence time distribution: ~same across tests

**What changes between tests**:
- **Removal efficiency**: How much contaminant is removed (depends on Kd, t_½, etc.)
- **Effluent concentration**: Higher Kd → lower effluent concentration
- **Fate pathways**: High Kd → more storage, high t_½ → more biodegradation
- **Mass balance components**: Distribution between pipe, overflow, storage, removal

---

## Comparison to Design Standards

### Bioretention Cell Sizing

**Typical design criteria**:
- **Drainage area**: Unknown for this dataset
- **Cell area ratio**: Depends on contributing area
- **Filter depth**: 0.457 m is **typical** (12-24 inches standard)
- **Media Ks**: 0.220 m/s is **very high** (design target: 0.05-0.50 m/s)

### Treatment Performance Expectations

**Based on design**:

1. **Hydraulic loading rate**: 14,307 m³/year ÷ 280 m² = **51.1 m/year** = 140 mm/day average
   - This is **moderate** for bioretention

2. **Infiltration capacity**: Ks × Area = 0.220 m/s × 280 m² = **61.6 m³/s** = 61,600 L/s
   - **Vastly exceeds** peak inflow (277 L/s)
   - **Minimal overflow expected** (only if Ks decreases due to clogging)

3. **Residence time**: 81 minutes is **adequate** for:
   - ✓ Sorption equilibration (if Kd moderate)
   - ✓ Some biodegradation (if t_½ < few days)
   - ✓ Minimal volatilization (short pond residence)

---

## Why These Conditions?

### Advantages of 2018 Dataset

1. **Realistic temporal variability**:
   - Real storm patterns (not synthetic)
   - Antecedent dry periods affect performance
   - Captures seasonal variations

2. **Representative pollutant loading**:
   - Event mean concentrations typical of urban stormwater
   - Peak concentrations during storm peaks
   - Realistic mass loading (~10 kg/year)

3. **Full-year duration**:
   - Captures multiple storm events
   - Shows cumulative storage capacity utilization
   - Tests long-term mass balance

4. **Validated dataset**:
   - Used in previous model testing
   - Known to produce stable results
   - Mass balance verified < 0.01% error

### Limitations

1. **Site-specific**:
   - Results specific to this climate/hydrology
   - May not represent other regions

2. **Single year**:
   - No inter-annual variability
   - Not a "design storm" approach

3. **Fixed media properties**:
   - Assumes no clogging over year
   - Constant Ks, nf, foc

---

## Summary for Interpretation

When interpreting sensitivity results, remember:

### Hydraulic Context
- **1 full year** of real stormwater runoff
- **14,307 m³ total inflow** (51 m/year loading rate)
- **Intermittent flow** (storms + dry periods)
- **Peak flow**: 277 L/s
- **No overflow expected** (high Ks) unless clogging occurs

### Contaminant Context
- **9.86 kg total load** over year
- **Event mean concentration**: 0.46 mg/L
- **Representative of**: Urban stormwater metals/organics
- **Treatment pathways**: Sorption (dominant), biodegradation, volatilization

### Expected Baseline Performance
With **baseline parameters** (Kd=800 L/kg, no biodegradation):
- **Removal efficiency**: ~88% (based on previous runs)
- **Primary mechanism**: Sorption to filter media
- **Storage**: ~8.7 kg stored in filter (88% of input)
- **Effluent**: ~1.2 kg discharged (12% of input)
- **Mass balance error**: < 0.001% (excellent)

### Sensitivity Testing
The analysis shows **how changing contaminant properties** affects:
- Removal efficiency (± 40-60% range possible)
- Storage vs. effluent partitioning
- Role of biodegradation/volatilization
- **Under these specific hydraulic conditions**

---

## Files Used

All input files are in [data/inputs/](data/inputs/):

| File | Purpose | Source |
|------|---------|--------|
| [hydrograph_resampled.txt](data/inputs/hydrograph_resampled.txt) | Inflow time series (m³/s) | 2018 field data |
| [Cin.txt](data/inputs/Cin.txt) | Influent concentration (mg/L) | 2018 pollutograph |
| [PET.txt](data/inputs/PET.txt) | Evapotranspiration (m/s) | Typical climate |
| [geom.txt](data/inputs/geom.txt) | Cell geometry | Design specs |
| [design.txt](data/inputs/design.txt) | Pond/SZ design | Design specs |
| [koef.txt](data/inputs/koef.txt) | Media properties | Lab tests |
| [contam.txt](data/inputs/contam.txt) | Contaminant properties | **VARIED in analysis** |

---

## References

- **2018 data source**: See [2018_DATA_REVIEW.md](docs/results/2018_DATA_REVIEW.md)
- **Simulation setup**: See [SETUP_1YEAR_SIMULATION_GUIDE.md](docs/setup/SETUP_1YEAR_SIMULATION_GUIDE.md)
- **Test results**: See [1YEAR_TEST_RESULTS_100S.md](docs/results/1YEAR_TEST_RESULTS_100S.md)
