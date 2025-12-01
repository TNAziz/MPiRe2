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

**Current Configuration**: 280 m² bioretention cell, 365-day simulation (2018 storm data, dt=100s)

## Quick Start

### Run the Model

```bash
# Run hydraulics and transport
python3 core/hydraulics.py
python3 core/transport.py

# Results saved to outputs/
```

### Key Configuration
- **Cell size**: 280 m²
- **Timestep**: 100 seconds (adjustable in geom.txt)
- **Duration**: 365 days (315,355 timesteps)
- **Storm data**: 2018 field measurements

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
├── analysis/               # Analysis and sensitivity scripts
│   ├── run_contaminant_sensitivity.py     # Contaminant parameter sensitivity (Kd, t_1/2, Kvol, alpha_k)
│   ├── test_contaminant_sensitivity.py    # Validation test for sensitivity analysis
│   ├── regenerate_contaminant_reports.py  # Regenerate plots from saved results
│   ├── run_sensitivity_analysis_oat.py    # One-at-a-time sensitivity (general)
│   ├── run_sensitivity_analysis_2d.py     # 2D parameter space exploration
│   ├── visualize_sensitivity_results.py   # Visualization utilities
│   ├── compare_timesteps_comprehensive.py # Timestep comparison analysis
│   ├── compare_timesteps_simple.py        # Simple timestep comparison
│   ├── compare_single_test.py             # Single test comparison
│   ├── resample_to_20s.py                 # Resample data to 20s resolution
│   └── analyze_timescales.py              # Timescale analysis
│
├── tools/                  # Utility scripts
│   ├── parameter_sampling/ # Random parameter sampling for Monte Carlo
│   ├── data_preparation/   # Data processing and input generation
│   ├── analysis/           # Results analysis and post-processing
│   └── testing/            # Test frameworks and validation
│
├── hpc/                    # HPC cluster scripts
│   ├── DegradationHPC_v012725.py  # HPC transport model
│   ├── HydraulicsHPC_v042924.py   # HPC hydraulics model
│   ├── MPiRe BRC MC_052925.py     # Monte Carlo runner
│   ├── array_submit.sh            # Array job submission script
│   └── MCsubmit.sh                # Monte Carlo submission script
│
├── docs/                   # Documentation
│   ├── architecture/       # Code design and architecture
│   ├── setup/              # Setup and configuration guides
│   ├── results/            # Test results and analysis reports
│   ├── guides/             # Active user guides and analysis documentation
│   │   ├── CONTAMINANT_SENSITIVITY_GUIDE.md          # Contaminant sensitivity analysis guide
│   │   ├── CONTAMINANT_SENSITIVITY_QUICKSTART.md     # Quick reference for sensitivity
│   │   ├── CONTAMINANT_SENSITIVITY_HYDRAULIC_CONDITIONS.md  # Hydraulic conditions used
│   │   ├── MODEL_EQUATIONS_VERIFICATION.md           # Equation verification vs. literature
│   │   ├── PARAMETER_SENSITIVITY_RANGES.md           # Parameter ranges for sensitivity
│   │   ├── SENSITIVITY_ANALYSIS_GUIDE.md             # General sensitivity guide
│   │   ├── SENSITIVITY_ANALYSIS_README.md            # Sensitivity README
│   │   ├── MASS_BALANCE_REVIEW.md                    # Mass balance framework
│   │   ├── SIMULATION_OUTPUTS_GUIDE.md               # Output file documentation
│   │   ├── TIMESTEP_COMPARISON_INSTRUCTIONS.md       # Timestep testing guide
│   │   └── ... (14 total guide files)
│   └── archive/            # Historical documentation (bug fixes, investigations)
│       └── ... (28 archived debug/fix documents)
│
├── data/                   # Data files
│   ├── raw/                # Original 2018 storm data (73 days)
│   ├── inputs/             # Model input files (design, geom, contam, etc.)
│   └── parameters/         # Parameter databases (17 contaminants, 6 media)
│
├── outputs/                # Simulation outputs (gitignored, except comparison reports)
│   ├── MASS_BALANCE_COMPARISON.md       # Original vs Updated model comparison
│   ├── TECHNICAL_CODE_COMPARISON.md     # Code-level analysis (42.82% vs 0.0002%)
│   └── CLOSURE_METHOD_VALIDATION.md     # Validation of closure-based tracking
│
├── figures/                # Generated visualizations
├── legacy/                 # Deprecated debug/investigation scripts
│
├── baseline_original/      # Original model code (pre-improvements) for comparison
│   ├── core/               # Original hydraulics & transport (13 m² cell)
│   ├── inputs_original/    # Original input parameters
│   ├── README.md           # Baseline documentation
│   └── CHANGES_FROM_BASELINE.md  # Detailed list of improvements
│
├── Original Model from Leah/  # Leah's Excel-based model (Jan 2025) for validation
│   ├── Degradation_v012725.py      # Pollutant transport & fate
│   ├── Hydraulics_v042924.py       # 3-zone hydraulic model
│   ├── MPiRe BRC Wrap_v012725.py   # Main wrapper (20-year simulations)
│   ├── Nutrient_v012525.py         # Nutrient cycling module
│   └── test_single_case.py         # Single-case comparison script
│
├── project_paths.py        # Centralized path management
├── requirements.txt        # Python dependencies
├── QUICK_START.md          # Quick start guide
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

### Validated Performance (280 m² cell, 365-day simulation)
- **Mobile pollutants** (NO3): 93.7% removal, ~1.4% overflow
- **Metals** (Copper, Lead): 86-99% removal, ~12% overflow
- **Mass balance errors**: All < 0.01% (closure-based tracking)

## Documentation

### Getting Started
- [Quick Start](QUICK_START.md) - Get up and running quickly
- [Setup Guide](docs/setup/SETUP_1YEAR_SIMULATION_GUIDE.md) - Configure 73-day simulation
- [Parameter Correction](docs/setup/PARAMETER_CORRECTION.md) - Cell sizing details

### Sensitivity Analysis
- [Contaminant Sensitivity Guide](docs/guides/CONTAMINANT_SENSITIVITY_GUIDE.md) - Complete guide for Kd, t_1/2, Kvol, alpha_k
- [Quick Start Guide](docs/guides/CONTAMINANT_SENSITIVITY_QUICKSTART.md) - Run sensitivity analysis in 5 minutes
- [Hydraulic Conditions](docs/guides/CONTAMINANT_SENSITIVITY_HYDRAULIC_CONDITIONS.md) - 2018 field data details
- [Model Equations Verification](docs/guides/MODEL_EQUATIONS_VERIFICATION.md) - Equation validation vs. literature
- [Parameter Ranges](docs/guides/PARAMETER_SENSITIVITY_RANGES.md) - Sensitivity parameter ranges

### User Guides
- [Simulation Outputs](docs/guides/SIMULATION_OUTPUTS_GUIDE.md) - Understanding output files
- [Mass Balance Framework](docs/guides/MASS_BALANCE_REVIEW.md) - Mass tracking and closure
- [Running Tests](docs/guides/RUNNING_TESTS_INSTRUCTIONS.md) - Test execution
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
- **Time step**: dt = 100 seconds
- **Simulation**: 365 days (315,355 timesteps)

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

### Run Sensitivity Analysis

```bash
# Contaminant parameter sensitivity (Kd, t_1/2, Kvol, alpha_k)
python analysis/run_contaminant_sensitivity.py

# Results saved to:
#   outputs/contaminant_sensitivity_results.csv
#   outputs/contaminant_sensitivity_summary.txt
#   outputs/plots/contaminant_sensitivity_comprehensive.png
```

### Compare Timesteps

```bash
# Compare different timestep sizes (e.g., 20s vs 100s)
python analysis/compare_timesteps_simple.py
```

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

## Model Evolution & Validation

This repository preserves original models for comparison and validation:

### Baseline Comparison (baseline_original/)
- **`baseline_original/`** - Original model (13 m² cell, pre-improvements)
- **Key improvements**: Cell sizing (13→280 m²), mass balance (<0.01% error), testing suite
- See [baseline_original/README.md](baseline_original/README.md) for details

### Original Model Validation (Original Model from Leah/)
**Direct comparison with Leah's January 2025 Excel-based implementation**

**Configuration**: Both models tested at 280 m², Copper (Kd=200 L/kg), 365 days

| Metric | Original Model | Updated Model | Improvement |
|--------|---------------|---------------|-------------|
| **Mass Balance Error** | 42.82% | 0.0002% | **214,000×** |
| **Removal Efficiency** | 53.55% | 86.05% | +61% |
| **Numerical Stability** | 621 errors | 0 errors | Stable ✅ |

**Root Cause**: Original uses concentration-based storage (underflows for high Kd), Updated uses closure-based cumulative tracking.

**Detailed Reports**:
- `outputs/MASS_BALANCE_COMPARISON.md` - Performance comparison
- `outputs/TECHNICAL_CODE_COMPARISON.md` - Code-level analysis
- `outputs/CLOSURE_METHOD_VALIDATION.md` - Methodology validation

**Key Validation**: Closure-based tracking validated by:
- Low-Kd agreement (Nitrate: 0.3% discrepancy)
- Independent water balance (99.68% recovery)
- Compartment-level mass balance (<0.01% each)
- Tracer test (matches analytical solution)
- Physical concentration profiles

## Version History

- **v2.1** (2025-12): Validated against original model, confirmed 214,000× mass balance improvement
- **v2.0** (2025-11): Reorganized structure, added mass balance framework, corrected cell sizing
- **v1.x** (pre-2025-11): Original implementation (commit 29372aa)

---

## Comparison & Validation Tools

### Run Model Comparison
```bash
# Compare updated model across contaminant range
python3 tools/comparison/run_parameter_sweep.py --quick      # 3 cases
python3 tools/comparison/run_parameter_sweep.py --standard   # 9 cases

# Compare configurations between models
python3 tools/comparison/model_input_adapter.py

# Single-case original model test
python3 "Original Model from Leah/test_single_case.py"
```

### Key Findings
- **Closure-based tracking**: Prevents mass loss from concentration underflow
- **Original model limitation**: Unsuitable for Kd > 10 L/kg (metals, PAHs)
- **Updated model validated**: <0.01% error across Kd = 0.5 to 20,000 L/kg
- **Input data verified**: Both models use identical hydrographs, PET data

---

**Model**: MPiRe2 Bioretention Cell
**Configuration**: 280 m² cell, dt=100s, 365-day simulation
**Last Updated**: 2025-12-01
