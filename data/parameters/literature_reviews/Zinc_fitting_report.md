# Distribution Fitting Report: Zinc

Generated: 2026-04-06

## Summary

| Parameter | Media | n | Distribution | Avg | CV | KS p-value |
|-----------|-------|---|-------------|-----|----|-----------:|
| cBack | Base | 8 | lognormal | 0.05168 | 2.12 | 0.988 |
| cBack | GAC | 1 | lognormal | 0.001 | 0.50 | - |
| cBack | Wood Chip | 1 | lognormal | 0.005 | 0.50 | - |
| skBack | Base | 10 | lognormal | 2791 | 2.58 | 0.792 |
| skBack | Wood Chip | 1 | lognormal | 17 | 0.50 | - |

## Details

### cBack

**Base** (n=8)
- Distribution: lognormal
- Avg: 0.05168
- param1: -4.58491, param2: 1.95321
- CV: 2.116
- Method: Lognormal MLE (n=8)
- KS p-value: 0.9885
- Bootstrap 95% CI param1: (-5.716045735564763, -3.3456573366423568)
- Bootstrap 95% CI param2: (0.9012891261442654, 2.5463743109758727)
- Sources:
  - Emission of heavy metals from an urban catchment into receiv (2018.0) [relevance=4.0]
  - Urban Stormwater: An Overlooked Pathway of Extensive Mixed C (2019.0) [relevance=4.0]
  - Water Quality Improvement through Bioretention: Lead Copper  (2003.0) [relevance=5.0]
  - Bioretention metal leaching pH study (2017.0) [relevance=5.0]
  - Bioretention metal leaching pH study (2017.0) [relevance=5.0]

**GAC** (n=1)
- Distribution: lognormal
- Avg: 0.001
- param1: -7.01933, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Community Guide to Granular Activated Carbon Treatment (2020.0) [relevance=3.0]

**Wood Chip** (n=1)
- Distribution: lognormal
- Avg: 0.005
- param1: -5.40989, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Wood chips and applications of wood chips in stormwater (2020.0) [relevance=4.0]

### skBack

**Base** (n=10)
- Distribution: lognormal
- Avg: 2791
- param1: 5.05678, param2: 2.60085
- CV: 2.580
- Method: Lognormal selected by AIC (n=10, AIC=151.6) vs normal AIC=209.0
- KS p-value: 0.7916
- Bootstrap 95% CI param1: (3.5828748606460907, 6.659207473269732)
- Bootstrap 95% CI param2: (1.3149716186508673, 3.310643122340238)
- Sources:
  - Cadmium Lead Zinc Copper and Nickel in Agricultural Soils of (1993.0) [relevance=4.0]
  - Soil Testing for Environmental Contaminants - Interpreting H (2024.0) [relevance=4.0]
  - Accumulation of heavy metals in stormwater bioretention medi (2018.0) [relevance=5.0]
  - Heavy metals in composted municipal waste: Insights into env (2025.0) [relevance=4.0]
  - CASQA Bioretention Soil Mix Specification (2022.0) [relevance=5.0]

**Wood Chip** (n=1)
- Distribution: lognormal
- Avg: 17
- param1: 2.72164, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Wood chips and applications of wood chips in stormwater - Mi (2020.0) [relevance=5.0]
