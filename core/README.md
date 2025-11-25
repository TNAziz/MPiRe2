# Core Model Files

This folder contains the main MPiRe2 bioretention cell simulation models.

## Files

- **hydraulics.py** - Hydraulic model (pond, filter, submerged zone water balance)
- **transport.py** - Pollutant transport and fate model (advection, dispersion, sorption, degradation)

## Usage

These models are typically run in sequence:

```bash
python3 core/hydraulics.py
python3 core/transport.py
```

Or imported as modules:

```python
from core import hydraulics, transport
```

## Dependencies

- numpy
- matplotlib
- project_paths (for data file locations)

## Input Files

Both models read from `data/inputs/`:
- design.txt - Bioretention cell geometry
- geom.txt - Discretization parameters
- contam.txt - Pollutant properties
- hydrograph_resampled.txt - Inflow time series
- Cin.txt - Influent concentrations
- PET.txt - Evapotranspiration rates

## Output Files

Results are written to `outputs/`:
- OUTPUTC2.txt - Hydraulic results (flows, depths, saturation)
- outC.txt - Concentration profiles
- outM.txt - Mass flux time series
- mass_balance_summary.csv - Mass balance metrics
- mass_balance_detailed.txt - Detailed mass accounting
