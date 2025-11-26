# Parameter Sensitivity Analysis Ranges

## Overview

This document defines **minimum and maximum** values for all model parameters to support comprehensive sensitivity analysis. Ranges are based on:
- Literature values (Hunt et al., Brown & Hunt, UNHSC, etc.)
- Field measurements from bioretention systems
- Physical/theoretical constraints
- Current baseline values from MPiRe Parameters Input.xlsx

---

## 1. Geometry Parameters (geom.txt)

| Parameter | Symbol | Current | Min | Max | Unit | Notes |
|-----------|--------|---------|-----|-----|------|-------|
| **Cell Area** | Abott | 280 | 10 | 1000 | m² | Small residential to large commercial |
| **Filter Depth** | Df | 0.457 | 0.30 | 1.50 | m | Typical: 0.4-1.2 m; Min for treatment, Max for deep systems |
| **Number of Cells** | n | 10 | 5 | 30 | - | Spatial resolution; 5=coarse, 30=fine |
| **Timestep** | dt | 100 | 20 | 300 | s | Stability-limited; max for efficiency |

**Sensitivity Priority:** HIGH for Df (affects residence time, treatment), MEDIUM for Abott (affects loading), LOW for n and dt (numerical only)

---

## 2. Design Parameters (design.txt)

| Line | Parameter | Current | Min | Max | Unit | Notes |
|------|-----------|---------|-----|-----|------|-------|
| 1 | **Pond Area** (Ap) | 280.0 | 50 | 1000 | m² | Ratio Ap/Af typically 0.5-2.0 |
| 2 | **Surface Area** (As) | 315.8 | 60 | 1200 | m² | Usually As ≥ Ap |
| 3 | **Filter Area** (Af) | 280.0 | 50 | 1000 | m² | Should match Abott |
| 4 | **Initial Pond Depth** (hp) | 0 | 0 | 0.05 | m | Starting condition only |
| 5 | **Max Pond Depth** (h_maxWSUD) | 0.4572 | 0.15 | 1.0 | m | 6"-36" typical |
| 6 | **Weir Height** (h_W) | 0.4572 | 0.10 | 0.80 | m | Controls ponding depth |
| 7 | **SZ Depth** (Dsz) | 0.3048 | 0.15 | 0.60 | m | 6"-24" typical |
| 8 | **Filter Depth** (Df_design) | 0.4572 | 0.30 | 1.50 | m | Should match geom.txt |
| 9 | **Pipe Elevation** (hPipe) | 0.3048 | 0.05 | 0.50 | m | Bottom of SZ to top |
| 10 | **Side Infil Coeff** (Cs) | 3 | 1 | 10 | - | Empirical; higher = more lateral flow |
| 11 | **Unlined Perimeter** (P) | 0 | 0 | 50 | m | 0 for lined systems |
| 12 | **Weir Width** (wWeir) | 0.2 | 0.05 | 2.0 | m | Affects overflow capacity |
| 13 | **Weir Coefficient** (kWeir) | 1.84 | 0.3 | 2.0 | - | Standard: 1.7-1.84 for sharp crest |
| 14 | **Weir Exponent** (expWeir) | 1.5 | 1.5 | 2.0 | - | 1.5 = rectangular, 2.0 = v-notch |
| 15 | **Surrounding Ks** (Ks_surround) | 7.5e-8 | 1e-9 | 1e-5 | m/s | Native soil; clay to sand |

**Sensitivity Priority:**
- **CRITICAL:** h_W (controls overflow), Dsz (affects treatment time)
- **HIGH:** Ap/Af ratio, hPipe (controls drainage)
- **MEDIUM:** Weir parameters, Ks_surround
- **LOW:** Initial conditions (hp, P)

---

## 3. Filter Media Properties (koef.txt)

| Line | Parameter | Symbol | Current | Min | Max | Unit | Notes |
|------|-----------|--------|---------|-----|-----|------|-------|
| 1 | **Bulk Density** | ρ_b | 1.5 | 1.2 | 1.8 | g/cm³ | Loose to compacted media |
| 2 | **Hydraulic Conductivity** | Ks | 0.220 | 0.050 | 0.500 | m/s | 180-1800 mm/hr; DESIGN CRITICAL |
| 3 | **Organic Carbon (top)** | foc1 | 0.042 | 0.01 | 0.15 | - | 1-15% OC; affects sorption |
| 4 | **Organic Carbon (bottom)** | foc2 | 0.0035 | 0.001 | 0.10 | - | Usually < foc1 |
| 5 | **Filter Porosity** | nf | 0.40 | 0.30 | 0.50 | - | 0.35-0.45 typical for biofilter |
| 6 | **SZ Porosity** | nsz | 0.49 | 0.35 | 0.55 | - | Saturated; slightly > nf |
| 7 | **Sat @ Stress** | Ss | 0.22 | 0.15 | 0.35 | - | Plant wilting begins |
| 8 | **Sat @ Field Capacity** | Sfc | 0.37 | 0.25 | 0.50 | - | Water held against gravity |
| 9 | **Sat @ Hygroscopic** | Sh | 0.05 | 0.02 | 0.10 | - | Minimum moisture |
| 10 | **Hydraulic Curve b** | b | 13 | 5 | 20 | - | Brooks-Corey parameter |
| 11 | **Sat @ Wilting** | Sw | 0.11 | 0.05 | 0.20 | - | Permanent wilting point |
| 12 | **ET @ Wilting** | Ew | 1.16e-8 | 0 | 1e-7 | m/s | Minimal ET when dry |
| 13 | **Dispersivity** | α | 0.14 | 0.01 | 0.50 | m | 0.1×Df to 1×Df typical |

**Sensitivity Priority:**
- **CRITICAL:** Ks (controls drainage, ponding frequency)
- **CRITICAL:** nf (affects storage, retardation)
- **HIGH:** foc1, foc2 (affects contaminant sorption)
- **HIGH:** Sfc (controls drainage transitions)
- **MEDIUM:** ρ_b (affects R factor)
- **MEDIUM:** α (affects dispersion, breakthrough)
- **LOW:** Ss, Sh, Sw, b, Ew (secondary hydraulic effects)

---

## 4. Hydraulic Initial Conditions (koeficijenti.txt)

| Line | Parameter | Current | Min | Max | Unit | Notes |
|------|-----------|---------|-----|-----|------|-------|
| 1 | **Filter Kf** | 158 | 50 | 300 | mm/hr | Same as Ks but different units |
| 2 | **Initial Sat (filter)** | 0.492 | 0.10 | 0.95 | - | Dry to near-saturated start |
| 3 | **Initial Sat (SZ)** | 0.498 | 0.10 | 1.00 | - | SZ fill fraction |
| 4 | **Initial alpha** | 1.0 | 0.0 | 1.0 | - | Deprecated parameter? |

**Sensitivity Priority:** MEDIUM for initial conditions (affects first storm only)

---

## 5. Contaminant Properties (contam.txt)

| Line | Parameter | Symbol | Current | Min | Max | Unit | Notes |
|------|-----------|--------|---------|-----|-----|------|-------|
| 1 | **Biodegradation Half-life** | t_½ | 0.0 | 0.0 | 365 | days | 0=conservative, 1-100 typical organics |
| 2 | **Partition Coeff (filter)** | Kd1 | 800 | 0.0 | 10000 | L/kg | **KEY PARAMETER** |
| 3 | **Sorption Rate (filter)** | αk1 | 0.0001 | 0.0 | 0.01 | 1/s | 0=equilibrium, 0.001 typical |
| 4 | **Background Conc (water)** | c_back | 0.0 | 0.0 | 1.0 | mg/L | Usually 0 for stormwater |
| 5 | **Background Conc (soil)** | sk_back | 0.0 | 0.0 | 100 | mg/kg | Pre-existing contamination |
| 6 | **Partition Coeff (SZ)** | Kd2 | 800 | 0.0 | 10000 | L/kg | Usually = Kd1 |
| 7 | **Sorption Rate (SZ)** | αk2 | 0.0001 | 0.0 | 0.01 | 1/s | Usually = αk1 |
| 8 | **Volatilization Rate** | Kvol | 0.0 | 0.0 | 1.0 | 1/day | VOCs only; 0 for metals |
| 9 | **Henry's Constant** | H' | 0.0 | 0.0 | 100 | - | VOCs only |

**Sensitivity Priority:**
- **CRITICAL:** Kd1, Kd2 (controls removal, retardation)
- **HIGH:** t_½ (biodegradable organics)
- **HIGH:** αk1, αk2 (kinetic vs equilibrium)
- **MEDIUM:** Kvol (for volatiles)
- **LOW:** Background concentrations

---

## 6. Parameter Ranges by Contaminant Type

### Heavy Metals (Cu, Pb, Zn, Cd)

| Parameter | Copper | Lead | Zinc | Cadmium | Units |
|-----------|--------|------|------|---------|-------|
| Kd1 | 50-500 | 300-2000 | 30-300 | 20-200 | L/kg |
| t_½ | ∞ | ∞ | ∞ | ∞ | days |
| Kvol | 0 | 0 | 0 | 0 | 1/day |
| αk | 0.0001-0.01 | 0.0001-0.001 | 0.001-0.01 | 0.001-0.01 | 1/s |

**Notes:**
- Kd depends heavily on pH, foc, and media type
- GAC/biochar: 10-100× higher Kd than sand
- Typically use equilibrium model (αk = 0)

### Organic Pollutants (PAHs, Pesticides, Emerging Contaminants)

| Parameter | PAHs | Atrazine | Caffeine | Phenols | Units |
|-----------|------|----------|----------|---------|-------|
| Kd1 | 100-5000 | 1-10 | 1-5 | 5-50 | L/kg |
| t_½ | 50-200 | 20-90 | 1-10 | 5-30 | days |
| Kvol | 0-0.1 | 0-0.01 | 0.01-0.1 | 0.01-0.5 | 1/day |
| αk | 0.0001-0.001 | 0.001-0.01 | 0.01-0.1 | 0.001-0.01 | 1/s |

**Notes:**
- PAHs: High Kd, slow biodegradation, low volatility
- Pesticides: Variable; some mobile (atrazine), some sorbed (DDT)
- Emerging: Often more mobile, faster biodegradation

### Nutrients (NO₃, NH₄, PO₄)

| Parameter | NO₃⁻ | NH₄⁺ | PO₄³⁻ | Units |
|-----------|------|------|-------|-------|
| Kd1 | 0.1-2 | 5-30 | 50-500 | L/kg |
| t_½ | 1-30 | 5-50 | ∞ | days |
| Kvol | 0 | 0.01-0.1 | 0 | 1/day |
| αk | 0.001-0.01 | 0.001-0.01 | 0.0001-0.001 | 1/s |

**Notes:**
- NO₃: Very mobile, biodegradable (denitrification)
- NH₄: Moderate sorption (cation exchange), nitrification
- PO₄: High sorption, precipitation, essentially conservative

---

## 7. Typical Parameter Interactions

### Critical Ratios

| Ratio | Symbol | Typical | Min | Max | Notes |
|-------|--------|---------|-----|-----|-------|
| **Ponding Ratio** | Ap/Af | 1.0 | 0.5 | 2.0 | Affects peak storage |
| **Drainage Ratio** | Df/Dsz | 1.5 | 1.0 | 5.0 | Affects treatment time |
| **Porosity Ratio** | nsz/nf | 1.2 | 1.0 | 1.5 | SZ usually more porous |
| **Retardation** | R | 56 | 1 | 1000+ | R = 1 + ρ_b·Kd/nf |
| **Courant Number** | Cr | 0.04 | <0.5 | <1.0 | Stability criterion |
| **Diffusion Number** | Fo | 0.001 | <0.3 | <0.5 | Stability criterion |

---

## 8. Recommended Sensitivity Analysis Strategy

### Phase 1: One-at-a-Time (OAT) Sensitivity

**High Priority Parameters (test first):**
1. **Ks** (0.05 - 0.50 m/s): Affects ponding frequency, drainage
2. **Kd** (0 - 10000 L/kg): Affects removal efficiency
3. **Df** (0.3 - 1.5 m): Affects residence time, treatment
4. **nf** (0.30 - 0.50): Affects retardation, storage
5. **h_W** (0.10 - 0.80 m): Controls overflow frequency
6. **Dsz** (0.15 - 0.60 m): Affects treatment time
7. **foc1** (0.01 - 0.15): Affects organic contaminant sorption
8. **t_½** (0 - 365 days): Affects biodegradable removal

**Test approach:**
- Vary one parameter at a time
- Use min, baseline, max values
- Keep all others at baseline
- Run 1-year simulation for each

**Metrics to track:**
- Removal efficiency (%)
- Mass balance error (%)
- Peak ponding depth (m)
- Overflow frequency (#/year)
- Underdrain discharge volume (m³/year)
- Computational time (s)

### Phase 2: Two-Parameter Interactions

**Key interactions to test:**
1. **Ks × Df**: Low Ks + shallow Df → more overflow
2. **Kd × nf**: High Kd + low nf → higher R, better removal
3. **Kd × t_½**: Combined removal mechanisms
4. **Df × Dsz**: Treatment volume trade-offs
5. **h_W × Ap**: Overflow control strategies

**Method:** 3×3 factorial design for each pair

### Phase 3: Latin Hypercube Sampling (LHS)

**For comprehensive uncertainty analysis:**
- Sample 100-500 parameter sets
- Use LHS for better coverage than random
- Include all HIGH and CRITICAL parameters
- Generate distributions for outputs

**Parameters to include:**
- Ks (log-uniform: 0.05-0.50 m/s)
- Kd (log-uniform: 0.1-10000 L/kg)
- Df (uniform: 0.4-1.2 m)
- nf (uniform: 0.35-0.45)
- foc1 (uniform: 0.02-0.10)
- α (uniform: 0.05-0.30 m)
- t_½ (log-uniform: 1-200 days, if biodegradable)

---

## 9. Parameter Uncertainty Categories

### Well-Constrained (±10-20%)
- Geometric dimensions (Af, Df, Ap) - can be measured
- Porosity (nf, nsz) - lab measured from media samples
- Initial conditions - known from design

### Moderately Constrained (±50-100%)
- Hydraulic conductivity (Ks) - varies with compaction, clogging
- Organic carbon (foc) - spatial variability
- Dispersivity (α) - difficult to measure directly
- Weir coefficients - depends on geometry details

### Poorly Constrained (order of magnitude)
- Sorption coefficients (Kd) - depends on pH, competition, media age
- Biodegradation rates (t_½) - depends on microbial community, temperature
- Kinetic rates (αk) - limited data
- Volatilization (Kvol) - site-specific

### Unknown/Site-Specific
- Background concentrations
- Surrounding soil properties (Ks_surround, P)
- Media aging effects over time

---

## 10. Summary Tables for Quick Reference

### Table A: Hydraulic Parameters

| Parameter | Baseline | Min | Max | Unit | Impact |
|-----------|----------|-----|-----|------|--------|
| Ks | 0.220 | 0.05 | 0.50 | m/s | CRITICAL |
| nf | 0.40 | 0.30 | 0.50 | - | HIGH |
| Df | 0.457 | 0.30 | 1.50 | m | HIGH |
| Dsz | 0.305 | 0.15 | 0.60 | m | HIGH |
| h_W | 0.457 | 0.10 | 0.80 | m | HIGH |
| Ap | 280 | 50 | 1000 | m² | MEDIUM |
| α | 0.14 | 0.01 | 0.50 | m | MEDIUM |

### Table B: Contaminant Parameters

| Contaminant Type | Kd (L/kg) | t_½ (days) | Kvol (1/day) | αk (1/s) |
|------------------|-----------|------------|--------------|----------|
| Conservative tracer | 0 | ∞ | 0 | 0 |
| Nitrate (mobile) | 0.5-2 | 5-30 | 0 | 0.001-0.01 |
| Dissolved metals | 50-500 | ∞ | 0 | 0.0001-0.01 |
| PAHs (sorbed) | 500-5000 | 50-200 | 0-0.1 | 0.0001-0.001 |
| Emerging organics | 1-50 | 1-90 | 0-0.5 | 0.001-0.1 |

### Table C: Recommended Test Cases

| Case ID | Description | Ks | Kd | Df | Purpose |
|---------|-------------|----|----|----|----|
| BASE | Baseline (current) | 0.22 | 800 | 0.457 | Reference |
| LOW_Ks | Clogged media | 0.05 | 800 | 0.457 | Overflow risk |
| HIGH_Ks | New/coarse media | 0.50 | 800 | 0.457 | Under-treatment |
| LOW_Kd | Mobile contaminant | 0.22 | 5 | 0.457 | Poor removal |
| HIGH_Kd | Highly sorbed | 0.22 | 5000 | 0.457 | Excellent removal |
| SHALLOW | Minimal filter | 0.22 | 800 | 0.30 | Space-limited |
| DEEP | Enhanced treatment | 0.22 | 800 | 1.20 | Performance upgrade |
| WORST | Conservative design | 0.05 | 5 | 0.30 | Worst-case |
| BEST | Optimal conditions | 0.30 | 2000 | 1.20 | Best-case |

---

## References

1. **Brown & Hunt (2011)** - "Impacts of Media Depth on Effluent Water Quality and Hydrologic Performance"
2. **UNHSC WinSLAMM Manual** - Bioretention parameters
3. **Hunt et al. (2012)** - "Pollutant Removal and Peak Flow Mitigation"
4. **Davis et al. (2009)** - "Bioretention Technology: Overview of Current Practice"
5. **FAWB (2009)** - "Adoption Guidelines for Stormwater Biofiltration Systems"
6. **Li & Davis (2014)** - "Urban Particle Capture in Bioretention Media"

---

**Document Version:** 1.0
**Date:** 2025-11-25
**Purpose:** Support comprehensive sensitivity analysis of MPiRe2 bioretention model
**Usage:** Use these ranges to generate parameter sets for sensitivity testing
