# Data Preparation Tools

Scripts for processing raw data and generating model input files.

## Files

- **prepare_1year_simulation.py** - Resample 2018 hydrograph data to match dt
- **smooth_hydrograph.py** - Smooth noisy hydrograph data
- **parameter_extractor.py** - Extract parameters from Excel files

## Usage

```bash
python3 tools/data_preparation/prepare_1year_simulation.py --dt 20
```

## Input Data

Raw data in `data/raw/`:
- 2018 Hydro and Pollutographs Smoothed_updated t100.csv
- 2018 PET.csv

## Output

Prepared input files in `data/inputs/`
