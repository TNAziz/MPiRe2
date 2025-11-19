# 2018 Data Files Review

## File Summary

### 1. `2018 Hydro and Pollutographs Smoothed_updated t100.csv`
**Size**: 22 MB
**Format**: CSV with header row
**Timesteps**: 315,355 rows
**Time Coverage**: 73 days (0 to 105,118 minutes)
**Temporal Resolution**: 20 seconds (dt = 0.333333 minutes)

**Columns**:
- `Unnamed: 0` - Time in minutes
- `Precipitation` - Precipitation data
- `Runoff` - Runoff flow rate (m³/s)
- **22 Pollutant columns**:
  - Atrazine
  - Benzo[a]pyrene
  - Bifenthrin
  - Cadmium
  - Caffeine
  - Carbendazim
  - Copper
  - DEHP (Di(2-ethylhexyl) phthalate)
  - Fipronil
  - Fluoranthene
  - Lead
  - Nickel
  - Pentachlorophenol
  - SRP (Soluble Reactive Phosphorus)
  - Pyrene
  - TCPP (Tris(2-chloroisopropyl) phosphate)
  - Zinc
  - NH4 (Ammonium)
  - NO3 (Nitrate)
  - O2 (Dissolved Oxygen)
  - DOC (Dissolved Organic Carbon)

**Runoff Characteristics**:
- Active timesteps: 13,679 (4.3% of total)
- Maximum flow: 0.277 m³/s
- Mean flow (when active): 0.010 m³/s
- Represents intermittent storm events with dry periods

**Pollutant Characteristics** (example: Copper):
- Concentration range: 0 to 0.00429 mg/L
- Mean concentration (when present): 0.00268 mg/L
- Pollutants present only during runoff events

---

### 2. `2018 PET.csv`
**Size**: 6.5 KB
**Format**: CSV with header row
**Timesteps**: 365 rows (daily data)
**Time Coverage**: Full calendar year 2018 (Jan 1 - Dec 31)
**Temporal Resolution**: 1 day

**Columns**:
- `Date` - Date in YYYY-MM-DD format
- `Estimated Evapotranspiration (mm)` - Daily ET in mm/day

**PET Characteristics**:
- Range: 0.8 to 3.9 mm/day
- Represents daily evapotranspiration demand

---

## Key Observations

### ⚠️ Time Coverage Mismatch
- **Hydro/Pollutograph file**: Only 73 days of data
- **PET file**: Full 365 days
- **Implication**: The hydrograph does not cover a full year

### Storm Event Pattern
- The 73-day period contains multiple storm events (4.3% active time)
- Likely represents a wet season or selected storm sequence
- Long dry periods between storms (95.7% of timesteps have zero flow)

### Data Quality
- Data appears smoothed ("Smoothed_updated" in filename)
- 20-second resolution provides detailed storm dynamics
- Pollutant concentrations correlate with runoff events
- "t100" in filename may indicate a return period or treatment scenario

---

## Comparison with Current Model Inputs

| Parameter | Current Inputs | 2018 Data |
|-----------|---------------|-----------|
| Hydrograph length | 1,203 timesteps | 315,355 timesteps |
| Duration | ~10 hours | 73 days |
| Timestep (dt) | 30 seconds | 20 seconds |
| PET length | 1,243 values | 365 values (daily) |
| Pollutants | Single tracer | 22 compounds |

**Current model** simulates a single storm event (~10 hours)
**2018 data** simulates extended period with multiple storms (73 days)

---

## Considerations for 1-Year Simulation

### Option 1: Use 73-Day Period (Recommended for Initial Testing)
**Pros**:
- Data already available
- Realistic storm sequence
- Multiple events for model validation
- Tests long-term sorption dynamics

**Cons**:
- Not a full year
- May miss seasonal variations
- Limited to available storm sequence

### Option 2: Extend to Full Year
**Methods**:
1. **Repeat the 73-day sequence** (5× cycles ≈ 365 days)
   - Simple, maintains storm statistics
   - Unrealistic repetition pattern

2. **Combine with synthetic dry periods**
   - Add zero-flow periods to reach 365 days
   - More realistic inter-storm dynamics
   - Tests filter recovery between events

3. **Generate synthetic storms for missing period**
   - Use statistical storm generation
   - Requires additional modeling

### Option 3: Representative Storm Sequence
**Select specific storms** from 73-day period that represent:
- Small, medium, and large events
- Different inter-event dry periods
- Total duration: customize (e.g., 30 days, 90 days)

---

## Technical Requirements for Model Adaptation

### File Preparation Needed:

1. **Extract hydrograph** from CSV column to TXT format
   - Column: `Runoff` → `hydrograph_resampled.txt`

2. **Extract pollutant concentrations**
   - Select one pollutant (e.g., Copper, Zinc)
   - Column: `[Pollutant]` → `Cin.txt`

3. **Resample PET data**
   - Convert daily ET to 20-second timesteps
   - Distribute daily ET uniformly or use sub-daily pattern
   - Match length of hydrograph

4. **Update geom.txt**
   - Change dt from 30 to 20 seconds (line 4)
   - Or resample data to 30-second intervals

### Computational Considerations:

**73-day simulation** (315,355 timesteps):
- ~260× longer than current 10-hour simulation
- Estimated runtime: Minutes to hours (depending on hardware)
- Output files: Proportionally larger

**1-year simulation** (1,576,800 timesteps at 20s):
- ~1,300× longer than current simulation
- Estimated runtime: Could be significant
- May need optimization or coarser temporal resolution

---

## Recommended Workflow

### Phase 1: Setup and Validation (73-day simulation)
1. Extract and prepare input files from 2018 CSV data
2. Run hydraulic model with full 73-day sequence
3. Validate mass balance and hydraulic performance
4. Select single pollutant for initial transport simulation

### Phase 2: Transport Simulation
1. Run transport model for selected pollutant (e.g., Copper)
2. Analyze:
   - Removal efficiency over multiple storms
   - Sorption capacity depletion
   - Recovery during dry periods
   - Cumulative mass balance

### Phase 3: Extended Analysis (Optional)
1. Test multiple pollutants with different Kd values
2. Extend to full year if needed
3. Compare performance metrics across different scenarios

---

## Next Steps

I can create a Python script to:
1. **Extract hydrograph and pollutant data** from CSV to model-compatible TXT format
2. **Resample PET data** to match hydrograph timesteps
3. **Update configuration files** (geom.txt) for new dt
4. **Generate summary statistics** for the simulation period

**Which pollutant would you like to simulate first?**
Common choices based on environmental concern:
- **Copper** - Ubiquitous urban pollutant, moderate Kd
- **Zinc** - High concentrations, important for water quality
- **Lead** - High Kd, tests sorption capacity
- **Nutrients** (NH4, NO3, SRP) - Different removal mechanisms
