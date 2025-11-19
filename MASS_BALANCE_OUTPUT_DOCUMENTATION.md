# Mass Balance Output Documentation

## New Output Files (Added to transport.py)

The transport model now generates comprehensive mass balance tracking files to help evaluate model performance and pollutant removal efficiency.

### 1. **mass_balance_summary.csv**

**Format**: CSV (Comma-Separated Values)
**Location**: `outputs/mass_balance_summary.csv`

Single-row CSV file containing all mass balance metrics for easy parsing and comparison.

#### Columns:

**Simulation Info:**
- `simulation_duration_days` - Total simulation duration (days)
- `timesteps` - Number of timesteps
- `dt_seconds` - Timestep size (seconds)

**Mass Inputs:**
- `initial_mass_mg` - Initial mass in system at t=0 (mg)
- `total_mass_in_mg` - Mass entered via influent (mg)
- `total_input_mg` - Total input (initial + influent) (mg)

**Mass Outputs by Pathway:**
- `mass_out_pipe_mg` - Mass out via underdrain pipe (mg)
- `mass_out_overflow_mg` - Mass out via overflow weir (mg)
- `mass_out_pond_infiltration_mg` - Infiltration from pond (mg)
- `mass_out_sz_infiltration_mg` - Infiltration from submerged zone (mg)
- `total_mass_out_mg` - Total mass out all pathways (mg)

**Cumulative Effluent (KEY METRIC):**
- `cumulative_effluent_mass_mg` - **Total mass released from bioretention (pipe + overflow)** (mg)
- `cumulative_effluent_mass_g` - Same in grams

**Mass Removal:**
- `mass_biodegraded_mg` - Mass removed by biodegradation (mg)
- `mass_volatilized_mg` - Mass removed by volatilization (mg)
- `total_mass_removed_mg` - Total mass removed (mg)

**Mass Storage:**
- `mass_stored_concentration_method_mg` - Stored mass (concentration method) (mg)
- `mass_stored_closure_method_mg` - Stored mass (closure method, more accurate) (mg)
- `mass_stored_pond_mg` - Stored in pond (mg)
- `mass_stored_filter_mg` - Stored in filter (mg)
- `mass_stored_sz_mg` - Stored in submerged zone (mg)

**Mass Balance Errors:**
- `mass_balance_error_concentration_mg` - Error using concentration method (mg)
- `mass_balance_error_closure_mg` - Error using closure method (mg)
- `mass_balance_error_concentration_percent` - Error as % (concentration method)
- `mass_balance_error_closure_percent` - **Error as % (closure method, preferred)** (%)

**Performance Metrics:**
- `removal_efficiency_percent` - **Overall removal efficiency** (%)
- `fraction_biodegraded` - Fraction removed by biodegradation (0-1)
- `fraction_volatilized` - Fraction removed by volatilization (0-1)
- `fraction_stored` - Fraction stored in media (0-1)
- `fraction_effluent` - Fraction released as effluent (0-1)

**Model Configuration:**
- `retardation_factor` - Retardation factor R
- `sorption_model` - "kinetic" or "equilibrium"
- `Kd_L_per_kg` - Partition coefficient (L/kg)

---

### 2. **mass_balance_detailed.txt**

**Format**: Human-readable text report
**Location**: `outputs/mass_balance_detailed.txt`

Comprehensive formatted report of mass balance with percentages and categorization.

#### Sections:

1. **Simulation Info**
   - Duration, timesteps, sorption model, Kd, R factor

2. **Mass Inputs**
   - Initial mass in system
   - Mass from influent
   - Total input

3. **Mass Outputs (Where Mass Goes)**
   - Underdrain pipe
   - Overflow weir
   - **>>> CUMULATIVE EFFLUENT <<<** (highlighted)
   - Pond infiltration
   - Submerged zone infiltration

4. **Mass Removal (Degradation/Transformation)**
   - Biodegraded
   - Volatilized
   - Total removed

5. **Mass Storage (Remains in System)**
   - Pond
   - Filter
   - Submerged Zone
   - Total stored

6. **Mass Balance Check**
   - Total input vs output
   - Mass balance error

7. **Performance Summary**
   - Removal efficiency
   - Cumulative effluent
   - Mass balance error

---

### 3. **Existing Output Files (Enhanced Context)**

These files remain unchanged but are now complemented by mass balance data:

- `outC.txt` - Concentration time series in submerged zone (mg/L)
- `outM.txt` - Mass flux time series (mg/s)
- `outCpond.txt` - Pond concentration time series (mg/L)

---

## Usage in Test Matrix

### Automated Saving

`run_pollutant_test_matrix.py` automatically saves all output files with unique suffixes:

```
outputs/mass_balance_summary_NO3_low_mobile.csv
outputs/mass_balance_summary_Copper_medium.csv
outputs/mass_balance_summary_Lead_high.csv
...
```

### Automated Analysis

`analyze_test_matrix_results.py` reads the CSV files and generates comparison tables:

**Main Comparison Table:**
```
Test Case            Kd     Removal   Effluent    Mass Err   Biodeg    Stored    Model
                   (L/kg)      (%)       (mg)        (%)       (%)       (%)
--------------------------------------------------------------------------------
NO3_low_mobile      0.5      45.23    1234.56     0.0012     5.23     12.45   kinetic
Copper_medium     200.0      89.34     234.56     0.0045    0.00      85.34   equilibrium
Lead_high         800.0      99.12      12.34     0.0023    0.00      98.89   equilibrium
```

**Detailed Mass Balance Table:**
```
Test Case            Mass In    Pipe Out    Overflow     Biodeg      Stored
                        (mg)        (mg)        (mg)        (mg)        (mg)
--------------------------------------------------------------------------------
NO3_low_mobile      2345.67    1123.45      111.11      122.56      988.55
Copper_medium       2345.67     123.45      111.11        0.00     2000.11
Lead_high           2345.67       5.67        6.67        0.00     2320.33
```

---

## Key Metrics Explained

### Cumulative Effluent Mass
**Definition**: Total mass of pollutant released from the bioretention cell (underdrain + overflow)

**Formula**:
```
Cumulative Effluent = Mass Out (Pipe) + Mass Out (Overflow)
```

**Interpretation**:
- **Low values** = Good treatment performance
- **High values** = Poor treatment, more pollutant released
- Compare to influent mass to get removal efficiency

### Removal Efficiency
**Definition**: Percentage of influent mass that did NOT exit via effluent

**Formula**:
```
Removal Efficiency (%) = 100 × (1 - Cumulative Effluent / Total Mass In)
```

**Interpretation**:
- **>95%** = Excellent removal (high Kd pollutants)
- **80-95%** = Very good removal (medium Kd)
- **50-80%** = Moderate removal (low-medium Kd)
- **<50%** = Poor removal (very mobile pollutants)

**NOTE**: This accounts for removal by ALL mechanisms:
- Sorption (temporary storage)
- Biodegradation (permanent removal)
- Volatilization (permanent removal)

### Mass Balance Error
**Definition**: Discrepancy in mass conservation equation

**Formula**:
```
Error (%) = 100 × (Input - Output - Stored - Removed) / Input
```

**Acceptable Ranges**:
- **<1%** = Excellent numerical performance
- **1-2%** = Good performance (typical target)
- **2-5%** = Acceptable for complex scenarios
- **>5%** = Needs investigation (potential numerical issues)

---

## Example Usage

### Reading Mass Balance in Python

```python
import csv

# Load mass balance for a specific test case
test_name = "Copper_medium"
filename = f"outputs/mass_balance_summary_{test_name}.csv"

with open(filename, 'r') as f:
    reader = csv.DictReader(f)
    mb = next(reader)  # Single row

# Extract key metrics
removal = float(mb['removal_efficiency_percent'])
effluent = float(mb['cumulative_effluent_mass_mg'])
error = float(mb['mass_balance_error_closure_percent'])

print(f"Removal: {removal:.2f}%")
print(f"Effluent: {effluent:.2f} mg ({effluent/1000:.4f} g)")
print(f"Mass Error: {error:.4f}%")
```

### Comparing Multiple Test Cases

```python
import csv
from pathlib import Path

test_cases = ['NO3_low_mobile', 'Copper_medium', 'Lead_high']

for test_name in test_cases:
    filename = Path('outputs') / f'mass_balance_summary_{test_name}.csv'

    with open(filename, 'r') as f:
        reader = csv.DictReader(f)
        mb = next(reader)

    print(f"{test_name:20} Removal: {float(mb['removal_efficiency_percent']):6.2f}%  "
          f"Effluent: {float(mb['cumulative_effluent_mass_mg']):10.2f} mg")
```

---

## Benefits of New Output Format

1. **Structured Data**: CSV format easy to parse, import into Excel, or analyze programmatically

2. **Complete Accounting**: Tracks all mass pathways (input, output, storage, removal)

3. **Performance Metrics**: Direct calculation of removal efficiency and cumulative effluent

4. **Model Validation**: Mass balance error quantifies numerical accuracy

5. **Comparison Ready**: Consistent format across all test cases enables easy comparison

6. **Human & Machine Readable**: Both CSV (for parsing) and TXT (for reading) formats

7. **Test Matrix Compatible**: Automatically handled by test framework scripts

---

## Terminal Output

At the end of each simulation, you'll see:

```
Writing mass balance summary to mass_balance_summary.csv...
✓ Mass balance summary saved
✓ Detailed mass balance saved to mass_balance_detailed.txt

================================================================================
KEY RESULTS
================================================================================
Cumulative Effluent Mass:  234.56 mg (0.2346 g)
Removal Efficiency:        89.34 %
Mass Balance Error:        0.0045 %
================================================================================
```

This provides immediate feedback on simulation performance without opening files.
