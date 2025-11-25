# Pollutant Parameter Sampling Guide

**Purpose**: Random sampling of pollutant parameters for Monte Carlo analysis and sensitivity studies

**Source**: MPiRe contam summary v050825.xlsx

---

## Database Overview

### Available Parameters

**17 Contaminants:**
1. Nickel (Kd = 2.8 L/kg)
2. Atrazine (Kd = 6.7 L/kg)
3. DEHP (Kd = 49.7 L/kg)
4. Benzo[a]pyrene (Kd = 72.2 L/kg)
5. Zinc (Kd = 86.9 L/kg)
6. Pentachlorophenol (Kd = 88.0 L/kg)
7. Carbendazim (Kd = 91.3 L/kg)
8. Cadmium (Kd = 95.3 L/kg)
9. Lead (Kd = 101.0 L/kg)
10. Fipronil (Kd = 102.3 L/kg)
11. TCPP (Kd = 152.4 L/kg)
12. Caffeine (Kd = 282.2 L/kg)
13. Copper (Kd = 387.9 L/kg)
14. Fluoranthene (Kd = 1,124 L/kg)
15. Pyrene (Kd = 4,870 L/kg)
16. Bifenthrin (Kd = 6,486 L/kg)
17. SRP (Kd = 19,000 L/kg)

**6 Media Types:**
- Base (standard bioretention soil)
- Biochar (engineered carbon amendment)
- GAC (granular activated carbon)
- Zeolite (ion exchange media)
- Iron Filings (for metals)
- Wood Chip (organic media)

**10 Parameters per Contaminant:**
- **Kvol**: Volatilization rate constant (1/d)
- **alfak**: Sorption rate constant (1/s)
- **halfbio**: Biodegradation half-life (days)
- **Kd**: Partition coefficient (L/kg) ← **Most important**
- **cBack**: Background concentration in water (mg/L)
- **skBack**: Background sorbed concentration (mg/kg)
- **Dm**: Molecular diffusion coefficient (m²/s)
- **CPUmin**: Minimum concentration for plant uptake (mg/L)
- **Imax**: Maximum plant uptake rate (mg/m²/s)
- **Km**: Half-saturation constant for uptake (mg/L)

---

## Parameter Distributions

Each parameter has an associated probability distribution:

### 1. Uniform Distribution
```
Param1 = minimum value
Param2 = maximum value
Sample: uniform(min, max)
```
**Example**: Atrazine Kvol in Base media
- Min: 0.01229 1/d
- Max: 0.01843 1/d

### 2. Normal Distribution
```
Param1 = mean
Param2 = standard deviation
Sample: normal(mean, std)
Note: Truncated at 0 for physical parameters
```
**Example**: Copper Kd in Base media
- Mean: 387.9 L/kg
- Std: 239.4 L/kg

### 3. Lognormal Distribution
```
Param1 = ln(mean) = μ
Param2 = ln(std) = σ
Sample: lognormal(μ, σ)
```
**Example**: Atrazine halfbio in Base media
- μ: 3.6
- σ: 0.696

### 4. Deterministic (No Distribution)
```
Distribution = NaN or missing
Use Avg value directly
```
**Example**: Copper Dm in Base media
- Fixed value: 7.33×10⁻¹⁰ m²/s

---

## Kd Range Analysis

### Kd by Contaminant (Base Media)

| Category | Kd Range (L/kg) | Contaminants | Sorption Behavior |
|----------|-----------------|--------------|-------------------|
| **Very Low** | < 10 | Nickel (2.8), Atrazine (6.7) | Mobile, minimal retention |
| **Low** | 10-100 | DEHP (49.7), BaP (72.2), Zn (86.9), Pentachloro (88), Carbendazim (91.3), Cd (95.3) | Low-moderate retention |
| **Medium** | 100-1000 | Lead (101), Fipronil (102.3), TCPP (152.4), Caffeine (282.2), Copper (387.9) | Moderate-high retention |
| **High** | 1000-10000 | Fluoranthene (1,124), Pyrene (4,870), Bifenthrin (6,486) | High retention |
| **Very High** | > 10000 | SRP (19,000) | Very strong retention |

### Kd Range Across Media Types

**Contaminant with largest media effect: Atrazine**
- Base: 6.7 L/kg
- Biochar: 24,000 L/kg (3,582× increase!)
- GAC: 160,000 L/kg (23,881× increase!)

**Contaminant with smallest media effect: Bifenthrin**
- Base: 6,486 L/kg
- GAC: 7,253 L/kg (1.1× change)

---

## Usage Examples

### Example 1: Sample Single Parameter

```python
from pollutant_parameter_sampler import PollutantParameterSampler

sampler = PollutantParameterSampler()

# Sample Kd for Lead in Base media (10 samples)
kd_samples = sampler.sample_parameter('Lead', 'Base', 'Kd', n_samples=10, seed=42)
print(f"Kd samples: {kd_samples}")
# Output: [102.4, 95.8, 108.7, ...] L/kg
```

### Example 2: Sample All Parameters for One Contaminant

```python
# Get complete parameter set for Copper in Base media
params = sampler.sample_all_parameters('Copper', 'Base', n_samples=1, seed=42)

print(f"Kd: {params['Kd']:.2f} L/kg")
print(f"halfbio: {params['halfbio']:.2e} days")
print(f"alfak: {params['alfak']:.2e} 1/s")
```

### Example 3: Generate Monte Carlo Parameter Sets

```python
# Generate 1000 parameter sets for uncertainty analysis
mc_params = sampler.sample_all_parameters('Copper', 'Base', n_samples=1000, seed=42)

# Each parameter is now an array of 1000 values
import numpy as np
print(f"Kd range: {np.min(mc_params['Kd']):.1f} to {np.max(mc_params['Kd']):.1f} L/kg")
```

### Example 4: Compare Media Types

```python
# Sample Kd for Lead across all media types
for media in ['Base', 'Biochar', 'GAC', 'Zeolite']:
    kd = sampler.sample_parameter('Lead', media, 'Kd', n_samples=1, seed=42)
    print(f"{media:10s}: Kd = {kd:.1f} L/kg")

# Output:
# Base      : Kd = 103.5 L/kg
# Biochar   : Kd = 559.8 L/kg
# GAC       : Kd = 1455.2 L/kg
# Zeolite   : Kd = 2710.3 L/kg
```

### Example 5: Get Parameter Info

```python
# Check distribution type and parameters
info = sampler.get_parameter_info('Atrazine', 'Base', 'Kd')
print(f"Distribution: {info['distribution']}")
print(f"Mean: {info['param1']} {info['units']}")
print(f"Std Dev: {info['param2']} {info['units']}")
```

---

## Monte Carlo Simulation Workflow

### Step 1: Define Simulation Parameters

```python
contaminant = 'Copper'
media = 'Base'
n_realizations = 1000  # Number of Monte Carlo runs
```

### Step 2: Generate Parameter Sets

```python
from pollutant_parameter_sampler import sample_pollutant_parameters

# Generate 1000 parameter sets
mc_params = sample_pollutant_parameters(contaminant, media, n_samples=n_realizations, seed=42)
```

### Step 3: Run Simulations

```python
results = []

for i in range(n_realizations):
    # Extract parameters for this realization
    kd = mc_params['Kd'][i]
    halfbio = mc_params['halfbio'][i]
    alfak = mc_params['alfak'][i]

    # Update contam.txt with these parameters
    write_contam_file(kd, halfbio, alfak, ...)

    # Run hydraulics and transport
    run_hydraulics()
    run_transport()

    # Collect results
    results.append(read_mass_balance())
```

### Step 4: Analyze Results

```python
import numpy as np
import matplotlib.pyplot as plt

removal_efficiencies = [r['removal_efficiency'] for r in results]

print(f"Mean removal: {np.mean(removal_efficiencies):.1f}%")
print(f"Std dev: {np.std(removal_efficiencies):.1f}%")
print(f"95% CI: [{np.percentile(removal_efficiencies, 2.5):.1f}%, "
      f"{np.percentile(removal_efficiencies, 97.5):.1f}%]")

plt.hist(removal_efficiencies, bins=50)
plt.xlabel('Removal Efficiency (%)')
plt.ylabel('Frequency')
plt.title(f'{contaminant} Removal Efficiency Distribution (n={n_realizations})')
plt.savefig('removal_distribution.png')
```

---

## Key Insights from Parameter Analysis

### 1. Kd Variation Across Media

**Amendments dramatically increase sorption for some contaminants:**

| Contaminant | Base Kd | GAC Kd | Enhancement Factor |
|-------------|---------|--------|-------------------|
| Atrazine | 6.7 | 160,000 | 23,881× |
| Pyrene | 4,870 | 7,534,717 | 1,547× |
| Fluoranthene | 1,124 | 14,220,108 | 12,650× |

**Metals show moderate enhancement:**

| Metal | Base Kd | Zeolite Kd | Enhancement Factor |
|-------|---------|------------|-------------------|
| Lead | 101 | 2,746 | 27× |
| Nickel | 2.8 | 2,430 | 862× |
| Copper | 388 | 387 | 1× (no effect) |

### 2. Biodegradation Variability

Most contaminants have **highly uncertain biodegradation rates**:
- Atrazine: halfbio = 54 ± 45 days (lognormal)
- Benzo[a]pyrene: halfbio = 456 days (median, lognormal σ=2.3)

Some are **effectively non-degrading**:
- Copper, Lead, Zinc, Nickel: halfbio = 10¹⁰ days (inert)

### 3. Sorption Kinetics

**Fast sorption** (alfak > 10⁻⁴ 1/s):
- Wood chip amendments
- Atrazine (some media)

**Slow sorption** (alfak < 10⁻⁶ 1/s):
- Metals on Base media
- Allows breakthrough before equilibrium

### 4. Volatilization

**Significant** (Kvol > 0.01 1/d):
- Atrazine: 0.0154 1/d

**Negligible** (Kvol ≈ 0):
- All metals
- Most PAHs

---

## Recommended Parameter Sampling Strategies

### Strategy 1: Latin Hypercube Sampling (LHS)

For **global sensitivity analysis** with fewer runs:

```python
from scipy.stats import qmc

sampler = qmc.LatinHypercube(d=3, seed=42)  # 3 parameters
samples = sampler.random(n=100)  # 100 samples

# Convert uniform [0,1] samples to parameter distributions
# Example for Kd (normal distribution)
from scipy.stats import norm
kd_dist = sampler.get_parameter_info('Copper', 'Base', 'Kd')
kd_samples = norm.ppf(samples[:, 0], loc=kd_dist['param1'], scale=kd_dist['param2'])
```

### Strategy 2: Pure Random Sampling

For **Monte Carlo uncertainty quantification**:

```python
# Already implemented in PollutantParameterSampler
mc_params = sampler.sample_all_parameters('Copper', 'Base', n_samples=1000, seed=42)
```

### Strategy 3: Factorial Design

For **main effects** with discrete levels:

```python
# Test low, medium, high Kd values
kd_levels = [100, 500, 2000]  # L/kg

for kd in kd_levels:
    # Run simulation with fixed Kd
    run_simulation(kd=kd)
```

---

## Files in This Framework

### Core Files:
- **pollutant_parameter_sampler.py**: Main sampling tool
- **explore_pollutant_parameter_ranges.py**: Analysis and visualization
- **MPiRe contam summary v050825.xlsx**: Parameter database (source)

### Generated Files:
- **kd_ranges.png**: Visualization of Kd ranges
- **POLLUTANT_PARAMETER_SAMPLING_GUIDE.md**: This documentation

---

## Integration with Existing Test Framework

### Option 1: Extend run_pollutant_test_matrix.py

Add random parameter sampling to existing test matrix:

```python
from pollutant_parameter_sampler import sample_pollutant_parameters

# For each test case
for test_case in test_matrix:
    pollutant = test_case['pollutant']

    # Sample parameters randomly
    params = sample_pollutant_parameters(pollutant, 'Base', n_samples=1, seed=test_case['seed'])

    # Update contam.txt
    update_contam_file(
        Kd=params['Kd'][0],
        halfbio=params['halfbio'][0],
        alfak=params['alfak'][0]
    )

    # Run simulation
    run_test_case(test_case)
```

### Option 2: Create New Monte Carlo Runner

```python
# run_monte_carlo_analysis.py

from pollutant_parameter_sampler import PollutantParameterSampler
import numpy as np

sampler = PollutantParameterSampler()

contaminant = 'Copper'
media = 'Base'
n_runs = 100

# Generate all parameter sets
all_params = sampler.sample_all_parameters(contaminant, media, n_samples=n_runs, seed=42)

for i in range(n_runs):
    print(f"Run {i+1}/{n_runs}")

    # Extract parameters for this run
    kd = all_params['Kd'][i]
    halfbio = all_params['halfbio'][i]

    # Update input files
    update_contam_txt(Kd=kd, HalfBio=halfbio)

    # Run simulation
    os.system('python3 hydraulics.py')
    os.system('python3 transport.py')

    # Save results with run number
    save_results(run_id=i, kd=kd, halfbio=halfbio)
```

---

## Future Enhancements

1. **Correlation structure**: Account for parameter correlations (e.g., Kd vs alfak)
2. **Media blending**: Sample media composition (% biochar, % GAC, etc.)
3. **Spatial variability**: Add within-cell parameter heterogeneity
4. **Temporal variation**: Time-varying degradation rates
5. **Competitive sorption**: Multi-contaminant Kd reduction

---

## References

- **Database source**: MPiRe contam summary v050825.xlsx
- **HPC Monte Carlo**: MPiRe BRC MC_052925.py (reference implementation)
- **Literature**: See "References" column in Excel file for each parameter

---

## Quick Start

```bash
# 1. Load the sampler
python3 -c "from pollutant_parameter_sampler import *; sampler = PollutantParameterSampler()"

# 2. Explore parameter ranges
python3 explore_pollutant_parameter_ranges.py

# 3. View Kd visualization
# Open kd_ranges.png

# 4. Sample parameters in your code
python3
>>> from pollutant_parameter_sampler import sample_pollutant_parameters
>>> params = sample_pollutant_parameters('Copper', 'Base', n_samples=10, seed=42)
>>> print(params['Kd'])
```

**You now have a complete framework for random parameter sampling!**
