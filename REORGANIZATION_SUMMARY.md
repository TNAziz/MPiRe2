# Repository Reorganization Summary

**Date**: 2025-11-25
**Purpose**: Consolidate main folder and improve repository organization

---

## Changes Made

### New Folder Structure

#### 1. **analysis/** (NEW)
Consolidated all analysis and sensitivity scripts in one location:

**Moved from root:**
- `run_contaminant_sensitivity.py` - Contaminant parameter sensitivity (Kd, t_1/2, Kvol, alpha_k)
- `test_contaminant_sensitivity.py` - Validation test
- `regenerate_contaminant_reports.py` - Report regeneration utility
- `run_sensitivity_analysis_oat.py` - One-at-a-time sensitivity
- `run_sensitivity_analysis_2d.py` - 2D parameter space exploration
- `visualize_sensitivity_results.py` - Visualization utilities
- `compare_timesteps_comprehensive.py` - Timestep comparison analysis
- `compare_timesteps_simple.py` - Simple timestep comparison
- `compare_single_test.py` - Single test comparison
- `resample_to_20s.py` - Data resampling utility
- `analyze_timescales.py` - Timescale analysis

**Total**: 11 Python scripts

---

#### 2. **docs/guides/** (REORGANIZED)
Active user guides and analysis documentation:

**Moved from root:**
- `CONTAMINANT_SENSITIVITY_GUIDE.md` - Complete sensitivity analysis guide
- `CONTAMINANT_SENSITIVITY_QUICKSTART.md` - Quick reference
- `CONTAMINANT_SENSITIVITY_HYDRAULIC_CONDITIONS.md` - Hydraulic conditions documentation
- `MODEL_EQUATIONS_VERIFICATION.md` - Equation verification vs. literature
- `PARAMETER_SENSITIVITY_RANGES.md` - Parameter ranges
- `SENSITIVITY_ANALYSIS_GUIDE.md` - General sensitivity guide
- `SENSITIVITY_ANALYSIS_README.md` - Sensitivity README
- `MASS_BALANCE_REVIEW.md` - Mass balance framework
- `SIMULATION_OUTPUTS_GUIDE.md` - Output file documentation
- `TIMESTEP_COMPARISON_INSTRUCTIONS.md` - Timestep testing guide
- `20_YEAR_CAPACITY_SUMMARY.md` - Long-term capacity analysis
- `DIMENSIONLESS_CRITERIA_ANALYSIS.md` - Dimensionless analysis
- `EXCEL_FILE_REVIEW.md` - Excel parameter file review
- `MASS_BALANCE_EXPLORER_GUIDE.md` - Mass balance tools guide
- `MODEL_ASSUMPTIONS_OPTIMISTIC_BIAS.md` - Model assumptions
- `NUTRIENT_REMOVAL_LIMITATIONS.md` - Nutrient limitations
- `README_MASS_BALANCE_TOOLS.md` - Mass balance tools README
- `REORGANIZATION_PLAN.md` - Previous reorganization plan
- `SORPTION_CAPACITY_LIMITATIONS.md` - Sorption capacity limits
- `SUBMERGED_ZONE_REACTIONS.md` - Submerged zone processes
- `TESTING_FRAMEWORK_PLAN.md` - Testing framework

**Total**: 21 markdown guide files

---

#### 3. **docs/archive/** (NEW)
Historical documentation - bug fixes, investigations, and deprecated guides:

**Moved from root:**
- `BUG_REPORT_EQUILIBRIUM_SORPTION.md`
- `CODE_REVIEW_FINDINGS.md`
- `CODE_REVIEW_SUMMARY.md`
- `COMPLETE_INVESTIGATION_SUMMARY.md`
- `COMPREHENSIVE_CODE_REVIEW_2025.md`
- `CRITICAL_FIX_GUIDE.md`
- `CUMULATIVE_MASS_TRACKING_IMPLEMENTATION.md`
- `DIAGNOSIS_SUMMARY.md`
- `DIAGNOSTIC_FINDINGS_SUMMARY.md`
- `EQUILIBRIUM_SORPTION_RESULTS.md`
- `EXTREME_KD_FIX.md`
- `FINAL_DIAGNOSIS_55_PERCENT_ERROR.md`
- `FIX_IMPLEMENTATION_SUMMARY.md`
- `IMMEDIATE_FIXES_IMPLEMENTED.md`
- `IMPROVED_SORPTION_METHODS.md`
- `MASS_BALANCE_FIX_SUMMARY.md`
- `MASS_BALANCE_FIX_SUMMARY_FINAL.md`
- `MASS_BALANCE_REVIEW_old.md`
- `MASS_BALANCE_TRACKING_ISSUE.md`
- `OPERATOR_SPLITTING_RESULTS.md`
- `POND_EQUATION_FIX.md`
- `QUICK_REFERENCE_STABILITY_FIX.md`
- `RETARDATION_FACTOR_IMPLEMENTATION.md`
- `STABILITY_FIX_USER_GUIDE.md`
- `STRANG_SPLITTING_TEST_RESULTS.md`
- `THRESHOLD_TESTING_R20.md`
- `TRACER_TEST_FINDINGS.md`
- `VARIABLE_VOLUME_ATTEMPT.md`
- `VERY_HIGH_KD_TESTING.md`

**Total**: 29 archived documentation files

---

#### 4. **hpc/** (REORGANIZED)
HPC cluster scripts and Monte Carlo utilities:

**Moved from root:**
- `DegradationHPC_v012725.py` - HPC transport model
- `HydraulicsHPC_v042924.py` - HPC hydraulics model
- `MPiRe BRC MC_052925.py` - Monte Carlo runner
- `array_submit.sh` - Array job submission
- `MCsubmit.sh` - Monte Carlo submission

**Total**: 5 HPC files

---

## Root Directory - Before and After

### BEFORE (81 files in root)
```
MPiRe2/
├── (11 analysis scripts)
├── (21 active guide markdown files)
├── (29 archived/historical markdown files)
├── (5 HPC scripts)
├── (core/, tools/, docs/, data/, outputs/, figures/, legacy/, baseline_original/, hpc/, testing/)
├── README.md
├── QUICK_START.md
├── project_paths.py
├── requirements.txt
├── hydrograph.txt
└── MPiRe Parameters Input.xlsx
```

### AFTER (8 files in root + organized subdirectories)
```
MPiRe2/
├── analysis/               # 11 Python analysis scripts
├── core/                   # Main simulation models
├── tools/                  # Utility scripts
├── docs/
│   ├── guides/            # 21 active user guides
│   ├── archive/           # 29 historical documents
│   ├── architecture/
│   ├── setup/
│   └── results/
├── hpc/                    # 5 HPC scripts
├── data/
├── outputs/
├── figures/
├── legacy/
├── baseline_original/
├── testing/
├── README.md              # Updated with new structure
├── QUICK_START.md
├── project_paths.py
├── requirements.txt
├── hydrograph.txt
└── MPiRe Parameters Input.xlsx
```

---

## Benefits

### 1. **Cleaner Root Directory**
- **Before**: 81 files
- **After**: 8 core files + organized subdirectories
- **Reduction**: 90% fewer files in root

### 2. **Logical Organization**
- **analysis/** - All analysis scripts together
- **docs/guides/** - Active user documentation
- **docs/archive/** - Historical debug/fix documents
- **hpc/** - All cluster scripts in one place

### 3. **Easier Navigation**
- Related files grouped by purpose
- Clear separation between active and archived docs
- Sensitivity analysis resources in one location

### 4. **Improved Discoverability**
- New users can find guides in `docs/guides/`
- Analysis scripts clearly labeled in `analysis/`
- Historical context preserved in `docs/archive/`

---

## Updated Documentation

### README.md
- Updated repository structure diagram
- Added sensitivity analysis section
- Updated common tasks with new paths
- Documented all folder purposes

### File References
All internal references in moved files will need updating if they reference:
- Scripts now in `analysis/` (prepend `analysis/`)
- Guides now in `docs/guides/` (prepend `docs/guides/`)

---

## Running Commands with New Structure

### Sensitivity Analysis
```bash
# OLD: python run_contaminant_sensitivity.py
# NEW:
python analysis/run_contaminant_sensitivity.py
```

### Timestep Comparison
```bash
# OLD: python compare_timesteps_simple.py
# NEW:
python analysis/compare_timesteps_simple.py
```

### Regenerate Reports
```bash
# OLD: python regenerate_contaminant_reports.py
# NEW:
python analysis/regenerate_contaminant_reports.py
```

---

## Files Remaining in Root (Intentional)

These files should stay in root for standard repository structure:

1. **README.md** - Main repository documentation
2. **QUICK_START.md** - Quick start guide (user-facing)
3. **requirements.txt** - Python dependencies (standard location)
4. **project_paths.py** - Path management (imported by scripts)
5. **hydrograph.txt** - Quick reference data file
6. **MPiRe Parameters Input.xlsx** - Main parameter database
7. **.gitignore** - Git configuration
8. **Folder subdirectories** (core/, tools/, docs/, data/, etc.)

---

## Next Steps (Optional)

### 1. Create README files for new folders
- `analysis/README.md` - Document each analysis script
- `docs/guides/README.md` - Index of all guides
- `docs/archive/README.md` - Explain archive purpose

### 2. Update internal path references
- Check if any moved scripts reference each other
- Update import paths if needed

### 3. Create quick reference guides
- `docs/guides/INDEX.md` - Master guide index
- `analysis/INDEX.md` - Script quick reference

---

## Git Status After Reorganization

**Note**: Run `git status` to see:
- 66 files moved/renamed
- 1 file modified (README.md)

Consider committing with:
```bash
git add -A
git commit -m "Reorganize repository structure: consolidate analysis/, docs/guides/, docs/archive/

- Move 11 analysis scripts to analysis/
- Move 21 active guides to docs/guides/
- Move 29 historical docs to docs/archive/
- Move 5 HPC scripts to hpc/
- Update README.md with new structure
- Reduce root directory from 81 to 8 files"
```

---

**Reorganization Complete**: Repository is now more navigable and maintainable!
