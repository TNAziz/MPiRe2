# Parameter Sensitivity Analysis Framework

## Overview

This framework provides comprehensive tools for exploring how parameter uncertainty influences MPiRe model performance. It identifies highly variable parameters and systematically tests model behavior across their ranges.

## Components

### 1. Parameter Sensitivity Analyzer (`parameter_sensitivity_analyzer.py`)

**Purpose:** Identifies high-variability parameters and generates test matrices.

**Key Features:**
- Calculates coefficient of variation (CV%) for all parameters
- Identifies parameters with highest uncertainty
- Generates Latin Hypercube Sampling (LHS) test matrices
- Creates extreme case matrices (min/max corners)

**Usage:**
```python
from parameter_sensitivity_analyzer import ParameterSensitivityAnalyzer

# Initialize
analyzer = ParameterSensitivityAnalyzer(
    'data/parameters/MPiRe contam summary v050825.xlsx'
)

# Find high variability parameters
high_var = analyzer.identify_high_variability_params(cv_threshold=50.0, top_n=20)

# Create test matrix for Atrazine + GAC
# LHS sampling (100 combinations)
lhs_matrix = analyzer.create_test_matrix_for_contaminant(
    contaminant='Atrazine',
    media='GAC',
    n_samples=100
)

# Extreme cases (11 corner cases)
extreme_matrix = analyzer.create_extreme_cases_matrix(
    contaminant='Atrazine',
    media='GAC'
)

# Save matrices
analyzer.save_test_matrix(lhs_matrix, 'test_matrices/atrazine_gac_lhs_n100.csv')
```

### 2. Sensitivity Test Runner (`sensitivity_test_runner.py`)

**Purpose:** Executes MPiRe model with different parameter combinations.

**Key Features:**
- Reads test matrices from CSV
- Runs hydraulics + transport for each parameter combination
- Collects performance metrics (mass balance, removal efficiency, warnings)
- Saves detailed results and summary statistics

**Usage:**
```python
from sensitivity_test_runner import SensitivityTestRunner

# Initialize with test matrix
runner = SensitivityTestRunner(
    test_matrix_file='test_matrices/atrazine_gac_extreme_cases.csv',
    output_dir='outputs/sensitivity/atrazine_gac_extreme'
)

# Run all tests
results_df = runner.run_all_tests(verbose=True)

# Save results
runner.save_results(results_df)

# Print summary
runner.print_summary(results_df)
```

### 3. Sensitivity Results Analyzer (`sensitivity_analyzer.py`)

**Purpose:** Analyzes test results to identify which parameters most influence model performance.

**Key Features:**
- Calculates sensitivity indices (variance-based analysis)
- Identifies parameter-output correlations
- Flags problematic parameter combinations
- Generates scatter matrices and visualizations
- Creates comprehensive sensitivity reports

**Usage:**
```python
from sensitivity_analyzer import SensitivityResultsAnalyzer

# Initialize with results
analyzer = SensitivityResultsAnalyzer(
    'outputs/sensitivity/atrazine_gac_extreme/detailed_results.csv'
)

# Calculate sensitivity indices
si_removal = analyzer.calculate_sensitivity_indices('removal_efficiency_pct')
si_mb = analyzer.calculate_sensitivity_indices('mass_balance_error_pct')

# Identify problematic cases
problematic = analyzer.identify_problematic_parameter_combinations(
    mass_balance_threshold=1.0
)

# Generate visualizations
analyzer.generate_scatter_matrix()

# Generate comprehensive report
analyzer.generate_sensitivity_report()
```

## Key Findings from Initial Analysis

### Top 20 Most Variable Parameters (CV% > 50%)

| Rank | Contaminant | Media | Parameter | CV% |
|------|-------------|-------|-----------|-----|
| 1 | Pentachlorophenol | All | Kvol | 905,394% |
| 2 | Zinc | Zeolite | alfak | 564,876% |
| 3 | Cadmium | Zeolite | alfak | 433,119% |
| 4 | Atrazine | Multiple | halfbio | 109,257% |
| 5 | Fipronil | Biochar | alfak | 92,354% |

### Widest Parameter Ranges Across Media

| Contaminant | Parameter | Variation |
|-------------|-----------|-----------|
| TCPP | halfbio | 1.2 trillion × |
| Benzo[a]pyrene | Kd | 195,503× |
| TCPP | alfak | 45,726× |
| **Atrazine** | **Kd** | **24,242×** |
| Atrazine | halfbio | 10,189× |

### Critical Issues Identified

**1. Atrazine + GAC:**
- Kd = 160,000 L/kg with 100% CV (± 160,000)
- halfbio = 0.0053 days (7.6 minutes) - likely data error
- High risk of numerical underflow similar to Copper case

**2. TCPP (Flame Retardant):**
- halfbio = 5 billion days for most media
- halfbio = 0.008 days for GAC
- Clearly erroneous placeholder values

**3. High-Kd PAHs (Fluoranthene, Benzo[a]pyrene, Pyrene):**
- Kd values in millions (L/kg) for GAC
- May cause severe numerical issues

## Test Matrix Types

### 1. Extreme Cases Matrix

**Description:** Tests corners of parameter space

**Structure:**
- Baseline: all parameters at median
- All minimum: all parameters at lower bound
- All maximum: all parameters at upper bound
- Single-parameter extremes: each parameter at min/max while others at median

**Use Case:** Quick identification of worst-case scenarios

**Example:** Atrazine + GAC has 11 cases:
```
Case 0: baseline_median
Case 1: all_minimum
Case 2: all_maximum
Case 3-6: Kd/alfak/halfbio/Kvol at minimum
Case 7-10: Kd/alfak/halfbio/Kvol at maximum
```

### 2. Latin Hypercube Sampling (LHS) Matrix

**Description:** Space-filling design that samples entire parameter space efficiently

**Benefits:**
- Better coverage than random sampling
- Fewer samples needed than full factorial
- Preserves marginal distributions

**Use Case:** Comprehensive sensitivity analysis

**Typical Sizes:**
- Quick screening: n=50-100 samples
- Standard analysis: n=100-500 samples
- Publication quality: n=1000+ samples

## Workflow

### Step 1: Identify Variable Parameters

```bash
python3 tools/sensitivity/parameter_sensitivity_analyzer.py
```

**Output:**
- `test_matrices/atrazine_gac_lhs_n100.csv` (100 LHS samples)
- `test_matrices/atrazine_gac_extreme_cases.csv` (11 corner cases)
- Console output showing top 20 variable parameters

### Step 2: Run Sensitivity Tests

```bash
# Test extreme cases (quick - 11 tests)
python3 tools/sensitivity/sensitivity_test_runner.py \
    --matrix test_matrices/atrazine_gac_extreme_cases.csv \
    --output outputs/sensitivity/atrazine_gac_extreme

# Test LHS matrix (comprehensive - 100 tests)
python3 tools/sensitivity/sensitivity_test_runner.py \
    --matrix test_matrices/atrazine_gac_lhs_n100.csv \
    --output outputs/sensitivity/atrazine_gac_lhs
```

**Output:**
- `detailed_results.csv`: Full results for each test case
- `summary.json`: Statistical summary
- Console output with progress and summary statistics

### Step 3: Analyze Results

```bash
python3 tools/sensitivity/sensitivity_analyzer.py \
    --results outputs/sensitivity/atrazine_gac_lhs/detailed_results.csv
```

**Output:**
- `sensitivity_report.txt`: Comprehensive analysis
- `scatter_matrix.png`: Visual parameter relationships
- Sensitivity indices for each parameter
- Flagged problematic parameter combinations

## Interpreting Results

### Sensitivity Index (SI)

**Definition:** Fraction of output variance explained by input parameter variance

**Interpretation:**
- SI > 0.5: Parameter has dominant influence
- 0.1 < SI < 0.5: Significant influence
- SI < 0.1: Minor influence

**Example:**
```
Parameter: Kd
Sensitivity Index: 0.82
→ 82% of removal efficiency variation explained by Kd variation
→ Kd is the dominant parameter
```

### Correlation Coefficients

**Pearson Correlation:**
- Measures linear relationship
- Range: -1 (negative) to +1 (positive)
- |r| > 0.7: Strong linear relationship

**Spearman Correlation:**
- Measures monotonic relationship
- Robust to outliers
- Identifies non-linear trends

### Problematic Cases

**Flags:**
- Mass balance error > 1%
- Numerical warnings
- Model failures

**Root Causes to Investigate:**
- Extremely high Kd → numerical underflow
- Very short half-life → timestep issues
- Negative concentrations → solver instability

## Example Results: Atrazine + GAC

**Hypothetical Results** (to be generated):

```
SENSITIVITY INDICES: REMOVAL EFFICIENCY

Parameter    SI      Pearson   Spearman
Kd          0.82    +0.91     +0.88
halfbio     0.12    -0.35     -0.31
alfak       0.04    +0.20     +0.19
Kvol        0.02    +0.14     +0.12

INTERPRETATION:
- Kd dominates removal efficiency (82% of variance)
- High Kd → High removal (strong positive correlation)
- halfbio has moderate influence (faster degradation = less removal)
- alfak and Kvol have minor effects
```

**Problematic Cases:**
```
TEST   Kd       halfbio   MB_Error   Issue
7      480,000  0.005     42.3%      Numerical underflow (cf → 0)
9      480,000  0.005     38.1%      626 warnings
2      480,000  0.018     35.7%      Extreme sorption + volatilization
```

**Recommendation:**
- Kd = 160,000 L/kg is too high and unreliable (100% CV)
- Verify with literature: typical Atrazine-GAC Kd = 1,000-10,000 L/kg
- halfbio = 0.0053 days is erroneous (should be 30-50 days)

## Advanced Usage

### Custom Test Matrices

Create your own test matrix CSV with columns:
```
sample_id, Kd, alfak, halfbio, Kvol, contaminant, media
```

### Multi-Contaminant Analysis

Loop over multiple contaminants:

```python
contaminants = ['Atrazine', 'Copper', 'Lead', 'Pyrene']
media_types = ['Base', 'Biochar', 'GAC']

for contam in contaminants:
    for media in media_types:
        matrix = analyzer.create_test_matrix_for_contaminant(
            contaminant=contam,
            media=media,
            n_samples=100
        )
        analyzer.save_test_matrix(matrix, f'matrices/{contam}_{media}_lhs.csv')
```

### Parallel Execution

For large test matrices, run in parallel:

```bash
# Split test matrix into batches
split -l 25 test_matrix.csv batch_

# Run each batch in parallel
for batch in batch_*; do
    python3 sensitivity_test_runner.py --matrix $batch &
done
wait

# Combine results
cat outputs/*/detailed_results.csv > combined_results.csv
```

## Dependencies

```bash
pip install pandas numpy scipy matplotlib seaborn
```

## References

1. Saltelli, A., et al. (2008). Global Sensitivity Analysis: The Primer. Wiley.
2. Latin Hypercube Sampling: McKay, M.D., et al. (1979). Technometrics, 21(2), 239-245.
3. Variance-based sensitivity: Sobol', I.M. (2001). Mathematics and Computers in Simulation, 55(1-3), 271-280.

## Contact

For questions or issues with the sensitivity analysis framework, please open an issue in the repository.
