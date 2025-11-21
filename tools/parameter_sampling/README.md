# Parameter Sampling Tools

Random parameter sampling from MPiRe pollutant database for Monte Carlo analysis.

## Files

- **pollutant_parameter_sampler.py** - Core sampling class
- **explore_pollutant_parameter_ranges.py** - Analysis and visualization

## Usage

```python
from tools.parameter_sampling.pollutant_parameter_sampler import PollutantParameterSampler

sampler = PollutantParameterSampler()
kd_samples = sampler.sample_parameter('Copper', 'Base', 'Kd', n_samples=100)
```

## Documentation

See `docs/guides/POLLUTANT_PARAMETER_SAMPLING_GUIDE.md` for complete documentation.

## Data Source

`data/parameters/MPiRe contam summary v050825.xlsx` (17 contaminants, 6 media types)
