# Parameter Correction for 1-Year Simulation

## Issue Identified

The quick test results showed **79.63% hydraulic bypass** for all pollutants, limiting removal efficiency to ~20%. This was caused by using **incorrect bioretention cell sizing** - the cell was **66× too small**!

---

## Parameter Comparison: Current vs. HPC Correct Values

### **DESIGN PARAMETERS (design.txt)**

| Parameter | Current Value | HPC Correct | Error Factor | Impact |
|-----------|---------------|-------------|--------------|--------|
| **Ap** (pond bottom area) | 13.03 m² | **861.1 m²** | **66× too small** | Massive overload |
| **As** (pond surface area) | 13.03 m² | **971.8 m²** | **75× too small** | Overflow |
| **Af** (filter area) | 13.03 m² | **861.1 m²** | **66× too small** | Insufficient treatment |
| hp (initial pond depth) | 0.0 m | 0.0 m | ✓ Correct | - |
| h_maxWSUD (max depth) | 0.5 m | 0.4572 m | 9% too large | Minor |
| **h_W (weir height)** | 0.41 m | **0.4572 m** | 10% too small | Premature overflow |
| **D_sz (submerged zone)** | 0.2 m | **0.3048 m** | 34% too small | Less storage |
| Df (filter depth) | 0.5 m | 0.4572 m | 9% too large | Minor |
| **h_pipe (pipe elevation)** | 0.2 m | **0.3048 m** | 34% too small | Earlier discharge |
| Cs (side infilt coeff) | 3.0 | 3.0 | ✓ Correct | - |
| P (unlined perimeter) | 0.0 m | 0.0 m | ✓ Correct | - |
| w-weir (weir width) | 0.2 m | 0.2 m | ✓ Correct | - |
| **k-weir (weir coefficient)** | 0.384 | **1.84** | **4.8× too small** | Underestimated overflow |
| exp-weir (weir exponent) | 1.5 | 1.5 | ✓ Correct | - |
| Ks (surrounding K) | 0.0 m/s | 7.5e-8 m/s | Missing | Negligible |

### **GEOMETRY PARAMETERS (geom.txt)**

| Parameter | Current Value | HPC Correct | Error Factor | Impact |
|-----------|---------------|-------------|--------------|--------|
| **Abot** (filter bottom) | 13.03 m² | **861.1 m²** | **66× too small** | Critical error |
| Df (filter depth) | 0.50 m | 0.457 m | 9% difference | Minor (unit conversion) |
| n (number of cells) | 10 | 10 | ✓ Correct | - |
| **dt (time step)** | 20 s | **100 s** | **5× too small** | 5× slower simulation |

---

## Root Cause Analysis

### Why 79.63% Overflow Occurred:

With a **66× smaller bioretention cell** (13 m² vs 861 m²):
- Inflow rates designed for 861 m² cell overwhelm the 13 m² cell
- Pond fills rapidly and overflows constantly
- Only ~20% of water can infiltrate through undersized filter
- Even perfect chemistry can't overcome hydraulic limitation

### Expected Behavior with Correct Sizing:

With **861 m² bioretention cell**:
- 66× more ponding area to capture runoff
- 66× more filter area for treatment
- Weir height (0.4572 m) provides ~394 m³ storage (vs 6 m³ before)
- Should dramatically reduce overflow and increase treatment

---

## File Updates Required

### 1. **design.txt** (15 lines)
```
861.1      # Ap - pond bottom area (m2)
971.8      # As - pond surface area (m2)
861.1      # Af - filter area (m2)
0          # hp - initial pond depth (m)
0.4572     # h_maxWSUD - max depth (m)
0.4572     # h_W - weir height (m)
0.3048     # D_sz - submerged zone depth (m)
0.4572     # Df - filter depth (m)
0.3048     # h_pipe - pipe elevation (m)
3          # Cs - side infiltration coefficient
0          # P - unlined perimeter (m)
0.2        # w-weir - weir width (m)
1.84       # k-weir - weir coefficient
1.5        # exp-weir - weir exponent
7.5e-8     # Ks - surrounding soil hydraulic conductivity (m/s)
```

### 2. **geom.txt** (4 lines)
```
861.1                  # Abot - filter bottom area (m2)
0.457                  # Df - filter depth (m)
10                     # n - number of cells
100.0                  # dt - time step (s)
```

---

## Impact on Simulation

### With Current (Wrong) Parameters:
- Simulation: 73 days @ 20s timestep = **315,355 timesteps**
- Runtime: ~15 minutes
- Overflow: **79.63%** (hydraulic bypass dominates)
- Removal: Limited to ~20% maximum

### With Corrected Parameters:
- Simulation: 73 days @ 100s timestep = **63,072 timesteps** (5× fewer)
- Runtime: Expected ~5-10 minutes (faster)
- Overflow: Expected **much lower** (cell sized correctly)
- Removal: Should see **realistic treatment performance**

---

## Action Items

1. ✓ Extract correct parameters from HPC Excel file
2. ⏳ Update design.txt with correct values
3. ⏳ Update geom.txt with correct values
4. ⏳ Re-run quick test with corrected parameters
5. ⏳ Compare results: wrong sizing vs. correct sizing
6. ⏳ Document performance improvement

---

## Expected Results After Correction

- **Reduced overflow**: Much less bypass, more treatment
- **Increased removal efficiency**: Chemistry can now work properly
- **Realistic performance**: Matches actual BRC Field Cell 2 design
- **Faster simulation**: 5× fewer timesteps (100s vs 20s)
- **Better mass balance**: Larger volumes reduce numerical artifacts

---

## References

- **Source**: MPiRe Parameters Input.xlsx (from HPC code, main branch)
- **BRC Design**: Field Cell 2 specifications
- **Original Model**: MPiRe Original (Anja)
- **Correction Date**: 2025-11-19
