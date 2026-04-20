# Distribution Fitting Report: TCPP

Generated: 2026-04-06

## Summary

| Parameter | Media | n | Distribution | Avg | CV | KS p-value |
|-----------|-------|---|-------------|-----|----|-----------:|
| Kd | Base | 4 | lognormal | 938.1 | 1.25 | 0.956 |
| Kd | Biochar | 4 | lognormal | 1328 | 0.47 | 0.726 |
| Kd_Koc | Base | 5 | lognormal | 841.2 | 0.81 | 0.898 |
| Kvol | Base | 2 | uniform | 0.004628 | 0.57 | - |
| cBack | Base | 5 | lognormal | 0.002175 | 1.00 | 0.570 |
| molecular_weight | Base | 1 | lognormal | 327.6 | 0.50 | - |
| skBack | Base | 3 | lognormal | 0.00775 | 0.99 | 0.974 |
| water_solubility | Base | 1 | lognormal | 1600 | 0.50 | - |

## Details

### Kd

**Base** (n=4)
- Distribution: lognormal
- Avg: 938.1
- param1: 6.29191, param2: 1.17887
- CV: 1.252
- Method: Lognormal MLE (n=4)
- KS p-value: 0.9563
- Bootstrap 95% CI param1: (5.2971889801130905, 7.36610666389111)
- Bootstrap 95% CI param2: (0.2873735256971579, 1.5926535755472224)
- Sources:
  - ECHA Registration Dossier - TCPP Adsorption/Desorption (2023.0) [relevance=4.0]
  - ECHA Registration Dossier - TCPP Adsorption/Desorption (2023.0) [relevance=4.0]
  - Application of SPME-GC/MS to Study the Sorption of Organopho (2016.0) [relevance=4.0]
  - OPE Flame Retardants in Water: Review of Photocatalysis Adso (2023.0) [relevance=3.0]

**Biochar** (n=4)
- Distribution: lognormal
- Avg: 1328
- param1: 7.12044, param2: 0.41581
- CV: 0.474
- Method: Lognormal MLE (n=4)
- KS p-value: 0.7260
- Bootstrap 95% CI param1: (6.850601216211956, 7.522063810962404)
- Bootstrap 95% CI param2: (0.06548906050815928, 0.5047296771470461)
- Sources:
  - Effects of pyrolysis temperatures on structural properties o (2024.0) [relevance=5.0]
  - Effects of pyrolysis temperatures on structural properties o (2024.0) [relevance=5.0]
  - Effects of pyrolysis temperatures on structural properties o (2024.0) [relevance=5.0]
  - Effects of pyrolysis temperatures on structural properties o (2024.0) [relevance=5.0]

### Kd_Koc

**Base** (n=5)
- Distribution: lognormal
- Avg: 841.2
- param1: 6.39757, param2: 0.976818
- CV: 0.808
- Method: Lognormal MLE (n=5)
- KS p-value: 0.8977
- Bootstrap 95% CI param1: (5.638085150679913, 7.147870300004792)
- Bootstrap 95% CI param2: (0.35358896401408013, 1.2127149043736438)
- Sources:
  - ECHA Registration Dossier (2023.0) [relevance=5.0]
  - ECHA Registration Dossier (2023.0) [relevance=5.0]
  - Application of SPME-GC/MS to Study the Sorption of OPEs on P (2016.0) [relevance=5.0]
  - ECHA Registration Dossier (2023.0) [relevance=4.0]
  - ECHA Registration Dossier (2023.0) [relevance=4.0]

### Kvol

**Base** (n=2)
- Distribution: uniform
- Avg: 0.004628
- param1: 5.64e-05, param2: 0.0092
- CV: 0.570
- Method: Uniform(min, max) from 2 values
- Sources:
  - PubChem Compound 26176 - Experimental Properties (2024.0) [relevance=5.0]
  - Molecular Mechanism of Indoor Exposure to Airborne Halogenat (2024.0) [relevance=5.0]

### cBack

**Base** (n=5)
- Distribution: lognormal
- Avg: 0.002175
- param1: -6.4917, param2: 0.915381
- CV: 1.000
- Method: Lognormal MLE (n=5)
- KS p-value: 0.5700
- Bootstrap 95% CI param1: (-7.143719316707328, -5.690050698617731)
- Bootstrap 95% CI param2: (0.09828404146633782, 1.1239396199096752)
- Sources:
  - Hydrophilic trace organic contaminants in urban stormwater (2020.0) [relevance=5.0]
  - Hydrophilic trace organic contaminants in urban stormwater (2020.0) [relevance=5.0]
  - Hydrophilic trace organic contaminants in urban stormwater (2020.0) [relevance=5.0]
  - Hydrophilic trace organic contaminants in urban stormwater (2020.0) [relevance=4.0]
  - Hydrophilic trace organic contaminants in urban stormwater (2020.0) [relevance=4.0]

### molecular_weight

**Base** (n=1)
- Distribution: lognormal
- Avg: 327.6
- param1: 5.6801, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - NTP Technical Report (2023.0) [relevance=5.0]

### skBack

**Base** (n=3)
- Distribution: lognormal
- Avg: 0.00775
- param1: -5.20017, param2: 1.00801
- CV: 0.988
- Method: Lognormal MLE (n=3)
- KS p-value: 0.9738
- Bootstrap 95% CI param1: (-6.087975447488826, -4.104394898075602)
- Bootstrap 95% CI param2: (0.0, 1.1452207641630303)
- Sources:
  - Occurrence Distribution and Risk of OPFRs in Sediments from  (2022.0) [relevance=3.0]
  - Occurrence Distribution and Risk of OPFRs in Sediments from  (2022.0) [relevance=3.0]
  - Levels and distributions of OPFRs and plasticizers in sedime (2012.0) [relevance=3.0]

### water_solubility

**Base** (n=1)
- Distribution: lognormal
- Avg: 1600
- param1: 7.26619, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - PubChem Compound 26176 (2024.0) [relevance=5.0]
