# MPiRe2 - Bioretention Cell Modeling

Multi-Phase Reactive Transport Model for bioretention cell performance prediction.

**Original model**: Anja Randelovic
**Modifications by**: Leah Weaver, Tarek Aziz

## Overview

MPiRe2 simulates hydraulic and pollutant fate processes in bioretention cells, including:
- **Hydraulics**: Pond, filter, and submerged zone water balance
- **Transport**: Advection, dispersion, sorption (kinetic & equilibrium)
- **Fate**: Biodegradation, volatilization
- **Mass tracking**: Comprehensive mass balance with closure-based accounting

**Current Configuration**: 280 m² bioretention cell, 73-day simulation (2018 storm data)

## Quick Start

### Run the Model

```bash
# Run hydraulics and transport
python3 core/hydraulics.py
python3 core/transport.py

# Results saved to outputs/
```

### Run Validation Test

```bash
# Quick 3-case test (NO3, Copper, Lead)
python3 tools/testing/run_quick_test.py --yes

# Analyze results
python3 tools/analysis/analyze_test_matrix_results.py
```

### Sample Random Parameters

```python
from tools.parameter_sampling.pollutant_parameter_sampler import PollutantParameterSampler

sampler = PollutantParameterSampler()
kd_samples = sampler.sample_parameter('Copper', 'Base', 'Kd', n_samples=100)
```

## Repository Structure

```
MPiRe2/
├── core/                   # Main simulation models
│   ├── hydraulics.py       # Hydraulic model
│   └── transport.py        # Transport & fate model
│
├── tools/                  # Utility scripts
│   ├── parameter_sampling/ # Random parameter sampling for Monte Carlo
│   ├── data_preparation/   # Data processing and input generation
│   ├── analysis/           # Results analysis and post-processing
│   └── testing/            # Test frameworks and validation
│
├── hpc/                    # HPC cluster scripts (Monte Carlo, 91,800 runs)
│
├── docs/                   # Documentation
│   ├── architecture/       # Code design and architecture
│   ├── setup/              # Setup and configuration guides
│   ├── results/            # Test results and analysis reports
│   └── guides/             # User guides and tutorials
│
├── data/                   # Data files
│   ├── raw/                # Original 2018 storm data (73 days)
│   ├── inputs/             # Model input files (design, geom, contam, etc.)
│   └── parameters/         # Parameter databases (17 contaminants, 6 media)
│
├── outputs/                # Simulation outputs (gitignored)
├── figures/                # Generated visualizations
├── legacy/                 # Deprecated debug/investigation scripts
│
├── baseline_original/      # Original model code (pre-improvements) for comparison
│   ├── core/               # Original hydraulics & transport (13 m² cell)
│   ├── inputs_original/    # Original input parameters
│   ├── README.md           # Baseline documentation
│   └── CHANGES_FROM_BASELINE.md  # Detailed list of improvements
│
├── project_paths.py        # Centralized path management
└── README.md               # This file
```

Each folder contains its own README with detailed documentation.

## Key Features

### Mass Balance Framework ✓
- Comprehensive tracking of all mass pathways
- Closure-based accounting for high-Kd accuracy
- Handles numerical underflow (concentrations → 0)
- Mass balance errors < 0.01%

### Adaptive Sorption Models
- **Kinetic** (R ≤ 10): Two-site model with alfak rate constant
- **Equilibrium** (R > 10): Instantaneous partitioning
- Handles Kd range: 0.5 to 20,000 L/kg

### Random Parameter Sampling
- 17 contaminants × 6 media types × 10 parameters
- Uniform, normal, and lognormal distributions
- Monte Carlo uncertainty quantification
- Latin Hypercube Sampling support

### Validated Performance (280 m² cell)
- **Mobile pollutants** (NO3): 3.8% removal, ~2% overflow
- **Metals** (Copper, Lead): 97-98% removal, ~2% overflow
- **Mass balance errors**: All < 0.01%

## Documentation

### Getting Started
- [Setup Guide](docs/setup/SETUP_1YEAR_SIMULATION_GUIDE.md) - Configure 73-day simulation
- [Parameter Correction](docs/setup/PARAMETER_CORRECTION.md) - Cell sizing details

### User Guides
- [Running Tests](docs/guides/RUNNING_TESTS_INSTRUCTIONS.md) - Test execution
- [Mass Balance Output](docs/guides/MASS_BALANCE_OUTPUT_DOCUMENTATION.md) - Output documentation
- [Parameter Sampling](docs/guides/POLLUTANT_PARAMETER_SAMPLING_GUIDE.md) - Monte Carlo guide

### Model Understanding
- [Code Architecture](docs/architecture/CODE_ARCHITECTURE_REVIEW.md) - Model overview
- [Test Matrix Design](docs/guides/TEST_MATRIX_DESIGN.md) - Testing strategy

### Results
- [Test Results](docs/results/QUICK_TEST_RESULTS_SUMMARY.md) - Validation summary
- [Cell Sizing Comparison](docs/results/CORRECTED_TEST_COMPARISON.md) - Before/after analysis

## Data Files

### Raw Data (data/raw/)
- **2018 Hydro and Pollutographs**: 73-day storm record
- **2018 PET**: Daily evapotranspiration

### Current Configuration (data/inputs/)
- **Cell size**: 280 m²
- **Filter depth**: 0.457 m
- **Time step**: dt = 20 seconds
- **Simulation**: 73 days (315,355 timesteps)

### Parameter Database (data/parameters/)
- **17 contaminants**: Nickel, Atrazine, Copper, Lead, Pyrene, etc.
- **6 media types**: Base, Biochar, GAC, Zeolite, Iron Filings, Wood Chip
- **Kd range**: 2.8 to 19,000 L/kg

## Dependencies

```bash
pip install numpy matplotlib pandas openpyxl
```

## Testing

### Quick Validation (15 minutes)
```bash
python3 tools/testing/run_quick_test.py --yes
```

### Full Test Matrix (45 minutes)
```bash
python3 tools/testing/run_pollutant_test_matrix.py
```

## Common Tasks

### Change Cell Size

Edit `data/inputs/design.txt` (lines 1-3) and `geom.txt` (line 1)

### Change Pollutant

Edit `data/inputs/contam.txt` or use parameter sampler

### Run Monte Carlo

```python
from tools.parameter_sampling.pollutant_parameter_sampler import sample_pollutant_parameters

params = sample_pollutant_parameters('Copper', 'Base', n_samples=1000)
# Run simulations with each parameter set
```

## Model Evolution

This repository preserves the original baseline model for comparison:
- **`baseline_original/`** - Original model (13 m² cell, pre-improvements)
- **`CHANGES_FROM_BASELINE.md`** - Detailed list of improvements

See [baseline_original/README.md](baseline_original/README.md) for original configuration and performance.

**Key improvements documented**:
- Cell sizing correction: 13 m² → 280 m² (21× increase)
- Mass balance framework: <0.01% error (was 0-55%)
- Removal efficiency: 20% → 97-98% for metals (393% increase)
- Repository organization: Professional structure
- Testing infrastructure: Comprehensive quality assurance

## Version History

- **v2.0** (2025-11): Reorganized structure, added mass balance framework, corrected cell sizing
- **v1.x** (pre-2025-11): Original implementation (commit 29372aa)

---

**Model**: MPiRe2 Bioretention Cell
**Configuration**: 280 m² cell, dt=20s, 73-day simulation
**Last Updated**: 2025-11-19
