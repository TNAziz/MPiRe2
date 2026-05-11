# Nutrient Modeling

Where nutrient modeling stands in MPiRe2, what works, and where the base model falls short.

## TL;DR

The **base contaminant model** (`core/transport.py`) is **not** a nutrient model. It treats every solute as a generic contaminant with sorption + biodegradation + volatilization, which misrepresents nutrient chemistry. For nutrients, use one of the dedicated paths below.

Three nutrient-related codepaths exist in this repo:

| Path | Location | Status | Use for |
|---|---|---|---|
| **A. Base contaminant model** | [core/transport.py](../../core/transport.py) | Live | Metals, organics, pesticides — **not nutrients** |
| **B. HPC nutrient model** | [hpc/NutrientHPC_v012525.py](../../hpc/NutrientHPC_v012525.py) | Live, cluster only | Monte Carlo N-cycle simulations |
| **C. Local nutrient model** | [core/transport_N.py](../../core/transport_N.py) | In development | Local N-cycle simulations (no cluster needed) |

---

## Why the base model isn't a nutrient model

The base model's three removal mechanisms (sorption, biodegradation, volatilization) don't capture how nutrients actually behave in a bioretention cell.

### Phosphorus

The database includes SRP (soluble reactive phosphorus), but its parameters are physically misleading:

| Base-model assumption | Actual mechanism |
|---|---|
| Linear sorption (Kd × c) | **Precipitation** with Ca²⁺/Fe³⁺/Al³⁺ — dominant pathway, pH-dependent |
| First-order biodegradation | **None** — phosphorus is an element, it doesn't biodegrade |
| Volatilization (Kvol) | **None** — phosphate is not volatile |
| Infinite sorption capacity | Real media (Al/Fe-amended) saturates in 5–10 years |
| Constant performance | Strongly seasonal (plant uptake) |
| One-way removal | Anaerobic conditions can release stored P (**internal loading**) |

Real-world bioretention P removal: 0–85% (highly variable), and unamended sand/soil media frequently **exports** phosphorus.

### Nitrogen

Nitrogen species (NH₄⁺, NO₃⁻) aren't in the base model database at all. Even if added, the base mechanisms can't represent:

- **Nitrification** (NH₄⁺ → NO₃⁻, aerobic, O₂-limited)
- **Denitrification** (NO₃⁻ → N₂, anoxic, requires DOC)
- **Ion exchange** on zeolite (Langmuir-type, finite capacity)
- **Plant uptake** (seasonal, prefers NH₄⁺ over NO₃⁻)
- **Temperature dependence** of microbial rates

Field studies: NH₄⁺ removal 60–80%, NO₃⁻ removal 0–40% (needs submerged zone), total N 30–60% with strong seasonality.

### What the base model is good for

✅ PAHs and hydrophobic organics
✅ Heavy metals (with caveats about pH)
✅ Pesticides
✅ Emerging contaminants (caffeine, DEHP, etc.)

❌ Phosphorus
❌ Nitrogen
❌ Any nutrient cycling question

If you need nutrient predictions and don't have access to paths B or C, use empirical removal rates from the literature or a specialized model (e.g., Hydrus-1D with CW2D).

---

## Path B — HPC nutrient model

Located in [hpc/](../../hpc/), designed for Monte Carlo uncertainty quantification on a cluster.

### What it models

Four coupled species with full N-cycle reactions:

```
NH₄⁺ ──nitrification──→ NO₃⁻ ──denitrification──→ N₂↑
   │  (aerobic, -2O₂)     │   (anoxic, +DOC)
   │                      │
   ↓ plant uptake         ↓ plant uptake
```

Plus dissolved oxygen (consumed by respiration and nitrification, released by roots) and DOC (electron donor for denitrification).

Reaction terms in `NutrientHPC_v012525.py`:
- `fRf_nh4()` — nitrification + Monod plant uptake
- `fRf_no3()` — nitrification production − denitrification (O₂-inhibited) − plant uptake
- `fRf_o2()` — respiration + nitrification consumption + root release
- `fRf_doc()` — first-order DOC degradation
- `fsorp()` — kinetic adsorption/desorption for NH₄⁺ and DOC

### Parameters

Media-specific in `Nutrient Model Input.xlsx` (6 sheets — Base, Biochar, GAC, Zeolite, Iron Filings, Wood Chips). 38 parameters per media, including diffusion coefficients, half-saturation constants, plant uptake rates, and the reaction rates `k_nit`, `k_denit`, `k_denit_pz`.

### Running

Cluster submission via [hpc/Nut_array_submit.sh](../../hpc/Nut_array_submit.sh) and `Nutsubmit.sh` — uses SLURM array jobs for parallel Monte Carlo over thousands of parameter samples per media type.

### Limitations vs. base model

The HPC nutrient code uses explicit forward differencing (CFL-limited) rather than the Crank-Nicolson scheme in `core/transport.py`. Mass balance tracking is less comprehensive than the closure-based accounting in the base model.

---

## Path C — Local nutrient model

[core/transport_N.py](../../core/transport_N.py) is an in-progress port that combines the HPC nutrient reactions with the base model's numerical scheme (Crank-Nicolson + Thomas algorithm + closure-based mass balance).

### Status

- **Stage 1 (framework, file I/O, 4-species arrays)** — complete
- **Stage 2 (coupled reactions in filter + SZ)** — complete
- **Stage 3 (mass balance tracking)** — pending
- **Stage 4 (validation vs. HPC model)** — pending

### What's there now

- All 4 reaction functions ported from HPC
- Crank-Nicolson transport for each species via Thomas algorithm
- Coupled NH₄⁺/NO₃⁻/O₂/DOC reactions with oxygen inhibition for denitrification
- Kinetic sorption for NH₄⁺ and DOC (analytical implicit step)
- Mixing-tank SZ with denitrification (uses anoxic conditions if O₂ depleted)

### Input files

- [data/inputs/nutrient_params.txt](../../data/inputs/nutrient_params.txt) — 25 nutrient parameters
- `Cin_nh4.txt`, `Cin_no3.txt`, `Cin_o2.txt`, `Cin_doc.txt` — influent concentrations per species
- Reads same `OUTPUTC2.txt` hydraulic output as the base transport model

### Running

```bash
# Hydraulics must run first to produce OUTPUTC2.txt
python core/hydraulics.py
python core/transport_N.py
```

### Known limitations

- No mass balance output yet (Stage 3)
- No comparison to HPC model yet (Stage 4)
- No temperature/pH effects
- Single-year only (no inter-annual variation)

---

## Submerged zone and denitrification

The submerged zone is the saturated layer below the filter. In the **base contaminant model** it provides only minor additional treatment (low foc, short residence time) — biodegradation and sorption only, no volatilization since it has no air-water interface.

For nutrients, the SZ matters much more: it's the anoxic zone where **denitrification** can occur, provided there's adequate DOC. Path B and Path C both model NO₃⁻ → N₂ in the SZ; the base model doesn't.

Key SZ properties (from [data/inputs/koef.txt](../../data/inputs/koef.txt)):
- Porosity `nsz` ≈ 0.49
- Organic carbon fraction `foc2` ≈ 0.0035 (much lower than filter's foc1 ≈ 0.042)
- Depth `Dsz` (configurable) — deeper SZ → longer residence → more denitrification

For nitrogen removal design, the SZ depth is the primary lever. Field studies (Dietz & Clausen 2005, Li & Davis 2014) consistently show NO₃⁻ removal jumps from < 20% (no SZ) to 40–60% (with saturated SZ).

---

## Recommendations by use case

**Want to model metals, organics, or pesticides** → Base contaminant model. See [TESTING.md](TESTING.md) for validated test cases.

**Want to run Monte Carlo nutrient simulations on a cluster** → HPC nutrient model. Workflow exists, parameters database exists, just needs SLURM access.

**Want to model nutrients locally without HPC** → Local nutrient model (`core/transport_N.py`), but it's not validated yet. Treat outputs as exploratory.

**Don't have a working nutrient model and need an answer now** → Use empirical removal rates from the literature (P: 20–60%, N: 30–60%) rather than forcing nutrients through the base contaminant framework. Or use a specialized model (Hydrus-1D + CW2D, RECARGA).

**Want to flag the SRP database entry** → Add a warning that SRP parameters in `data/parameters/parameter_database.csv` represent forced fits to the base model framework and should not be used for design.

---

## References

Key bioretention nutrient literature:
- **Davis et al. (2006, 2009)** — bioretention overview, P removal variability
- **Hsieh & Davis (2005)** — media optimization for P
- **Hunt et al. (2012)** — field monitoring, internal P loading
- **Dietz & Clausen (2005)** — SZ requirement for N removal
- **Li & Davis (2014)** — antecedent dry period effects
- **Passeport et al. (2009)** — seasonal plant uptake

---

## See also

- [FUTURE_ADD-ONS.md](../../FUTURE_ADD-ONS.md) — planned model extensions (P, temperature, pH)
- [hpc/](../../hpc/) folder — full HPC nutrient model source
- [core/transport_N.py](../../core/transport_N.py) — local nutrient model in development
