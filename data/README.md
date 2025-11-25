# Data Files

## Structure

- **raw/** - Original unprocessed data files
- **inputs/** - Model input files (prepared data)
- **parameters/** - Parameter databases (Excel files)

## Data Files

### Raw Data (raw/)
- 2018 Hydro and Pollutographs Smoothed_updated t100.csv - 73-day hydrograph
- 2018 PET.csv - Daily evapotranspiration (365 days)

### Input Files (inputs/)
- design.txt - Bioretention cell geometry (280 m²)
- geom.txt - Discretization (10 cells, dt=20s)
- contam.txt - Pollutant properties (Kd, halfbio, etc.)
- hydrograph_resampled.txt - Resampled inflow (315,355 timesteps)
- Cin.txt - Influent concentrations
- PET.txt - Resampled evapotranspiration

### Parameters (parameters/)
- MPiRe contam summary v050825.xlsx - Pollutant database (17 contaminants)
- MPiRe Parameters Input.xlsx - HPC field parameters

## Notes

- Input files are prepared from raw data using tools/data_preparation/
- Current configuration: 280 m² cell, dt=20s, 73-day simulation
