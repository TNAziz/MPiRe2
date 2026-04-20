# Distribution Fitting Report: DEHP

Generated: 2026-04-06

## Summary

| Parameter | Media | n | Distribution | Avg | CV | KS p-value |
|-----------|-------|---|-------------|-----|----|-----------:|
| Kvol | Base | 4 | lognormal | 1.108 | 2.00 | 0.903 |
| cBack | Base | 12 | lognormal | 0.008613 | 1.18 | 0.064 |
| halfbio | Base | 14 | lognormal | 2700 | 3.60 | 0.687 |
| halfbio | Biochar | 4 | lognormal | 36.27 | 1.15 | 0.802 |
| skBack | Base | 13 | lognormal | 3.639 | 1.94 | 0.407 |
| skBack | Biochar | 2 | uniform | 1.398e+04 | 0.09 | - |

## Details

### Kvol

**Base** (n=4)
- Distribution: lognormal
- Avg: 1.108
- param1: -6.39658, param2: 5.73426
- CV: 1.998
- Method: Lognormal MLE (n=4)
- KS p-value: 0.9031
- Bootstrap 95% CI param1: (-10.632791063901887, -1.4559878202942453)
- Bootstrap 95% CI param2: (0.34364103055377354, 7.003795186419222)
- Sources:
  - DEHP properties - GreenFacts/EU Risk Assessment (2008.0) [relevance=4.0]
  - DEHP environmental fate summary (2022.0) [relevance=4.0]
  - DEHP properties - GreenFacts/EU Risk Assessment (2008.0) [relevance=4.0]
  - DEHP properties - GreenFacts/EU Risk Assessment (2008.0) [relevance=4.0]

### cBack

**Base** (n=12)
- Distribution: lognormal
- Avg: 0.008613
- param1: -5.31415, param2: 1.23131
- CV: 1.175
- Method: Lognormal selected by AIC (n=12, AIC=-85.5) vs normal AIC=-73.2
- KS p-value: 0.0640
- Bootstrap 95% CI param1: (-6.004903484582793, -4.645846968419541)
- Bootstrap 95% CI param2: (0.6108329705994359, 1.5778459808389131)
- Sources:
  - EPA Urban Storm Water Preliminary Data Summary (NURP) (1983.0) [relevance=5.0]
  - EPA Urban Storm Water Preliminary Data Summary (NURP) (1983.0) [relevance=5.0]
  - Toxicological Profile for Di(2-Ethylhexyl)Phthalate (DEHP) - (2022.0) [relevance=4.0]
  - IARC monograph - DEHP in industrial and consumer products (2013.0) [relevance=4.0]
  - IARC monograph - DEHP in industrial and consumer products (2013.0) [relevance=4.0]

### halfbio

**Base** (n=14)
- Distribution: lognormal
- Avg: 2700
- param1: 4.36459, param2: 2.11936
- CV: 3.603
- Method: Lognormal selected by AIC (n=14, AIC=186.0) vs normal AIC=299.9
- KS p-value: 0.6874
- Bootstrap 95% CI param1: (3.4789694723416673, 5.574085451273852)
- Bootstrap 95% CI param2: (0.8865897452076332, 3.093728909868588)
- Sources:
  - Toxicological Profile for Di(2-Ethylhexyl)Phthalate (DEHP) - (2022.0) [relevance=4.0]
  - Toxicological Profile for Di(2-Ethylhexyl)Phthalate (DEHP) - (2022.0) [relevance=4.0]
  - Toxicological Profile for Di(2-Ethylhexyl)Phthalate (DEHP) - (2022.0) [relevance=4.0]
  - DEHP environmental fate - GreenFacts/EU Risk Assessment (2008.0) [relevance=3.0]
  - DEHP environmental fate - GreenFacts/EU Risk Assessment (2008.0) [relevance=3.0]

**Biochar** (n=4)
- Distribution: lognormal
- Avg: 36.27
- param1: 1.95835, param2: 2.67915
- CV: 1.155
- Method: Lognormal MLE (n=4)
- KS p-value: 0.8016
- Bootstrap 95% CI param1: (-0.34657359027997264, 4.336218935334875)
- Bootstrap 95% CI param2: (0.14587273345451912, 2.8640736470491466)
- Sources:
  - Mechanism of DEHP degradation by biochar and Arthrobacter sp (2023.0) [relevance=5.0]
  - Mechanism of DEHP degradation by biochar and Arthrobacter sp (2023.0) [relevance=5.0]
  - Effects of biochar pyrolysis temperature on DEHP removal in  (2021.0) [relevance=4.0]
  - Effects of biochar pyrolysis temperature on DEHP removal in  (2021.0) [relevance=4.0]

### skBack

**Base** (n=13)
- Distribution: lognormal
- Avg: 3.639
- param1: -0.966688, param2: 2.64734
- CV: 1.937
- Method: Lognormal selected by AIC (n=13, AIC=40.1) vs normal AIC=90.7
- KS p-value: 0.4070
- Bootstrap 95% CI param1: (-2.2776383321805707, 0.3940949239217607)
- Bootstrap 95% CI param2: (1.428989806131181, 3.5863583731976902)
- Sources:
  - IARC monograph - DEHP in industrial and consumer products (2013.0) [relevance=4.0]
  - IARC monograph - DEHP in industrial and consumer products (2013.0) [relevance=4.0]
  - Toxicological Profile for Di(2-Ethylhexyl)Phthalate (DEHP) - (2022.0) [relevance=4.0]
  - Toxicological Profile for Di(2-Ethylhexyl)Phthalate (DEHP) - (2022.0) [relevance=4.0]
  - Toxicological Profile for Di(2-Ethylhexyl)Phthalate (DEHP) - (2022.0) [relevance=4.0]

**Biochar** (n=2)
- Distribution: uniform
- Avg: 1.398e+04
- param1: 11800, param2: 16160
- CV: 0.090
- Method: Uniform(min, max) from 2 values
- Sources:
  - Competitive adsorption of DBP and DEHP onto fresh and oxidiz (2021.0) [relevance=5.0]
  - Competitive adsorption of DBP and DEHP onto fresh and oxidiz (2021.0) [relevance=5.0]
