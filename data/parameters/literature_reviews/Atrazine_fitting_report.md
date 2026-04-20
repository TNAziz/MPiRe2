# Distribution Fitting Report: Atrazine

Generated: 2026-04-06

## Summary

| Parameter | Media | n | Distribution | Avg | CV | KS p-value |
|-----------|-------|---|-------------|-----|----|-----------:|
| cBack | Base | 7 | lognormal | 0.001103 | 1.50 | 0.737 |
| halfbio | Base | 11 | lognormal | 73.9 | 0.77 | 0.866 |
| halfbio | Biochar | 2 | uniform | 43.9 | 0.11 | - |
| halfbio | GAC | 1 | lognormal | 87 | 1.00 | - |
| halfbio | Iron Filings | 1 | lognormal | 231 | 1.00 | - |
| halfbio | Wood Chip | 2 | uniform | 2.34 | 0.34 | - |
| skBack | Base | 6 | lognormal | 0.2459 | 1.45 | 0.930 |

## Details

### cBack

**Base** (n=7)
- Distribution: lognormal
- Avg: 0.001103
- param1: -7.9746, param2: 2.88316
- CV: 1.505
- Method: Lognormal MLE (n=7)
- KS p-value: 0.7373
- Bootstrap 95% CI param1: (-10.41431317630212, -6.02047470367261)
- Bootstrap 95% CI param2: (0.2220823859921121, 3.8615271990573437)
- Sources:
  - Urban Stormwater: Overlooked Pathway of Mixed Contaminants (2020.0) [relevance=4.0]
  - Urban Stormwater: Overlooked Pathway of Mixed Contaminants (2020.0) [relevance=4.0]
  - Urban Stormwater: Overlooked Pathway of Mixed Contaminants (2020.0) [relevance=4.0]
  - Atrazine baseline concentration soil leachate groundwater -  (2024.0) [relevance=3.0]
  - Toxicological Profile for Atrazine - NCBI Bookshelf (2003.0) [relevance=3.0]

### halfbio

**Base** (n=11)
- Distribution: lognormal
- Avg: 73.9
- param1: 4.06418, param2: 0.711418
- CV: 0.768
- Method: Lognormal selected by AIC (n=11, AIC=116.1) vs normal AIC=123.1
- KS p-value: 0.8665
- Bootstrap 95% CI param1: (3.665125893475862, 4.454032869686797)
- Bootstrap 95% CI param2: (0.41532408636274626, 0.8845263479193715)
- Sources:
  - Atrazine - PPDB University of Hertfordshire (2024.0) [relevance=4.0]
  - Atrazine - PPDB University of Hertfordshire (2024.0) [relevance=4.0]
  - Atrazine - PPDB University of Hertfordshire (2024.0) [relevance=4.0]
  - Toxicological Profile for Atrazine - NCBI Bookshelf (2003.0) [relevance=4.0]
  - Microbial changes linked to accelerated degradation of atraz (2017.0) [relevance=4.0]

**Biochar** (n=2)
- Distribution: uniform
- Avg: 43.9
- param1: 35.5, param2: 52.3
- CV: 0.110
- Method: Uniform(min, max) from 2 values
- Sources:
  - Effect of biochar on soil microbial community dissipation an (2024.0) [relevance=5.0]
  - Biochar modification accelerates soil atrazine biodegradatio (2024.0) [relevance=5.0]

**GAC** (n=1)
- Distribution: lognormal
- Avg: 87
- param1: 4.11933, param2: 0.832555
- CV: 1.000
- Method: Single value; class-average CV=1.00
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - MPiRe2 model current value (nan) [relevance=3.0]

**Iron Filings** (n=1)
- Distribution: lognormal
- Avg: 231
- param1: 5.09584, param2: 0.832555
- CV: 1.000
- Method: Single value; class-average CV=1.00
- Warning: Single data point; uncertainty from class-average CV
- Sources:
  - Rapid reductive dechlorination of atrazine by zero-valent ir (2001.0) [relevance=3.0]

**Wood Chip** (n=2)
- Distribution: uniform
- Avg: 2.34
- param1: 0.98, param2: 3.7
- CV: 0.336
- Method: Uniform(min, max) from 2 values
- Sources:
  - Dissipation of atrazine enrofloxacin and sulfamethazine in w (2011.0) [relevance=5.0]
  - Acetochlor and atrazine dissipation in woodchip denitrifying (2019.0) [relevance=5.0]

### skBack

**Base** (n=6)
- Distribution: lognormal
- Avg: 0.2459
- param1: -4.58995, param2: 4.54077
- CV: 1.450
- Method: Lognormal MLE (n=6)
- KS p-value: 0.9301
- Bootstrap 95% CI param1: (-8.198403483339009, -1.7036097539391744)
- Bootstrap 95% CI param2: (1.5807260206577916, 5.66461273827932)
- Sources:
  - Toxicological Profile for Atrazine - NCBI Bookshelf (2003.0) [relevance=3.0]
  - Toxicological Profile for Atrazine - NCBI Bookshelf (2003.0) [relevance=3.0]
  - Health risk assessment of exposure to atrazine in soil of Sh (2021.0) [relevance=3.0]
  - Health risk assessment of exposure to atrazine in soil of Sh (2021.0) [relevance=3.0]
  - Atrazine soil core residue analysis from agricultural field  (2015.0) [relevance=3.0]
