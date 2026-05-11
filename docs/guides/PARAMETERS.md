# Parameters

The contaminant parameter database, random sampling for Monte Carlo, and the 17×6 contaminant-media test matrix.

## The database

The MPiRe parameter database holds **732 records** covering **17 contaminants × 6 media types × 10 parameters**, sourced from literature and lab tests with statistical distributions for uncertainty quantification.

Files:
- [data/parameters/parameter_database.csv](../../data/parameters/parameter_database.csv) — primary structured database
- [data/parameters/MPiRe contam summary v050825.xlsx](../../data/parameters/MPiRe%20contam%20summary%20v050825.xlsx) — original Excel workbook
- [data/parameters/schema.json](../../data/parameters/schema.json) — column definitions

### Contaminants (17)

| Category | Contaminants | Kd range (L/kg) |
|---|---|---|
| Metals (5) | Cadmium, Copper, Lead, Nickel, Zinc | 2.8 – 387.9 |
| Pesticides (5) | Atrazine, Bifenthrin, Carbendazim, Fipronil, Pentachlorophenol | 6.7 – 6,486 |
| PAHs (3) | Benzo[a]pyrene, Fluoranthene, Pyrene | 72 – 4,870 |
| Organics (3) | Caffeine, DEHP, TCPP | 49.7 – 282 |
| Nutrients (1) | SRP (soluble reactive phosphorus) | 19,000 |

**Caveat for SRP**: The base contaminant model misrepresents phosphorus chemistry. See [NUTRIENTS.md](NUTRIENTS.md).

### Media (6)

| Media | Type | Best for |
|---|---|---|
| Base | Standard sandy loam mix | General baseline |
| Biochar | Pyrolyzed organic matter | Organic contaminants |
| GAC | Granular activated carbon | PAHs, organics |
| Iron Filings | Zero-valent iron | Metals, phosphorus |
| Wood Chip | Organic carbon source | Denitrification |
| Zeolite | Aluminosilicate, ion exchange | NH₄⁺ |

### Parameters (10 per contaminant × media)

| Parameter | Symbol | Units | Description |
|---|---|---|---|
| Partition coefficient | Kd | L/kg | Sorption strength — most important |
| Sorption rate | alfak | s⁻¹ | Kinetic sorption rate constant |
| Biodegradation half-life | halfbio | days | First-order decay |
| Volatilization rate | Kvol | day⁻¹ | Pond-surface loss |
| Background concentration (water) | cBack | mg/L | Pre-existing in water phase |
| Background concentration (soil) | skBack | mg/kg | Pre-existing in sorbed phase |
| Molecular diffusion | Dm | m²/s | Aqueous diffusion |
| Plant uptake threshold | CPUmin | mg/L | Minimum c for uptake |
| Max plant uptake rate | Imax | mg/m²/s | Saturated uptake |
| Half-saturation for uptake | Km | mg/L | Monod constant |

### Statistical distributions

Each parameter record carries `Param1`, `Param2`, and `Distribution` columns:

| Distribution | Param1 | Param2 | Sampler |
|---|---|---|---|
| Uniform | min | max | `numpy.random.uniform(min, max)` |
| Normal | mean | std | `numpy.random.normal(mean, std)` (truncated at 0) |
| Lognormal | log-mean | log-std | `numpy.random.lognormal(mu, sigma)` |
| Constant | value | — | Returns `Param1` |

A **Reliability Score (1–5)** flags data quality: 1 = peer-reviewed measurements with replication; 5 = undocumented estimates. 107 records currently sit at Reliability = 5 and should be prioritized for validation.

---

## Random parameter sampling

The sampler lives at [tools/parameter_sampling/pollutant_parameter_sampler.py](../../tools/parameter_sampling/pollutant_parameter_sampler.py).

### Single-parameter sample

```python
from tools.parameter_sampling.pollutant_parameter_sampler import PollutantParameterSampler

sampler = PollutantParameterSampler()

# Pull 100 Kd samples for Copper on Base media
kd_samples = sampler.sample_parameter('Copper', 'Base', 'Kd', n_samples=100)
```

### Full parameter set

```python
from tools.parameter_sampling.pollutant_parameter_sampler import sample_pollutant_parameters

# Sample all 10 parameters at once
params = sample_pollutant_parameters('Copper', 'Base', n_samples=1000)
# Returns dict: {'Kd': [...], 'alfak': [...], 'halfbio': [...], ...}
```

### Latin Hypercube Sampling

For better space-filling than independent random samples (recommended for Monte Carlo with > 100 runs):

```python
samples = sampler.sample_parameter_set('Copper', 'Base', n_samples=500, method='lhs')
```

### Writing samples to model inputs

Each sample becomes a `contam.txt` for a simulation:

```python
from project_paths import input_path

for i, p in enumerate(samples):
    with input_path('contam.txt').open('w') as f:
        f.write(f"{p['halfbio']}\n")  # line 1
        f.write(f"{p['Kd']}\n")        # line 2
        f.write(f"{p['alfak']}\n")     # line 3
        # ... remaining lines per contam.txt format
    # Run hydraulics + transport for this sample
```

The schema for `contam.txt` is documented in [data/inputs/contam.ReadMe.txt](../../data/inputs/contam.ReadMe.txt).

---

## Contaminant × media test matrix (102 cases)

To compare bioretention performance across **all** combinations of contaminants and media, run the full matrix using average parameter values from the database.

```bash
python analysis/run_contaminant_media_matrix.py
```

Tests each of the 17 contaminants against each of the 6 media types under the same 2018 hydraulic conditions (365-day simulation, 280 m² cell, dt = 100s).

### Outputs

```
outputs/contaminant_media_matrix_results.csv      # All 102 results, one row per case
outputs/contaminant_media_matrix_summary.txt      # Ranked summary
outputs/plots/contaminant_media_matrix_*.png      # Heatmaps and comparisons
```

Visualize results:
```bash
python analysis/visualize_contaminant_media_matrix.py
```

Quick validation (3 cases, ~15 min):
```bash
python analysis/test_contaminant_media_matrix.py
```

### Expected results

- **Best removal**: GAC + PAHs (Kd > 10⁵, > 99% removal)
- **Worst removal**: Base + NO3 (low Kd, no biodegradation in the dt window)
- **Most surprising**: Some media reduce performance for certain contaminants — e.g., Wood Chip releases DOC that mobilizes some metals

The matrix reveals media-contaminant pairings worth experimental validation, and stress-tests numerical stability at extreme Kd combinations (e.g., GAC + Benzo[a]pyrene with Kd ≈ 10⁷).

---

## See also

- [SENSITIVITY.md](SENSITIVITY.md) — varying parameters within a single contaminant
- [PARAMETER_SENSITIVITY_RANGES.md](PARAMETER_SENSITIVITY_RANGES.md) — min/max ranges for all model parameters
- [MODEL_LIMITATIONS.md](MODEL_LIMITATIONS.md) — known issues with linear sorption at extreme Kd
- [tools/parameter_database/](../../tools/parameter_database/) — database management utilities (validation, distribution fitting, lit search)
