# Model Limitations

What MPiRe2 doesn't model, when those omissions matter, and where the assumptions come from. Read this before sharing results with a colleague who hasn't seen the code.

## The headline

MPiRe2 simulates a **freshly installed, well-maintained bioretention cell** with constant material properties and infinite sorption capacity. This makes it well-suited to **design-stage performance prediction** and poorly suited to **service-life or worst-case modeling**.

The bias is **optimistic** — the model will generally predict better performance than a real cell will achieve over its lifetime.

---

## Static material properties (no aging)

The hydraulic and sorption properties of the filter media are held constant across the simulation. In reality, both degrade.

| Property | Model | Reality |
|---|---|---|
| Hydraulic conductivity Ks | Fixed | Decreases 50–90% over 1–5 years (clogging, biofilm, compaction) |
| Porosity nf | Fixed | Decreases as fines accumulate and biofilm grows |
| Sorption sites | Infinite (linear isotherm) | Finite; aging reduces capacity 20–40% |
| Surface infiltration | Uniform | Develops preferential flow paths |

**Impact**: For multi-year simulations, the model overestimates infiltration capacity, underestimates overflow frequency, and (in principle) overestimates long-term removal.

**Mitigation**: Use the model for **per-event** or **annual** predictions of a new system. For service-life estimation, layer assumed aging curves on top of the model outputs (e.g., halve Ks every 3 years).

---

## Linear sorption isotherm

The model uses **`sk = Kd × c`** — a linear isotherm with no upper limit. Real sorption media saturate.

### Why this seems alarming

For GAC + Benzo[a]pyrene with Kd = 13.3 × 10⁶ L/kg and c = 0.5 mg/L, the linear isotherm predicts sorbed concentration of 6.6 × 10⁶ mg/kg — i.e., the filter is 663% contaminant by weight. Physically impossible.

Real media obey capacity-limited isotherms:
- **Langmuir**: `sk = (Smax × Kd × c) / (1 + Kd × c)` — plateaus at Smax
- **Freundlich**: `sk = Kf × c^n` — nonlinear with implicit limit

Typical Smax: GAC 50,000–400,000 mg/kg; biochar 10,000–100,000; zeolite 5,000–50,000; sand 100–1,000.

### Why it's actually OK in practice

For realistic loading rates and a 20-year service life, the linear model produces only minor overprediction because **capacity utilization stays very low**:

| Scenario | Capacity utilization at 20 years |
|---|---|
| Best case (arid, single contaminant) | 0.01% |
| Typical (temperate, mixed organics) | 0.24% |
| Realistic + aging | 0.37% |
| Worst case (humid, full spectrum) | 1.30% |

Even worst case stays below 2%. Linear ≈ Langmuir over this range. The linear assumption holds **for any single-contaminant design problem with reasonable loading**.

### When it breaks

The linear assumption is unsafe for:
- Single-contaminant scenarios with very low Smax media (sand-only)
- Highly co-contaminated systems where competitive sorption matters
- Service-life predictions where the goal is "when does this media need replacing?"
- Stress-test scenarios at extreme Kd × c combinations

For those cases, post-process the linear results by computing `sk / Smax_assumed` and flagging cells where utilization > 50%.

---

## Sorption-model selection: why R > 10

The model chooses between **kinetic** and **equilibrium** sorption based on the **retardation factor R**:

```
R = 1 + (ρ_b · (1 − nf) · Kd) / nf

R > 10 → equilibrium (no operator splitting, better mass balance)
R ≤ 10 → kinetic (operator splitting, two-site exchange)
```

### Why not Courant or Damköhler numbers?

The sorption Courant `Co_s = alfak · dt` and Damköhler `Da_s = alfak · τ_residence` are intuitive candidates, but in this model they don't work as criteria. The kinetic rate constant `alfak` is a **material property** (set by particle diffusion and site accessibility) that's **independent of Kd**. Both dimensionless numbers stay roughly constant across the full Kd range, so they never trigger a switch.

R, by contrast, scales linearly with Kd and directly governs the numerical stiffness — high R means dissolved concentration must change by orders of magnitude during sorption equilibration, and operator splitting accumulates error.

Empirical evidence:

| Kd (L/kg) | R | Model used | Mass balance error |
|---|---|---|---|
| 0.83 | ~2 | Kinetic | +0.33% ✅ |
| 8.3 | ~18 | Kinetic | −10.94% ⚠️ |
| 20 | ~43 | Equilibrium | −1.72% ✅ |
| 50 | ~107 | Equilibrium | −7.10% ✅ |

The Kd = 8.3 case shows kinetic mode failing at R ≈ 18, confirming the R > 10 threshold is correctly placed (the model auto-switches to equilibrium above this).

---

## Biodegradation: constant rate

The model uses a first-order decay with constant half-life. Real biodegradation:
- Requires an acclimation period (weeks to months) before rates stabilize
- Slows in cold weather (Q10 ≈ 2 — rate halves every 10°C drop)
- Slows when soil moisture is below field capacity
- Can be inhibited by competing substrates or toxic byproducts
- Depends on the microbial community, which shifts seasonally

**Impact**: For temperate climates with cold winters, the model overestimates winter degradation by ~2–4×. For recalcitrant compounds requiring acclimation, the first few months of operation are overpredicted.

---

## Other static assumptions

- **Volatilization rate** is a constant — real Kvol varies with temperature, biofilm/algae cover, and vegetation canopy
- **Initial conditions** assume clean media — no antecedent contamination or moisture
- **No competitive sorption** — multiple co-contaminants are simulated independently
- **No redox dynamics** — submerged-zone oxygen and pH are not tracked (relevant for metal speciation and nitrogen, not for the typical contaminant use case)
- **No internal P loading** — phosphorus released during anaerobic conditions isn't represented (see [NUTRIENTS.md](NUTRIENTS.md))

---

## When the model is and isn't appropriate

### ✅ Appropriate

- **Design-stage sizing** — "what cell area do I need for this site?"
- **Sensitivity analysis** — "which parameter most affects removal?" (see [SENSITIVITY.md](SENSITIVITY.md))
- **Comparing alternatives** — relative ranking of media options or design variants
- **Mass-balance validation** — checking that storm-event tracking is self-consistent (see [MASS_BALANCE.md](MASS_BALANCE.md))
- **Storm-event-scale predictions** — hours to weeks
- **Annual performance estimates** for new, well-maintained systems

### ⚠️ Use with caution

- **Multi-year performance projections** — layer aging assumptions on top
- **Worst-case effluent predictions** — add a safety factor (suggested: 2–3× model effluent for design)
- **Cold-climate winter performance** — derate biodegradation manually
- **Mixed-contaminant scenarios** — competitive sorption not modeled

### ❌ Not appropriate

- **Service-life estimation** ("when will this media need replacing?") — linear isotherm can't predict breakthrough
- **Nutrient removal design** — base model isn't a nutrient model; see [NUTRIENTS.md](NUTRIENTS.md)
- **Aging or clogged systems** — material properties are fixed
- **Internal contaminant loading** scenarios — anaerobic P release not modeled

---

## Documenting limitations in your work

When reporting MPiRe2 results, consider adding:

> "Predictions assume constant material properties (no clogging or aging) and linear sorption isotherms (no capacity saturation). These assumptions are appropriate for design-stage performance estimates of well-maintained new systems and bias predictions slightly optimistic for multi-year operation. Sorption capacity utilization remains < 2% at 20 years even in worst-case loading scenarios."

For peer review, cite this document or fold its key claims into your methods section.

---

## See also

- [SENSITIVITY.md](SENSITIVITY.md) — quantify how much each assumption matters
- [MASS_BALANCE.md](MASS_BALANCE.md) — what the model *does* track rigorously
- [NUTRIENTS.md](NUTRIENTS.md) — separate set of limitations specific to nutrient modeling
- [MODEL_EQUATIONS_VERIFICATION.md](MODEL_EQUATIONS_VERIFICATION.md) — confirms what equations are correctly implemented
- [FUTURE_ADD-ONS.md](../../FUTURE_ADD-ONS.md) — planned extensions to address some limitations
