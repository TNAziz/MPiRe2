# alfak Estimation Report (Section 7.2.7 Combined Strategy)

Generated: 2026-04-09

## 1. Approach

Implements the recommended combined strategy from section 7.2.7 of `Parameter_Approach_Comparison.docx`:

1. **Equilibrium-time inversion (7.2.1)** and **PFO re-extraction (7.2.2)** parsed from existing literature search excerpts to recover additional direct data points beyond the original extraction.
2. **Wakao-Funazkri Sherwood correlation (7.2.5)** computed for every contaminant-media combination using the contaminant-specific molecular diffusion coefficient and the media-specific grain size.
3. **Comparison and flagging**: combinations where the literature-derived alfak and the mechanistic estimate differ by more than one order of magnitude are flagged for manual review or targeted column studies (approach 7.2.6).

## 2. Sherwood-Correlation Setup

- Water properties: ρ = 998.0 kg/m³, μ = 1.002e-03 Pa·s (20°C).
- Mean Darcy velocity: 1.62e-06 m/s (from MPiRe2 hydrology config).
- Media grain diameters used:
  - Base: 0.50 mm
  - Biochar: 1.00 mm
  - GAC: 1.50 mm
  - Iron Filings: 0.50 mm
  - Wood Chip: 5.00 mm
  - Zeolite: 1.50 mm
- Media porosities used:
  - Base: 0.470
  - Biochar: 0.400
  - GAC: 0.400
  - Iron Filings: 0.360
  - Wood Chip: 0.500
  - Zeolite: 0.473

## 3. Summary Statistics

- Total contaminant-media combinations: **102**
- Combinations with literature alfak data: **11**
- Combinations with no literature data (mechanistic only): **91**
- Within 1 OOM agreement: **6**
- Flagged (>1 OOM disagreement): **5**

- Total literature data points extracted: **24** (PFO_direct=16, eq_time=7, PFO_excerpt=1)

## 4. Mechanistic-Estimate Range by Media

| Media | min alfak (1/s) | median alfak (1/s) | max alfak (1/s) |
|-------|-----------------|--------------------|------------------|
| Base | 1.251e-02 | 1.980e-02 | 2.592e-02 |
| Biochar | 3.706e-03 | 5.833e-03 | 7.610e-03 |
| GAC | 1.707e-03 | 2.675e-03 | 3.481e-03 |
| Iron Filings | 1.510e-02 | 2.391e-02 | 3.130e-02 |
| Wood Chip | 1.501e-04 | 2.308e-04 | 2.974e-04 |
| Zeolite | 1.499e-03 | 2.349e-03 | 3.058e-03 |

## 5. Flagged Combinations (>1 OOM disagreement)

| Contaminant | Media | mech (1/s) | lit median (1/s) | log10(lit/mech) | n_lit | flag |
|-------------|-------|------------|------------------|-----------------|-------|------|
| Benzo[a]pyrene | Base | 1.850e-02 | 5.613e-06 | -3.52 | 4 | lit_lower |
| Bifenthrin | Base | 1.274e-02 | 5.720e-05 | -2.35 | 1 | lit_lower |
| Bifenthrin | Iron Filings | 1.538e-02 | 2.890e-05 | -2.73 | 2 | lit_lower |
| Fluoranthene | Iron Filings | 2.476e-02 | 4.542e-04 | -1.74 | 1 | lit_lower |
| SRP | Iron Filings | 2.810e-02 | 4.055e-05 | -2.84 | 6 | lit_lower |

## 6. Existing DB Values Exceeding Film-Transfer Upper Bound

The Wakao-Funazkri estimate is the **maximum possible** alfak under external film-transfer control — the chemical cannot equilibrate faster than mass transfer can deliver it to the sorbent surface. Existing database values exceeding this bound by more than 2× are flagged below as physically inconsistent with the assumed grain size.

**12 entries exceed the upper bound.** Most cluster on Wood Chip — the assumed mean grain size (5.0 mm) may overestimate the effective particle size if the media contains fines or has high internal porosity. Reducing d_p by 10× would increase a_s by 10× and resolve most flags.

| Contaminant | Media | existing (1/s) | mech upper bound (1/s) | ratio |
|-------------|-------|----------------|------------------------|-------|
| Atrazine | Wood Chip | 6.412e-02 | 2.201e-04 | 291.4× |
| DEHP | Wood Chip | 2.887e-03 | 1.501e-04 | 19.2× |
| Pyrene | Wood Chip | 2.960e-03 | 2.385e-04 | 12.4× |
| Benzo[a]pyrene | Wood Chip | 2.255e-03 | 2.165e-04 | 10.4× |
| Fluoranthene | Wood Chip | 2.448e-03 | 2.385e-04 | 10.3× |
| Cadmium | Wood Chip | 2.216e-03 | 2.308e-04 | 9.6× |
| Caffeine | Zeolite | 1.177e-02 | 2.554e-03 | 4.6× |
| Pentachlorophenol | Wood Chip | 8.587e-04 | 2.446e-04 | 3.5× |
| Copper | Wood Chip | 7.393e-04 | 2.355e-04 | 3.1× |
| Nickel | Wood Chip | 6.230e-04 | 2.196e-04 | 2.8× |
| Zinc | Wood Chip | 5.904e-04 | 2.267e-04 | 2.6× |
| Lead | Wood Chip | 7.642e-04 | 2.974e-04 | 2.6× |

## 7. Recommended Best Estimates

Source legend:
- **literature_combined** — geometric mean of literature values (within 1 OOM of mechanistic).
- **mechanistic** — Sherwood-correlation only (no literature data).
- **blended_disagreement** — geometric mean of mech and lit when they disagree >1 OOM (FLAG: needs manual review).

- mechanistic: **91**
- literature_FLAGGED_disagreement: **6**
- literature_within_1OOM_of_mech: **5**

## 8. Methodology Notes & Caveats

- The Sherwood-correlation estimate is the **film mass-transfer** limited rate. It is appropriate when external mass transfer dominates, which is reasonable for moderately sorbing organics on coarse media. For strong, intraparticle-controlled sorbents (e.g., GAC, biochar) the true equilibration rate may be slower than the mechanistic estimate.
- Grain diameters are typical literature values for each media class, not site-specific D50 measurements. A 2× change in d_p shifts the estimate by roughly 2× (a_s ∝ 1/d_p, k_f weakly dependent).
- The Reynolds number under mean Darcy velocity is well below 1 for all media, putting the system in the conduction-limited regime where Sh → 2. The correlation degrades smoothly to Sh = 2 in this limit, so estimates are robust to flow velocity at chronic operation.
- Literature regex extraction is necessarily approximate; pseudo-second-order rate constants (units g·mg⁻¹·min⁻¹) are intentionally ignored because they are not directly comparable to a first-order LDF rate.