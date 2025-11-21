# MPiRe2 Repository Reorganization Plan

## Current Issues
- 40+ Python scripts in root directory
- 15+ markdown documentation files in root
- Test scripts mixed with core model files
- Hard to find what you need

## Proposed Structure

```
MPiRe2/
├── README.md                          # Main overview and quick start
│
├── core/                              # Core simulation models
│   ├── hydraulics.py
│   ├── transport.py
│   └── README.md
│
├── tools/                             # Utility scripts and tools
│   ├── parameter_sampling/
│   │   ├── pollutant_parameter_sampler.py
│   │   ├── explore_pollutant_parameter_ranges.py
│   │   └── README.md
│   ├── data_preparation/
│   │   ├── prepare_1year_simulation.py
│   │   ├── smooth_hydrograph.py
│   │   └── README.md
│   ├── analysis/
│   │   ├── analyze_test_matrix_results.py
│   │   ├── batch_mass_balance_analysis.py
│   │   ├── comprehensive_mass_tracking.py
│   │   └── README.md
│   └── testing/
│       ├── run_quick_test.py
│       ├── run_pollutant_test_matrix.py
│       ├── test_mass_conservation.py
│       └── README.md
│
├── hpc/                               # HPC cluster scripts
│   ├── DegradationHPC_v012725.py
│   ├── HydraulicsHPC_v042924.py
│   ├── MPiRe BRC MC_052925.py
│   ├── array_submit.sh
│   ├── MCsubmit.sh
│   └── README.md
│
├── docs/                              # All documentation
│   ├── architecture/
│   │   ├── CODE_ARCHITECTURE_REVIEW.md
│   │   └── model_overview.md
│   ├── setup/
│   │   ├── SETUP_1YEAR_SIMULATION_GUIDE.md
│   │   ├── PARAMETER_CORRECTION.md
│   │   └── installation.md
│   ├── results/
│   │   ├── QUICK_TEST_RESULTS_SUMMARY.md
│   │   ├── CORRECTED_TEST_COMPARISON.md
│   │   └── 2018_DATA_REVIEW.md
│   ├── guides/
│   │   ├── POLLUTANT_PARAMETER_SAMPLING_GUIDE.md
│   │   ├── MASS_BALANCE_OUTPUT_DOCUMENTATION.md
│   │   ├── RUNNING_TESTS_INSTRUCTIONS.md
│   │   └── TEST_MATRIX_DESIGN.md
│   └── README.md
│
├── data/                              # Data files
│   ├── raw/                           # Original data (2018 CSV files)
│   │   ├── 2018 Hydro and Pollutographs Smoothed_updated t100.csv
│   │   ├── 2018 PET.csv
│   │   └── README.md
│   ├── inputs/                        # Model input files
│   │   ├── design.txt
│   │   ├── geom.txt
│   │   ├── contam.txt
│   │   ├── hydrograph_resampled.txt
│   │   ├── Cin.txt
│   │   ├── PET.txt
│   │   └── README.md
│   └── parameters/                    # Parameter databases
│       ├── MPiRe contam summary v050825.xlsx
│       ├── MPiRe Parameters Input.xlsx
│       └── README.md
│
├── outputs/                           # Simulation outputs (gitignored)
│   └── README.md
│
├── figures/                           # Generated plots and visualizations
│   ├── kd_ranges.png
│   └── README.md
│
├── legacy/                            # Old/deprecated scripts
│   ├── debug_*.py
│   ├── investigate_*.py
│   ├── verify_*.py
│   └── README.md
│
└── .gitignore

```

## Benefits

1. **Clear separation of concerns**
   - Core model code isolated
   - Tools organized by purpose
   - Documentation grouped logically

2. **Easier navigation**
   - README in each folder explains contents
   - Related files together
   - Flat structure within folders

3. **Better for collaboration**
   - New users can find what they need
   - Clear what's important vs auxiliary
   - Documentation hierarchy

4. **Scalability**
   - Easy to add new tools
   - Can create subfolders as needed
   - Legacy code separated

## Migration Steps

1. Create new folder structure
2. Move files to appropriate locations
3. Update import statements in Python files
4. Create README.md for each folder
5. Update main README.md with new structure
6. Test that scripts still work
7. Commit changes

## Files to Move

### Core Model (→ core/)
- hydraulics.py
- transport.py

### Parameter Sampling (→ tools/parameter_sampling/)
- pollutant_parameter_sampler.py
- explore_pollutant_parameter_ranges.py

### Data Preparation (→ tools/data_preparation/)
- prepare_1year_simulation.py
- smooth_hydrograph.py
- parameter_extractor.py

### Analysis Tools (→ tools/analysis/)
- analyze_test_matrix_results.py
- batch_mass_balance_analysis.py
- comprehensive_mass_tracking.py
- analyze_mass_timing.py
- analyze_sensitivity_results.py

### Testing Tools (→ tools/testing/)
- run_quick_test.py
- run_pollutant_test_matrix.py
- test_mass_conservation.py
- test_sorption_capacity.py
- quick_sensitivity_test.py
- sensitivity_analysis.py

### HPC Scripts (→ hpc/)
- DegradationHPC_v012725.py
- HydraulicsHPC_v042924.py
- MPiRe BRC MC_052925.py
- array_submit.sh
- MCsubmit.sh

### Documentation (→ docs/)
All .md files moved to appropriate subfolders

### Legacy/Debug (→ legacy/)
- debug_*.py
- diagnose_*.py
- explore_*.py
- investigate_*.py
- verify_*.py
- visualize_*.py

### Data (→ data/)
- raw/: 2018 CSV files
- inputs/: Current location (keep)
- parameters/: Excel files

### Figures (→ figures/)
- kd_ranges.png
- Any other plots

## Questions to Consider

1. Should we keep project_paths.py or update imports?
2. Do you want to keep legacy scripts or archive them?
3. Any scripts you use frequently that should stay in root?
4. Should outputs/ stay at root or move to data/outputs/?

## Implementation

Would you like me to:
1. **Review plan first** - discuss any changes
2. **Implement immediately** - reorganize now
3. **Phased approach** - reorganize incrementally
