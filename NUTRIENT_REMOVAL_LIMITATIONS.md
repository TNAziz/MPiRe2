# Nutrient Removal in MPiRe2 Model: Limitations and Gaps

## Direct Answer: NO, the model does NOT properly consider nutrient removal

The current model treats all contaminants generically using:
1. ✅ **Sorption** (Kd-based, kinetic or equilibrium)
2. ✅ **Biodegradation** (first-order decay with half-life)
3. ✅ **Volatilization** (pond surface only)

**Critical limitation:** These generic processes are **NOT appropriate for nutrient removal** in bioretention systems.

---

## What's in the Database

### Contaminants Included (17 total)

**Organic pollutants:**
- PAHs: Benzo[a]pyrene, Fluoranthene, Pyrene
- Pesticides: Atrazine, Bifenthrin, Carbendazim, Fipronil, Pentachlorophenol
- Others: Caffeine, DEHP, TCPP

**Heavy metals:**
- Cadmium, Copper, Lead, Nickel, Zinc

**Nutrient:**
- **SRP** (Soluble Reactive Phosphorus) - phosphate only!

### What's MISSING

❌ **Nitrogen species:**
- Ammonium (NH4+)
- Nitrate (NO3-)
- Nitrite (NO2-)
- Organic nitrogen (TKN)
- Total Nitrogen

❌ **Other phosphorus forms:**
- Total Phosphorus (TP)
- Particulate phosphorus
- Organic phosphorus

---

## Why Generic Processes Don't Work for Nutrients

### Problem 1: Phosphorus Removal Mechanisms

**What the model does (WRONG):**
```
P removal = Sorption (Kd) + Biodegradation (half-life) + Volatilization
```

**What actually happens (RIGHT):**

#### 1. **Precipitation** (primary mechanism)
```
Ca²⁺ + HPO₄²⁻ → CaHPO₄ (precipitate)
3Ca²⁺ + 2PO₄³⁻ → Ca₃(PO₄)₂ (hydroxyapatite)
Fe³⁺ + PO₄³⁻ → FePO₄ (ferric phosphate)
```

- Requires alkaline pH (Ca-based) or acidic pH (Fe-based)
- Depends on Ca²⁺, Fe³⁺, Al³⁺ concentrations
- Formation of mineral precipitates
- **NOT modeled by Kd sorption!**

#### 2. **Ligand Exchange** (secondary mechanism)
```
Surface-OH + H₂PO₄⁻ → Surface-OPO₃H⁻ + H₂O
```

- Specific to metal oxide surfaces (Fe, Al, Mn oxides)
- pH-dependent
- Inner-sphere complexation (strong binding)
- **Could be approximated by sorption, but Kd varies with pH!**

#### 3. **Plant Uptake** (if vegetated)
```
Plant roots absorb PO₄³⁻ for growth
```

- Seasonal variation (dormant in winter)
- Limited by plant growth rate
- Typically 10-30% of removal
- **NOT modeled at all!**

#### 4. **Microbial Immobilization**
```
Microbes incorporate P into biomass
```

- Temporary storage (released upon decay)
- Typically 5-15% of removal
- **NOT modeled!**

**Bottom line:** Using Kd for phosphorus is **fundamentally incorrect** because the dominant mechanism is precipitation, not sorption.

### Problem 2: Nitrogen Removal Mechanisms

**What the model would do if N were included (WRONG):**
```
N removal = Sorption (Kd) + Biodegradation (half-life)
```

**What actually happens (RIGHT):**

#### 1. **Nitrification** (aerobic zones)
```
NH₄⁺ → NO₂⁻ → NO₃⁻
(Nitrosomonas) (Nitrobacter)
```

- Requires oxygen (O₂ > 2 mg/L)
- Temperature-dependent (optimal 25-30°C)
- pH-dependent (optimal 7.5-8.5)
- Takes ~2 weeks for bacteria acclimation
- **NOT a simple first-order decay!**

#### 2. **Denitrification** (anaerobic zones)
```
NO₃⁻ → NO₂⁻ → NO → N₂O → N₂ (gas)
```

- Requires anoxic conditions (O₂ < 0.5 mg/L)
- Requires carbon source (electron donor)
- Temperature-dependent
- Produces greenhouse gas (N₂O) if incomplete
- **Requires modeling redox zones!**

#### 3. **Ion Exchange** (zeolite for NH4+)
```
Zeolite-Na⁺ + NH₄⁺ ⇌ Zeolite-NH₄⁺ + Na⁺
```

- Finite capacity (typically 10,000-20,000 mg NH4-N/kg)
- Reversible (can desorb if influent drops)
- Requires **Langmuir isotherm**, not linear!
- Zeolite saturates in 1-5 years (unlike organics)
- **NOT captured by linear Kd model!**

#### 4. **Plant Uptake**
```
Plants absorb NH₄⁺ and NO₃⁻ for protein synthesis
```

- Highly seasonal (dormant in winter)
- NH4+ preferred over NO3-
- Typically 20-40% of removal in growing season
- **NOT modeled!**

#### 5. **Ammonia Volatilization** (if pH > 8)
```
NH₄⁺ ⇌ NH₃ (gas) + H⁺
```

- Only significant at high pH (>8.5)
- Current volatilization model (Kvol) might apply
- But pH dependency not modeled

**Bottom line:** Nitrogen transformation is a complex **biogeochemical cycle**, not simple sorption + decay.

---

## Specific Issues with Current Approach

### Issue 1: SRP Parameters Don't Make Physical Sense

From database, SRP has:
- **Kd:** Partition coefficient for "sorption"
  - Problem: P removal is mostly precipitation, not sorption
  - Kd varies dramatically with pH, Ca²⁺, Fe³⁺ concentrations

- **halfbio:** Biodegradation half-life
  - Problem: Phosphorus is an ELEMENT - it doesn't biodegrade!
  - Microbes can transform P forms, but total P is conserved

- **Kvol:** Volatilization rate
  - Problem: Phosphate doesn't volatilize (it's not volatile!)
  - Only certain phosphine compounds volatilize (rare)

**Conclusion:** These parameters are being **misapplied** to force nutrient behavior into an inappropriate framework.

### Issue 2: No Capacity Limits for Ion Exchange

For zeolite + NH4+:
- Model uses: `sk = Kd × c` (linear, infinite capacity)
- Reality: Zeolite has capacity of ~10,000 mg N/kg
- **Zeolite will exhaust in 5-10 years** for typical loading rates

Example calculation:
```
Zeolite media: 9,771 kg
Capacity: 10,000 mg N/kg
Total capacity: 97.7 kg N

Annual N loading: 5-15 kg N/yr (typical stormwater)
Years to exhaustion: 6-20 years

After exhaustion: NO MORE NH4+ REMOVAL!
```

**Linear isotherm cannot predict this breakthrough!**

### Issue 3: No Seasonal Effects

Nutrient removal is highly seasonal:

**Summer (warm, growing season):**
- High plant uptake (20-40% of removal)
- Fast nitrification/denitrification
- Low N and P in effluent

**Winter (cold, dormant):**
- No plant uptake
- Slow microbial processes (rate ÷ 2-4)
- High N and P in effluent

**Model assumes constant performance year-round** - **not realistic for nutrients!**

### Issue 4: No Internal Loading

Phosphorus can be released from media under reducing conditions:
- If media becomes anaerobic (waterlogged)
- Fe³⁺ reduces to Fe²⁺ (soluble)
- Bound phosphate releases back to water
- **Internal loading can exceed external loading!**

This is a major failure mode for P removal systems - **not modeled at all.**

---

## What Would Be Needed for Proper Nutrient Modeling

### For Phosphorus:

#### 1. **Precipitation Model**
```python
# Calcium phosphate precipitation
Ca_concentration = 40  # mg/L (typical)
pH = 7.5
Ksp_hydroxyapatite = 10**(-55)  # Very insoluble

if (Ca**5 * PO4**3) > Ksp:
    precipitate_forms = True
    P_removed_by_precipitation = calculate_precipitation(Ca, PO4, pH)
```

#### 2. **pH-Dependent Sorption**
```python
# Langmuir isotherm with pH adjustment
def P_sorption(c, pH, Smax, K_lang):
    # Sorption decreases at high pH
    pH_factor = 1.0 / (1 + 10**(pH - 7))
    Smax_effective = Smax * pH_factor

    sk = (Smax_effective * K_lang * c) / (1 + K_lang * c)
    return sk
```

#### 3. **Plant Uptake Model**
```python
# Seasonal plant uptake
def plant_uptake_P(day_of_year, temp, P_concentration):
    if temp < 5:  # Dormant
        uptake_rate = 0
    else:
        # Logistic growth model
        growing_season_factor = seasonal_curve(day_of_year)
        uptake_rate = Vmax * P_concentration / (Km + P_concentration)
        uptake_rate *= growing_season_factor

    return uptake_rate
```

#### 4. **Redox-Dependent Release**
```python
# Check for anaerobic conditions and P release
if O2 < 0.5:  # mg/L, anaerobic
    # Iron reduction releases bound P
    Fe3_reduced = reduction_rate(O2, organic_C)
    P_released = Fe3_reduced * P_per_Fe_ratio

    # Internal loading
    P_effluent += P_released
```

### For Nitrogen:

#### 1. **Nitrification Model**
```python
# Temperature-dependent nitrification
def nitrification_rate(NH4, temp, pH, DO):
    # Optimal at 25-30°C, pH 7.5-8.5, DO > 2 mg/L

    if DO < 1:
        return 0  # No nitrification

    k_nitrif_max = 0.5  # 1/day at optimal conditions

    # Temperature correction (Arrhenius)
    theta = 1.08
    k_nitrif = k_nitrif_max * theta**(temp - 20)

    # pH correction
    if pH < 6 or pH > 9:
        k_nitrif *= 0.5  # Reduced rate

    # Oxygen limitation
    k_nitrif *= DO / (DO + 1.5)  # Half-saturation at 1.5 mg/L

    # Monod kinetics
    NH4_removed = k_nitrif * NH4 / (Km + NH4)
    NO3_produced = NH4_removed  # 1:1 stoichiometry

    return NH4_removed, NO3_produced
```

#### 2. **Denitrification Model**
```python
# Carbon-limited denitrification in anaerobic zone
def denitrification_rate(NO3, temp, DOC, DO):
    if DO > 0.5:
        return 0  # Requires anoxic conditions

    if DOC < 1:
        return 0  # Need carbon source

    k_denitrif_max = 0.3  # 1/day at optimal

    # Temperature correction
    theta = 1.07
    k_denitrif = k_denitrif_max * theta**(temp - 20)

    # Carbon limitation (DOC:N ratio should be > 3:1)
    C_to_N_ratio = DOC / NO3
    if C_to_N_ratio < 3:
        carbon_limitation = C_to_N_ratio / 3
    else:
        carbon_limitation = 1.0

    # Denitrification rate
    NO3_removed = k_denitrif * NO3 * carbon_limitation
    N2_produced = 0.5 * NO3_removed  # 2 NO3- → N2

    return NO3_removed, N2_produced
```

#### 3. **Ion Exchange for Zeolite**
```python
# Langmuir isotherm for NH4+ on zeolite
def zeolite_NH4_exchange(c_NH4, sk_current, Smax=10000):
    """
    c_NH4: dissolved ammonium concentration [mg N/L]
    sk_current: currently sorbed NH4 [mg N/kg]
    Smax: maximum capacity [mg N/kg]
    """
    # Check if approaching capacity
    if sk_current > 0.8 * Smax:
        warnings.warn("Zeolite approaching NH4+ capacity!")

    # Langmuir equilibrium
    K_lang = 100  # L/kg (high affinity)
    sk_equilibrium = (Smax * K_lang * c_NH4) / (1 + K_lang * c_NH4)

    # Capacity limit
    sk_new = min(sk_equilibrium, Smax)

    return sk_new
```

#### 4. **Plant Uptake Model**
```python
def plant_uptake_N(day_of_year, temp, NH4, NO3):
    # Prefer NH4+ over NO3-
    if temp < 5:
        return 0, 0

    growing_season = seasonal_factor(day_of_year)

    # NH4+ uptake (preferred)
    NH4_uptake = Vmax_NH4 * NH4 / (Km_NH4 + NH4) * growing_season

    # NO3- uptake (secondary)
    NO3_uptake = Vmax_NO3 * NO3 / (Km_NO3 + NO3) * growing_season

    return NH4_uptake, NO3_uptake
```

---

## Literature on Bioretention Nutrient Removal

### Key Findings from Research:

#### Phosphorus:

1. **Davis et al. (2006)** - "Bioretention technology: Overview of current practice"
   - P removal highly variable: 0-85%
   - Media composition critical (need Al/Fe/Ca amendments)
   - Standard soil media often EXPORTS phosphorus (negative removal!)
   - Requires specialized P-sorbing media

2. **Hsieh & Davis (2005)** - "Evaluation and optimization of bioretention media"
   - Sand/soil mixtures: Poor P removal (<20%)
   - Al/Fe-amended media: Good P removal (60-80%)
   - Capacity exhaustion in 5-10 years

3. **Hunt et al. (2012)** - "Pollutant removal and peak flow mitigation"
   - Field monitoring: P removal 20-60% (highly variable)
   - Some cells showed P export during dry periods
   - Internal loading observed during reducing conditions

#### Nitrogen:

1. **Li & Davis (2014)** - "Impact of antecedent dry period"
   - NH4+ removal: 60-80% (good)
   - NO3- removal: 0-40% (poor, needs anoxic zone)
   - Total N removal: 30-60% (moderate)

2. **Dietz & Clausen (2005)** - "A field evaluation of rain garden flow"
   - N removal requires submerged zone (saturated layer)
   - Without anoxic zone: NO3- removal < 20%
   - With internal water storage: NO3- removal 40-60%

3. **Passeport et al. (2009)** - "Field study of the ability of two grassed..."
   - Plant uptake: 20-40% of N removal in summer
   - Winter removal: 50% lower than summer
   - Seasonal variation: 2-3× difference

---

## Current Model Performance for Nutrients: Assessment

### If you tried to use this model for SRP:

**What would happen:**
1. Model applies Kd-based "sorption" ✓ (partially correct for sorption component)
2. Model applies "biodegradation" ✗ (WRONG - P is an element!)
3. Model applies "volatilization" ✗ (WRONG - P doesn't volatilize!)
4. Model assumes infinite capacity ✗ (WRONG - media saturates)
5. Model ignores pH effects ✗ (WRONG - pH critical for P)
6. Model ignores plant uptake ✗ (WRONG - 10-30% of removal)
7. Model ignores precipitation ✗ (WRONG - dominant mechanism!)
8. Model ignores internal loading risk ✗ (WRONG - major failure mode!)

**Predicted performance:** Probably overestimates removal by 2-5×

**Real performance:**
- With standard media: 0-40% removal (or negative!)
- With P-sorbing media: 40-70% removal (until saturated)
- After saturation: 0% removal (or negative due to release)

### If you tried to model nitrogen (not in database):

**Would need to add:**
1. ✗ NH4+ with zeolite ion exchange (Langmuir model)
2. ✗ NO3- with denitrification (requires anoxic zone modeling)
3. ✗ Nitrification in aerobic zones
4. ✗ Plant uptake (seasonal)
5. ✗ Temperature dependence
6. ✗ Oxygen/redox modeling

**Current model cannot do ANY of this!**

---

## Recommendations

### For Current Model Use:

#### ✅ **Appropriate Contaminants:**
- PAHs and other hydrophobic organics
- Heavy metals (with caveats about pH)
- Pesticides
- Emerging contaminants (caffeine, etc.)

These are well-represented by:
- Sorption (Kd-based)
- Biodegradation (first-order)
- Volatilization (some compounds)

#### ❌ **NOT Appropriate for:**
- Phosphorus (any form)
- Nitrogen (any species)
- Other nutrients

**Reason:** Dominant removal mechanisms are NOT sorption-based!

### For Nutrient Modeling:

**Option 1: Don't Use This Model**
- Use specialized nutrient models (e.g., RECARGA, Hydrus-1D with CW2D)
- Or use empirical removal rates from literature

**Option 2: Develop Nutrient Module (significant effort)**

Would require implementing:
1. Precipitation kinetics (P)
2. Nitrification/denitrification (N)
3. Ion exchange with capacity limits (NH4+ on zeolite)
4. Plant uptake (seasonal)
5. Redox conditions (O2, Eh modeling)
6. pH-dependent processes
7. Temperature corrections

**Effort: 3-6 months of development + validation**

**Option 3: Use Simplified Empirical Approach**

For preliminary estimates only:
```python
# Very rough approximations (NOT RECOMMENDED for design)
P_removal_percent = 30  # Typical for unamended media
N_removal_percent = 45  # Typical with some denitrification

# Apply to influent loads
P_effluent = P_influent * (1 - P_removal_percent/100)
N_effluent = N_influent * (1 - N_removal_percent/100)
```

**This ignores:**
- Capacity exhaustion
- Seasonal variation
- Internal loading
- Media-specific performance

### For SRP in Database:

⚠️ **Recommendation: Flag as "NOT VALIDATED"**

The SRP parameters exist but:
- Mechanisms are misrepresented
- Parameters don't have physical meaning for P
- Model will give unrealistic results

**Better approach:**
1. Remove SRP from database, or
2. Add documentation warning users NOT to use for nutrient modeling
3. State: "Use specialized P-removal models or empirical rates"

---

## Conclusion

### Direct Answer to Your Question:

**"Does the current model consider nutrient removal?"**

**NO** - Not properly.

The model has:
- ✗ No nitrification/denitrification processes
- ✗ No plant uptake
- ✗ No precipitation modeling (for P)
- ✗ No ion exchange with capacity limits (for NH4+)
- ✗ No seasonal effects
- ✗ No pH/redox dependencies
- ✗ No temperature corrections for biological processes

The database includes SRP (phosphorus) but treats it with generic sorption/biodegradation, which is **fundamentally incorrect** for nutrient behavior.

### Key Takeaway:

This is a **contaminant transport model** optimized for:
- ✅ Hydrophobic organic compounds
- ✅ Heavy metals
- ✅ Pesticides

It is **NOT a nutrient cycling model** and should not be used for:
- ❌ Phosphorus removal design
- ❌ Nitrogen removal prediction
- ❌ Nutrient management planning

For nutrients, use:
- Specialized biogeochemical models (RECARGA, Hydrus+CW2D)
- Empirical removal rates from literature
- Field monitoring data

---

**Created:** 2025-11-19
**Critical gap identified:** Model does not properly represent nutrient removal processes
**Impact:** Should not be used for nutrient management without major modifications
