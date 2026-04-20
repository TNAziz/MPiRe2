# Distribution Fitting Report: Caffeine

Generated: 2026-04-06

## Summary

| Parameter | Media | n | Distribution | Avg | CV | KS p-value |
|-----------|-------|---|-------------|-----|----|-----------:|
| Kd | Base | 9 | lognormal | 412.9 | 1.50 | 0.662 |
| Kd | Biochar | 4 | lognormal | 42.72 | 0.79 | 0.473 |
| Kd | GAC | 4 | lognormal | 644 | 1.38 | 0.996 |
| Kd | Zeolite | 1 | lognormal | 5.48 | 0.60 | - |
| Kf | Base | 1 | lognormal | 9.06 | 0.50 | - |
| Kf | Biochar | 1 | lognormal | 15.3 | 0.50 | - |
| Koc | Base | 2 | uniform | 9.776 | 0.01 | - |
| Kvol | Base | 5 | lognormal | 4.558e+06 | 2.24 | 0.710 |
| alfak | Base | 1 | lognormal | 2055 | 0.70 | - |
| alfak | Biochar | 2 | uniform | 3.667e-05 | 0.37 | - |
| cBack | Base | 9 | lognormal | 0.01709 | 1.82 | 0.955 |
| halfbio | Base | 7 | lognormal | 15.02 | 1.62 | 0.997 |
| skBack | Base | 2 | uniform | 0.21 | 0.58 | - |
| water_solubility | Base | 2 | uniform | 1.188e+04 | 0.47 | - |

## Details

### Kd

**Base** (n=9)
- Distribution: lognormal
- Avg: 412.9
- param1: 4.12228, param2: 2.87155
- CV: 1.496
- Method: Lognormal MLE (n=9)
- KS p-value: 0.6619
- Bootstrap 95% CI param1: (2.398905362685716, 5.804964951942173)
- Bootstrap 95% CI param2: (1.5285874559702066, 3.656021339045426)
- Sources:
  - A Review of Caffeine Adsorption Studies onto Various Types o (2021.0) [relevance=4.0]
  - A Review of Caffeine Adsorption Studies onto Various Types o (2021.0) [relevance=4.0]
  - Sorption of estrogens triclosan and caffeine in a sandy loam (2010.0) [relevance=4.0]
  - EPI Suite - PCKOCWIN v1.66 (2012.0) [relevance=3.0]
  - Potential for biodegradation and sorption of acetaminophen c (2010.0) [relevance=3.0]

**Biochar** (n=4)
- Distribution: lognormal
- Avg: 42.72
- param1: 2.94116, param2: 2.11575
- CV: 0.785
- Method: Lognormal MLE (n=4)
- KS p-value: 0.4730
- Bootstrap 95% CI param1: (0.8148132295966701, 4.274612551839824)
- Bootstrap 95% CI param2: (0.08036936946660989, 2.512118933649203)
- Sources:
  - Biochar from Fique Bagasse for Remotion of Caffeine and Dicl (2020.0) [relevance=5.0]
  - Immobilization and retention of caffeine in soil amended wit (2021.0) [relevance=4.0]
  - Caffeine removal from water using rice husk residue biochar (2024.0) [relevance=4.0]
  - Ball-Milled Spent Coffee Ground Biochar Effectively Removes  (2025.0) [relevance=4.0]

**GAC** (n=4)
- Distribution: lognormal
- Avg: 644
- param1: 5.55164, param2: 1.73476
- CV: 1.383
- Method: Lognormal MLE (n=4)
- KS p-value: 0.9961
- Bootstrap 95% CI param1: (4.042291159784903, 6.998959530933524)
- Bootstrap 95% CI param2: (0.36191973360899476, 2.0917521586354124)
- Sources:
  - A Review of Caffeine Adsorption Studies onto Various Types o (2021.0) [relevance=5.0]
  - A Review of Caffeine Adsorption Studies onto Various Types o (2021.0) [relevance=5.0]
  - Competitive adsorption studies of caffeine and diclofenac aq (2013.0) [relevance=4.0]
  - Optimization study of caffeine adsorption onto large surface (2021.0) [relevance=4.0]

**Zeolite** (n=1)
- Distribution: lognormal
- Avg: 5.48
- param1: 1.54736, param2: 0.554513
- CV: 0.600
- Method: Single value; class-average CV=0.60
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Caffeine and Ciprofloxacin Adsorption from Water onto Clinop (2019.0) [relevance=5.0]

### Kf

**Base** (n=1)
- Distribution: lognormal
- Avg: 9.06
- param1: 2.0923, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Sorption of estrogens triclosan and caffeine in a sandy loam (2010.0) [relevance=4.0]

**Biochar** (n=1)
- Distribution: lognormal
- Avg: 15.3
- param1: 2.61628, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Biochar from Fique Bagasse for Remotion of Caffeine and Dicl (2020.0) [relevance=5.0]

### Koc

**Base** (n=2)
- Distribution: uniform
- Avg: 9.776
- param1: 9.552, param2: 10
- CV: 0.013
- Method: Uniform(min, max) from 2 values
- Sources:
  - EPI Suite - PCKOCWIN v1.66 (2012.0) [relevance=5.0]
  - EPI Suite - PCKOCWIN v1.66 (2012.0) [relevance=5.0]

### Kvol

**Base** (n=5)
- Distribution: lognormal
- Avg: 4.558e+06
- param1: -19.3842, param2: 22.2392
- CV: 2.236
- Method: Lognormal MLE (n=5)
- KS p-value: 0.7097
- Bootstrap 95% CI param1: (-34.42123043714263, -0.23976729159505936)
- Bootstrap 95% CI param2: (3.289359669654774, 30.130627957853573)
- Sources:
  - EPI Suite - HENRYWIN v3.10 (2012.0) [relevance=5.0]
  - EPI Suite - HENRYWIN v3.10 (2012.0) [relevance=5.0]
  - PubChem CID 2519 - Caffeine (2025.0) [relevance=5.0]
  - EPI Suite - HENRYWIN v3.10 (2012.0) [relevance=5.0]
  - EPI Suite - MPBPWIN v1.41 (2012.0) [relevance=5.0]

### alfak

**Base** (n=1)
- Distribution: lognormal
- Avg: 2055
- param1: 7.42864, param2: 0.631487
- CV: 0.700
- Method: Single value; class-average CV=0.70
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - The role of sorption and biodegradation in the removal of ph (2016.0) [relevance=4.0]

**Biochar** (n=2)
- Distribution: uniform
- Avg: 3.667e-05
- param1: 1.33333e-05, param2: 6e-05
- CV: 0.367
- Method: Uniform(min, max) from 2 values
- Sources:
  - Biochar from Fique Bagasse for Remotion of Caffeine and Dicl (2020.0) [relevance=4.0]
  - Biochar from Fique Bagasse for Remotion of Caffeine and Dicl (2020.0) [relevance=4.0]

### cBack

**Base** (n=9)
- Distribution: lognormal
- Avg: 0.01709
- param1: -7.74251, param2: 4.23663
- CV: 1.823
- Method: Lognormal MLE (n=9)
- KS p-value: 0.9554
- Bootstrap 95% CI param1: (-10.585581027594296, -5.477633406837874)
- Bootstrap 95% CI param2: (2.2401461890225116, 5.357743006527289)
- Sources:
  - Urban Stormwater: An Overlooked Pathway of Mixed Contaminant (2019.0) [relevance=5.0]
  - Detection of Caffeine in the Streams and Rivers within the S (2015.0) [relevance=4.0]
  - Detection of Caffeine in the Streams and Rivers within the S (2015.0) [relevance=4.0]
  - Caffeine an Anthropogenic Marker for Wastewater Contaminatio (2002.0) [relevance=3.0]
  - Caffeine an Anthropogenic Marker for Wastewater Contaminatio (2002.0) [relevance=3.0]

### halfbio

**Base** (n=7)
- Distribution: lognormal
- Avg: 15.02
- param1: 1.51468, param2: 1.87899
- CV: 1.616
- Method: Lognormal MLE (n=7)
- KS p-value: 0.9974
- Bootstrap 95% CI param1: (0.21733955626490503, 2.8328004043006825)
- Bootstrap 95% CI param2: (0.7580495359721621, 2.5324173494624533)
- Sources:
  - Potential for biodegradation and sorption of acetaminophen c (2010.0) [relevance=4.0]
  - Biodegradation of caffeine in agricultural soil (2006.0) [relevance=5.0]
  - Biodegradation of caffeine in agricultural soil (2006.0) [relevance=5.0]
  - Biodegradation of caffeine in agricultural soil (2006.0) [relevance=5.0]
  - Biodegradation of caffeine in agricultural soil (2006.0) [relevance=4.0]

### skBack

**Base** (n=2)
- Distribution: uniform
- Avg: 0.21
- param1: 0, param2: 0.42
- CV: 0.577
- Method: Uniform(min, max) from 2 values
- Sources:
  - Immobilization and retention of caffeine in soil amended wit (2021.0) [relevance=3.0]
  - Multiple sources reviewed (2025.0) [relevance=3.0]

### water_solubility

**Base** (n=2)
- Distribution: uniform
- Avg: 1.188e+04
- param1: 2170, param2: 21600
- CV: 0.472
- Method: Uniform(min, max) from 2 values
- Sources:
  - EPI Suite - WSKOW v1.41 (2012.0) [relevance=5.0]
  - BPDB - Bio-Pesticides Database (2024.0) [relevance=5.0]
