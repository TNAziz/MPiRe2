# Distribution Fitting Report: Pyrene

Generated: 2026-04-06

## Summary

| Parameter | Media | n | Distribution | Avg | CV | KS p-value |
|-----------|-------|---|-------------|-----|----|-----------:|
| Kvol | Base | 8 | lognormal | 1.488 | 1.52 | 0.742 |
| Kvol | Biochar | 1 | lognormal | 1.69e-05 | 0.40 | - |
| Kvol | GAC | 1 | lognormal | 1.69e-05 | 0.40 | - |
| Kvol | Wood Chip | 1 | lognormal | 1.69e-05 | 0.40 | - |
| Kvol | Zeolite | 1 | lognormal | 1.69e-05 | 0.40 | - |
| cBack | Base | 10 | normal | 0.02323 | 2.57 | 0.081 |
| halfbio | Base | 14 | lognormal | 261.1 | 1.85 | 0.786 |
| halfbio | Biochar | 2 | uniform | 373 | 0.25 | - |
| halfbio | Wood Chip | 1 | lognormal | 112 | 1.00 | - |
| skBack | Base | 11 | lognormal | 2.65 | 1.98 | 0.974 |

## Details

### Kvol

**Base** (n=8)
- Distribution: lognormal
- Avg: 1.488
- param1: -4.88108, param2: 5.92567
- CV: 1.521
- Method: Lognormal MLE (n=8)
- KS p-value: 0.7418
- Bootstrap 95% CI param1: (-8.763903159018437, -1.307662320134488)
- Bootstrap 95% CI param2: (3.3709049693694366, 6.569253269691595)
- Sources:
  - Chemical and Physical Data for Non-heterocyclic PAHs (IARC M (2010.0) [relevance=5.0]
  - Chemical and Physical Data for Non-heterocyclic PAHs (IARC M (2010.0) [relevance=5.0]
  - Compilation of Henry's law constants (version 5.0.0) (2023.0) [relevance=5.0]
  - ICSC 1474 - Pyrene Safety Data (2005.0) [relevance=5.0]
  - Chemical and Physical Data for Non-heterocyclic PAHs (IARC M (2010.0) [relevance=5.0]

**Biochar** (n=1)
- Distribution: lognormal
- Avg: 1.69e-05
- param1: -11.0624, param2: 0.385253
- CV: 0.400
- Method: Single value; class-average CV=0.40
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Chemical and Physical Data for Non-heterocyclic PAHs (IARC M (2010.0) [relevance=5.0]

**GAC** (n=1)
- Distribution: lognormal
- Avg: 1.69e-05
- param1: -11.0624, param2: 0.385253
- CV: 0.400
- Method: Single value; class-average CV=0.40
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Chemical and Physical Data for Non-heterocyclic PAHs (IARC M (2010.0) [relevance=5.0]

**Wood Chip** (n=1)
- Distribution: lognormal
- Avg: 1.69e-05
- param1: -11.0624, param2: 0.385253
- CV: 0.400
- Method: Single value; class-average CV=0.40
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Chemical and Physical Data for Non-heterocyclic PAHs (IARC M (2010.0) [relevance=5.0]

**Zeolite** (n=1)
- Distribution: lognormal
- Avg: 1.69e-05
- param1: -11.0624, param2: 0.385253
- CV: 0.400
- Method: Single value; class-average CV=0.40
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Chemical and Physical Data for Non-heterocyclic PAHs (IARC M (2010.0) [relevance=5.0]

### cBack

**Base** (n=10)
- Distribution: normal
- Avg: 0.02323
- param1: 0.0232254, param2: 0.0596802
- CV: 2.570
- Method: Normal selected by AIC (n=10, AIC=-25.0) vs lognormal AIC=-23.1
- KS p-value: 0.0815
- Sources:
  - Urban Stormwater: Mixed Contaminants to Surface and Groundwa (2020.0) [relevance=5.0]
  - Assessment of stormwater discharge contamination for cold-cl (2022.0) [relevance=5.0]
  - Pervious and Impervious Urban Stormwater Runoff: Occurrence  (2010.0) [relevance=5.0]
  - Pervious and Impervious Urban Stormwater Runoff: Occurrence  (2010.0) [relevance=5.0]
  - Removal and Fate of PAH Pollutants in Urban Stormwater Biore (2009.0) [relevance=5.0]

### halfbio

**Base** (n=14)
- Distribution: lognormal
- Avg: 261.1
- param1: 4.73509, param2: 1.27255
- CV: 1.845
- Method: Lognormal selected by AIC (n=14, AIC=182.1) vs normal AIC=215.7
- KS p-value: 0.7861
- Bootstrap 95% CI param1: (4.053569845219112, 5.411813008927234)
- Bootstrap 95% CI param2: (0.7986699259225727, 1.6247966997523906)
- Sources:
  - EPA Ecological Soil Screening Levels for PAHs (2007.0) [relevance=4.0]
  - EPA Ecological Soil Screening Levels for PAHs (2007.0) [relevance=4.0]
  - Half-lives of PAHs and temporal microbiota changes in common (2018.0) [relevance=4.0]
  - Half-lives of PAHs and temporal microbiota changes in common (2018.0) [relevance=4.0]
  - Biodegradation of pyrene and benzo[a]pyrene in liquid matrix (2017.0) [relevance=4.0]

**Biochar** (n=2)
- Distribution: uniform
- Avg: 373
- param1: 210, param2: 536
- CV: 0.252
- Method: Uniform(min, max) from 2 values
- Sources:
  - EPA Ecological Soil Screening Levels for PAHs (2007.0) [relevance=3.0]
  - Biochar alters the persistence of PAHs in soils by affecting (2023.0) [relevance=4.0]

**Wood Chip** (n=1)
- Distribution: lognormal
- Avg: 112
- param1: 4.37193, param2: 0.832555
- CV: 1.000
- Method: Single value; class-average CV=1.00
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Half-lives of PAHs and temporal microbiota changes in common (2018.0) [relevance=4.0]

### skBack

**Base** (n=11)
- Distribution: lognormal
- Avg: 2.65
- param1: 0.11269, param2: 2.37107
- CV: 1.981
- Method: Lognormal selected by AIC (n=11, AIC=31.7) vs normal AIC=70.7
- KS p-value: 0.9736
- Bootstrap 95% CI param1: (-1.659438485417211, 1.7920604682574082)
- Bootstrap 95% CI param2: (0.8482829278772793, 3.0935047554932296)
- Sources:
  - Survey of the distribution and sources of PAHs in urban soil (2006.0) [relevance=5.0]
  - Survey of the distribution and sources of PAHs in urban soil (2006.0) [relevance=5.0]
  - PAH concentration urban soil contamination review (2017.0) [relevance=4.0]
  - PAH concentration urban soil contamination review (2017.0) [relevance=4.0]
  - Removal and Fate of PAH Pollutants in Urban Stormwater Biore (2009.0) [relevance=5.0]
