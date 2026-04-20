# Distribution Fitting Report: Fluoranthene

Generated: 2026-04-06

## Summary

| Parameter | Media | n | Distribution | Avg | CV | KS p-value |
|-----------|-------|---|-------------|-----|----|-----------:|
| Kd | Base | 5 | lognormal | 8.918e+04 | 1.05 | 0.664 |
| Kd | Biochar | 2 | uniform | 2.561e+05 | 0.53 | - |
| Kd_Koc | Base | 3 | lognormal | 1.814e+05 | 0.50 | 0.764 |
| Kvol | Base | 5 | lognormal | 0.4454 | 1.92 | 0.884 |
| cBack | Base | 7 | lognormal | 0.03462 | 2.03 | 0.975 |
| halfbio | Base | 7 | lognormal | 2263 | 2.27 | 0.995 |
| halfbio | Biochar | 1 | lognormal | 386 | 1.00 | - |
| halfbio | Iron Filings | 1 | lognormal | 386 | 1.00 | - |
| halfbio | Wood Chip | 1 | lognormal | 386 | 1.00 | - |
| halfbio | Zeolite | 1 | lognormal | 386 | 1.00 | - |
| log_Kow | Base | 1 | lognormal | 5.2 | 0.50 | - |
| molecular_weight | Base | 1 | lognormal | 202.2 | 0.50 | - |
| skBack | Base | 6 | lognormal | 3.292 | 1.14 | 0.718 |

## Details

### Kd

**Base** (n=5)
- Distribution: lognormal
- Avg: 8.918e+04
- param1: 9.83453, param2: 2.75218
- CV: 1.050
- Method: Lognormal MLE (n=5)
- KS p-value: 0.6643
- Bootstrap 95% CI param1: (7.734113416655712, 11.93494719021025)
- Bootstrap 95% CI param2: (0.3532043682931656, 3.0072454420790358)
- Sources:
  - INERIS Fluoranthene environmental data sheet (2005.0) [relevance=3.0]
  - INERIS Fluoranthene environmental data sheet (2005.0) [relevance=3.0]
  - INERIS Fluoranthene environmental data sheet (2005.0) [relevance=3.0]
  - Fluoranthene KDOC in sediment pore waters (1994.0) [relevance=3.0]
  - Migration and fate of PAHs in bioretention systems - HYDRUS- (2024.0) [relevance=5.0]

**Biochar** (n=2)
- Distribution: uniform
- Avg: 2.561e+05
- param1: 22387, param2: 489779
- CV: 0.527
- Method: Uniform(min, max) from 2 values
- Sources:
  - Adsorptive Behavior of Corn-Cob- and Straw-Derived Biochar f (2025.0) [relevance=4.0]
  - Adsorptive Behavior of Corn-Cob- and Straw-Derived Biochar f (2025.0) [relevance=4.0]

### Kd_Koc

**Base** (n=3)
- Distribution: lognormal
- Avg: 1.814e+05
- param1: 11.995, param2: 0.626742
- CV: 0.499
- Method: Lognormal MLE (n=3)
- KS p-value: 0.7641
- Bootstrap 95% CI param1: (11.609379185634102, 12.433960922808462)
- Bootstrap 95% CI param2: (0.0, 0.6678544222284901)
- Sources:
  - INERIS Fluoranthene data sheet (2005.0) [relevance=4.0]
  - INERIS Fluoranthene data sheet (2005.0) [relevance=4.0]
  - Fluoranthene KDOC in sediment pore waters (1994.0) [relevance=4.0]

### Kvol

**Base** (n=5)
- Distribution: lognormal
- Avg: 0.4454
- param1: -5.07094, param2: 4.67475
- CV: 1.918
- Method: Lognormal MLE (n=5)
- KS p-value: 0.8843
- Bootstrap 95% CI param1: (-8.53970145174222, -1.5943894467043)
- Bootstrap 95% CI param2: (1.7728980642959113, 5.836784791681725)
- Sources:
  - IARC Monographs - Chemical and Physical Data for PAHs (2010.0) [relevance=5.0]
  - IARC Monographs - Chemical and Physical Data for PAHs (2010.0) [relevance=5.0]
  - NIST WebBook - Fluoranthene (2023.0) [relevance=5.0]
  - IARC Monographs - Chemical and Physical Data for PAHs (2010.0) [relevance=5.0]
  - Wikipedia - Fluoranthene (2024.0) [relevance=5.0]

### cBack

**Base** (n=7)
- Distribution: lognormal
- Avg: 0.03462
- param1: -6.17188, param2: 3.28393
- CV: 2.028
- Method: Lognormal MLE (n=7)
- KS p-value: 0.9755
- Bootstrap 95% CI param1: (-8.461432247451668, -4.117804201301037)
- Bootstrap 95% CI param2: (1.687982102125739, 4.103268746313969)
- Sources:
  - Urban Stormwater: An Overlooked Pathway of Contaminants (2019.0) [relevance=5.0]
  - Removal and Fate of PAH Pollutants in an Urban Stormwater Bi (2009.0) [relevance=5.0]
  - Micropollutants in Urban Stormwater Runoff of Different Land (2021.0) [relevance=5.0]
  - Wikipedia - Fluoranthene (2024.0) [relevance=5.0]
  - Pervious and Impervious Urban Stormwater Runoff - Occurrence (2010.0) [relevance=5.0]

### halfbio

**Base** (n=7)
- Distribution: lognormal
- Avg: 2263
- param1: 5.4886, param2: 2.37304
- CV: 2.269
- Method: Lognormal MLE (n=7)
- KS p-value: 0.9953
- Bootstrap 95% CI param1: (3.876147798863762, 7.304033666582406)
- Bootstrap 95% CI param2: (0.9438449809476052, 3.220935195697913)
- Sources:
  - ECHA Registration Dossier - Fluoranthene biodegradation (2019.0) [relevance=4.0]
  - ECHA Registration Dossier - Fluoranthene biodegradation (2019.0) [relevance=4.0]
  - Long-term fate of PCBs and PAHs in an agricultural soil (2005.0) [relevance=3.0]
  - Long-term fate of PCBs and PAHs in an agricultural soil (2005.0) [relevance=3.0]
  - Half-lives of PAHs in commonly used urban landscaping materi (2018.0) [relevance=4.0]

**Biochar** (n=1)
- Distribution: lognormal
- Avg: 386
- param1: 5.60926, param2: 0.832555
- CV: 1.000
- Method: Single value; class-average CV=1.00
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Migration and fate of PAHs in bioretention systems - HYDRUS- (2024.0) [relevance=5.0]

**Iron Filings** (n=1)
- Distribution: lognormal
- Avg: 386
- param1: 5.60926, param2: 0.832555
- CV: 1.000
- Method: Single value; class-average CV=1.00
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - ECHA Registration Dossier - Fluoranthene biodegradation (2019.0) [relevance=3.0]

**Wood Chip** (n=1)
- Distribution: lognormal
- Avg: 386
- param1: 5.60926, param2: 0.832555
- CV: 1.000
- Method: Single value; class-average CV=1.00
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Half-lives of PAHs in commonly used urban landscaping materi (2018.0) [relevance=3.0]

**Zeolite** (n=1)
- Distribution: lognormal
- Avg: 386
- param1: 5.60926, param2: 0.832555
- CV: 1.000
- Method: Single value; class-average CV=1.00
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - ECHA Registration Dossier - Fluoranthene biodegradation (2019.0) [relevance=3.0]

### log_Kow

**Base** (n=1)
- Distribution: lognormal
- Avg: 5.2
- param1: 1.53709, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - IARC Monographs - Chemical and Physical Data for PAHs (2010.0) [relevance=5.0]

### molecular_weight

**Base** (n=1)
- Distribution: lognormal
- Avg: 202.2
- param1: 5.19793, param2: 0.472381
- CV: 0.500
- Method: Single value; class-average CV=0.50
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - NIST WebBook - Fluoranthene (2023.0) [relevance=5.0]

### skBack

**Base** (n=6)
- Distribution: lognormal
- Avg: 3.292
- param1: -0.188231, param2: 2.40507
- CV: 1.140
- Method: Lognormal MLE (n=6)
- KS p-value: 0.7184
- Bootstrap 95% CI param1: (-2.022678180826924, 1.397156310644336)
- Bootstrap 95% CI param2: (1.099361913185568, 3.0072838153108576)
- Sources:
  - Fluoranthene - ScienceDirect Topics overview (2022.0) [relevance=4.0]
  - Fluoranthene - ScienceDirect Topics overview (2022.0) [relevance=4.0]
  - Coastal Wiki - Fluoranthene (2020.0) [relevance=4.0]
  - Spatio-Temporal Distribution of PAHs in Urban Soils (2017.0) [relevance=3.0]
  - Spatio-Temporal Distribution of PAHs in Urban Soils (2017.0) [relevance=3.0]
