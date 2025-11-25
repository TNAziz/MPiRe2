# HPC Scripts

Scripts for running Monte Carlo simulations on HPC cluster (LSF batch system).

## Files

- **DegradationHPC_v012725.py** - HPC transport/degradation model
- **HydraulicsHPC_v042924.py** - HPC hydraulic model
- **MPiRe BRC MC_052925.py** - Monte Carlo driver (91,800 runs)
- **array_submit.sh** - LSF job array submission (40 jobs)
- **MCsubmit.sh** - Job execution script (2,295 runs per job)

## Usage

```bash
# Submit job array
bsub < array_submit.sh
```

## Configuration

- 40 parallel jobs
- 8 cores per job
- 2,295 simulations per job = 91,800 total
- Walltime: 5,500 minutes (~92 hours)
- Queue: ccee

## Notes

These are older versions of the core models optimized for HPC cluster execution.
For local development, use `core/hydraulics.py` and `core/transport.py`.
