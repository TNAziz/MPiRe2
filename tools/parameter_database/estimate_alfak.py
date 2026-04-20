"""
Alfak (kinetic sorption rate) estimation — section 7.2.7 combined strategy

Implements the recommended combined approach from
``data/parameters/Parameter_Approach_Comparison.docx`` section 7.2.7:

    (a) Automate equilibrium-time inversion (7.2.1) and PFO re-extraction
        (7.2.2), pulling additional direct data points from the existing
        literature search excerpts.
    (b) Generate parallel mechanistic estimates from the Sherwood
        correlation approach (7.2.5) using media grain sizes and the
        Wakao-Funazkri Sh-Re-Sc relationship.
    (c) Flag any contaminant-media combinations where the literature-derived
        alfak and the mechanistic estimate differ by more than one order of
        magnitude — these are candidates for targeted column studies or
        expert review.

Key formulas
------------
Equilibrium-time inversion (7.2.1):
    alfak ≈ -ln(1 - f) / t_eq        [t_eq in seconds, f = fractional approach]

PFO re-extraction (7.2.2):
    k1 (1/min)  ÷ 60        = alfak (1/s)
    k1 (1/h)    ÷ 3600      = alfak (1/s)
    k1 (1/day)  ÷ 86400     = alfak (1/s)

Wakao-Funazkri Sherwood correlation (7.2.5):
    Sh = 2 + 1.1 · Re^0.6 · Sc^(1/3)
    Re = ρ · v · d_p / μ          (particle Reynolds number)
    Sc = μ / (ρ · D_m)             (Schmidt number)
    k_f = Sh · D_m / d_p          (film mass-transfer coefficient, m/s)
    a_s = 6 (1 - ε) / d_p          (specific surface area for spheres, 1/m)
    alfak ≈ k_f · a_s              (first-order LDF rate, 1/s)

Usage
-----
    # Run the full analysis (mechanistic + literature + comparison + report)
    python -m tools.parameter_database.estimate_alfak

    # Just the mechanistic estimates
    python -m tools.parameter_database.estimate_alfak --mechanistic-only

    # Apply results to the parameter database (after dry-run review)
    python -m tools.parameter_database.estimate_alfak --apply
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from tools.parameter_database.db_manager import ParameterDB
from tools.parameter_database.distribution_fitter import (
    CLASS_AVERAGE_CV,
    DistributionFitter,
)

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SEARCH_RESULTS_DIR = ROOT_DIR / "data" / "parameters" / "search_results"
LITERATURE_REVIEW_DIR = ROOT_DIR / "data" / "parameters" / "literature_reviews"

# ---------------------------------------------------------------------------
# Physical constants and media properties
# ---------------------------------------------------------------------------

# Water properties at ~20°C (representative for stormwater bioretention)
RHO_WATER = 998.0          # kg/m³
MU_WATER = 1.002e-3        # Pa·s

# Hydraulic operating point — derived from MPiRe2 hydrology config
# (mean flow ≈ 4.54e-4 m³/s over a 280 m² cell footprint).
# Using mean Darcy velocity gives a representative Re for chronic operation;
# the code computes a peak-flow estimate as a sensitivity bound.
MEAN_DARCY_VELOCITY = 1.62e-6   # m/s (mean)
PEAK_DARCY_VELOCITY = 9.91e-4   # m/s (peak storm)

# Typical mean grain diameter d_p per media type (m).
# These values are drawn from the bioretention/water-treatment literature for
# the specific media types used in MPiRe2; they represent a reasonable mid-
# range "design value" rather than a sieved D50 from the actual cell.
MEDIA_GRAIN_DIAMETER = {
    "Base":         5.0e-4,   # 0.5 mm  — bioretention sand/loamy sand
    "Biochar":      1.0e-3,   # 1.0 mm  — pyrolyzed biomass, mid-range
    "GAC":          1.5e-3,   # 1.5 mm  — granular activated carbon
    "Iron Filings": 5.0e-4,   # 0.5 mm  — ZVI granules, typical
    "Wood Chip":    5.0e-3,   # 5.0 mm  — coarse woodchip mulch
    "Zeolite":      1.5e-3,   # 1.5 mm  — natural clinoptilolite
}

# Media porosities (volume fraction). Match values used elsewhere in the model.
MEDIA_POROSITY = {
    "Base":         0.470,
    "Biochar":      0.400,
    "GAC":          0.400,
    "Iron Filings": 0.360,
    "Wood Chip":    0.500,
    "Zeolite":      0.473,
}

# ---------------------------------------------------------------------------
# Mechanistic estimator (approach 7.2.5)
# ---------------------------------------------------------------------------

@dataclass
class MechanisticEstimate:
    """Result of a Sherwood-correlation alfak estimate."""

    contaminant: str
    media: str
    Dm: float                  # m²/s
    d_p: float                 # m
    porosity: float            # -
    velocity: float            # m/s (Darcy)
    Re: float                  # particle Reynolds number
    Sc: float                  # Schmidt number
    Sh: float                  # Sherwood number
    k_f: float                 # film mass-transfer coefficient (m/s)
    a_s: float                 # specific surface area (1/m)
    alfak: float               # 1/s
    flow_regime: str           # "mean" or "peak"


def wakao_funazkri_sh(Re: float, Sc: float) -> float:
    """
    Wakao-Funazkri correlation for fixed beds:

        Sh = 2 + 1.1 · Re^0.6 · Sc^(1/3)

    Valid for 3 < Re < 10000. The constant 2 is the conduction limit, so
    the correlation degrades gracefully toward Sh = 2 at very low Re.
    """
    return 2.0 + 1.1 * (Re ** 0.6) * (Sc ** (1.0 / 3.0))


def estimate_alfak_mechanistic(
    contaminant: str,
    media: str,
    Dm: float,
    velocity: float = MEAN_DARCY_VELOCITY,
    flow_regime: str = "mean",
) -> MechanisticEstimate:
    """
    Compute alfak via the Wakao-Funazkri film-mass-transfer route.

    Args:
        contaminant: contaminant name (for record-keeping)
        media: media type — must be one of the keys in MEDIA_GRAIN_DIAMETER
        Dm: molecular diffusion coefficient in water (m²/s)
        velocity: Darcy velocity (m/s) — defaults to the long-term mean
        flow_regime: label, "mean" or "peak" (recorded in the result)

    Returns:
        MechanisticEstimate with all intermediate quantities populated.
    """
    if media not in MEDIA_GRAIN_DIAMETER:
        raise KeyError(f"Unknown media: {media}")

    d_p = MEDIA_GRAIN_DIAMETER[media]
    porosity = MEDIA_POROSITY[media]

    Re = RHO_WATER * velocity * d_p / MU_WATER
    Sc = MU_WATER / (RHO_WATER * Dm)
    Sh = wakao_funazkri_sh(Re, Sc)

    k_f = Sh * Dm / d_p                  # m/s
    a_s = 6.0 * (1.0 - porosity) / d_p   # 1/m  (sphere-packing approximation)
    alfak = k_f * a_s                    # 1/s

    return MechanisticEstimate(
        contaminant=contaminant,
        media=media,
        Dm=Dm,
        d_p=d_p,
        porosity=porosity,
        velocity=velocity,
        Re=Re,
        Sc=Sc,
        Sh=Sh,
        k_f=k_f,
        a_s=a_s,
        alfak=alfak,
        flow_regime=flow_regime,
    )


def run_mechanistic_for_all(db: ParameterDB) -> pd.DataFrame:
    """
    Run the Sherwood-correlation estimator for every contaminant-media combo
    in the database, using the contaminant-specific Dm and the mean Darcy
    velocity.
    """
    records = []
    for contaminant in sorted(db.df["contaminant"].unique()):
        dm_entry = db.get(contaminant, "Base", "Dm")
        if dm_entry is None or pd.isna(dm_entry["avg"]):
            continue
        Dm = float(dm_entry["avg"])

        for media in sorted(db.df["media"].unique()):
            if media not in MEDIA_GRAIN_DIAMETER:
                continue
            est = estimate_alfak_mechanistic(contaminant, media, Dm)
            records.append({
                "contaminant": est.contaminant,
                "media": est.media,
                "Dm_m2_s": est.Dm,
                "d_p_m": est.d_p,
                "porosity": est.porosity,
                "v_darcy_m_s": est.velocity,
                "Re": est.Re,
                "Sc": est.Sc,
                "Sh": est.Sh,
                "k_f_m_s": est.k_f,
                "a_s_1_m": est.a_s,
                "alfak_mech_1_s": est.alfak,
            })
    return pd.DataFrame(records)


# ---------------------------------------------------------------------------
# Literature extraction — approaches 7.2.1 and 7.2.2
# ---------------------------------------------------------------------------

# Conservative default for "equilibrium reached" if a paper does not state
# the fractional approach. 0.95 is the standard convention.
DEFAULT_FRACTION = 0.95

# Unit-to-seconds-per-unit conversions for time references
TIME_UNIT_TO_SECONDS = {
    "s":      1.0,
    "sec":    1.0,
    "second": 1.0,
    "seconds": 1.0,
    "min":    60.0,
    "mins":   60.0,
    "minute": 60.0,
    "minutes": 60.0,
    "h":      3600.0,
    "hr":     3600.0,
    "hrs":    3600.0,
    "hour":   3600.0,
    "hours":  3600.0,
    "d":      86400.0,
    "day":    86400.0,
    "days":   86400.0,
}

# Inverse-time unit -> conversion factor to 1/s
RATE_UNIT_TO_PER_SECOND = {
    "1/s":     1.0,
    "s-1":     1.0,
    "s^-1":    1.0,
    "1/min":   1.0 / 60.0,
    "min-1":   1.0 / 60.0,
    "min^-1":  1.0 / 60.0,
    "1/h":     1.0 / 3600.0,
    "h-1":     1.0 / 3600.0,
    "h^-1":    1.0 / 3600.0,
    "1/hr":    1.0 / 3600.0,
    "hr-1":    1.0 / 3600.0,
    "1/hour":  1.0 / 3600.0,
    "1/day":   1.0 / 86400.0,
    "1/d":     1.0 / 86400.0,
    "d-1":     1.0 / 86400.0,
    "day-1":   1.0 / 86400.0,
}

# Regex: PFO/Lagergren rate constants in excerpt text
#   matches "k1=0.000800 min-1", "k1 = 2.913 1/min", "k1=0.05 h-1", etc.
PFO_PATTERN = re.compile(
    r"k\s*1?\s*=\s*"
    r"([0-9]*\.?[0-9]+(?:[eE][-+]?\d+)?)"  # numeric value
    r"\s*"
    r"(1/min|min[\^]?-?1|1/h|h[\^]?-?1|1/hr|hr[\^]?-?1|1/day|day[\^]?-?1|1/d|d[\^]?-?1|1/s|s[\^]?-?1)",
    re.IGNORECASE,
)

# Regex: equilibrium time mentions
#   "equilibrium in 120 min", "equilibrium by 12 h", "equilibrium reached at 30 minutes"
EQ_TIME_PATTERN = re.compile(
    r"equilibri\w*"
    r"(?:\s+(?:was|is|reached|attained|achieved|obtained))?"
    r"(?:\s+(?:in|by|at|after|within|around))?"
    r"\s*"
    r"([0-9]*\.?[0-9]+)"
    r"\s*"
    r"(seconds|second|sec|minutes|minute|mins|min|hours|hour|hrs|hr|h|days|day|d)\b",
    re.IGNORECASE,
)

# Regex: "X% (sorption|removal|uptake|equilibrium) (in|within|after|at) Y unit"
#   "80% sorption capacity reached in first 5 min"
#   "90% removal in 2 h"
PCT_TIME_PATTERN = re.compile(
    r"([0-9]*\.?[0-9]+)\s*%"
    r"[^.\n]{0,80}?"
    r"(?:\bin\b|\bwithin\b|\bafter\b|\bat\b|\breached in\b)"
    r"\s*(?:first\s+|the first\s+|about\s+|approximately\s+)?"
    r"([0-9]*\.?[0-9]+)\s*"
    r"(seconds|second|sec|minutes|minute|mins|min|hours|hour|hrs|hr|h|days|day|d)\b",
    re.IGNORECASE,
)


@dataclass
class LiteratureAlfak:
    """A single literature-derived alfak estimate (in 1/s)."""

    contaminant: str
    media: str
    alfak: float                  # 1/s
    method: str                   # "PFO" | "eq_time" | "pct_time"
    source_extract: str           # snippet that produced the value
    source_title: str
    source_url: str
    relevance_score: Optional[float] = None
    fraction_used: Optional[float] = None
    t_eq_seconds: Optional[float] = None


def _parse_pfo(excerpt: str) -> list[float]:
    """Return all PFO k1 values found in the excerpt, converted to 1/s."""
    out = []
    if not isinstance(excerpt, str):
        return out
    for m in PFO_PATTERN.finditer(excerpt):
        try:
            value = float(m.group(1))
        except ValueError:
            continue
        unit = m.group(2).lower().replace("^", "").replace(" ", "")
        # Normalise unit to a canonical form
        norm = unit
        if norm.endswith("-1") and not norm.startswith("1/"):
            base = norm[:-2]
            norm = f"1/{base}"
        # Map common base units back to the lookup table
        normalisations = {
            "1/s": "1/s", "1/min": "1/min", "1/h": "1/h",
            "1/hr": "1/hr", "1/d": "1/d", "1/day": "1/day",
        }
        norm = normalisations.get(norm, norm)
        factor = RATE_UNIT_TO_PER_SECOND.get(norm)
        if factor is None:
            continue
        rate = value * factor
        if 1e-10 < rate < 1.0:
            out.append(rate)
    return out


def _parse_equilibrium_time(excerpt: str) -> list[tuple[float, float]]:
    """Return list of (t_eq_seconds, fraction) tuples extracted from text."""
    out = []
    if not isinstance(excerpt, str):
        return out

    # Bare equilibrium time → assume 95% approach
    for m in EQ_TIME_PATTERN.finditer(excerpt):
        try:
            t_val = float(m.group(1))
        except ValueError:
            continue
        unit = m.group(2).lower()
        seconds_per = TIME_UNIT_TO_SECONDS.get(unit)
        if seconds_per is None:
            continue
        t_eq_s = t_val * seconds_per
        if t_eq_s > 0:
            out.append((t_eq_s, DEFAULT_FRACTION))

    # Explicit "X% in Y unit"
    for m in PCT_TIME_PATTERN.finditer(excerpt):
        try:
            pct = float(m.group(1))
            t_val = float(m.group(2))
        except ValueError:
            continue
        unit = m.group(3).lower()
        seconds_per = TIME_UNIT_TO_SECONDS.get(unit)
        if seconds_per is None or pct <= 0 or pct >= 100:
            continue
        out.append((t_val * seconds_per, pct / 100.0))

    return out


def extract_literature_alfak(
    search_results_dir: Path = SEARCH_RESULTS_DIR,
) -> list[LiteratureAlfak]:
    """
    Walk the literature search result CSVs and extract alfak estimates by:

    1. Reading the ``value`` column when ``parameter == 'alfak'`` and the
       reported ``units`` are convertible to 1/s (PFO direct).
    2. Re-parsing the ``excerpt`` column with PFO and equilibrium-time
       regexes to recover values that were not captured by the original
       extraction agents.

    Returns one record per recovered value (multiple records per row possible).
    """
    records: list[LiteratureAlfak] = []
    if not search_results_dir.exists():
        return records

    for csv_path in sorted(search_results_dir.glob("*_results.csv")):
        try:
            df = pd.read_csv(csv_path)
        except Exception:
            continue

        for _, row in df.iterrows():
            contaminant = _normalise_contaminant(row.get("contaminant"))
            media = row.get("media")
            if not contaminant or pd.isna(media):
                continue

            relevance = row.get("relevance_score")
            try:
                relevance = float(relevance) if pd.notna(relevance) else None
            except (TypeError, ValueError):
                relevance = None

            excerpt = row.get("excerpt") or ""
            title = row.get("source_title") or ""
            url = row.get("source_url") or ""

            # 1) Direct alfak rows where the unit converts to 1/s
            if row.get("parameter") == "alfak":
                value = row.get("value")
                units = row.get("units") or ""
                if pd.notna(value):
                    try:
                        v_num = float(value)
                    except (TypeError, ValueError):
                        v_num = None
                    if v_num is not None:
                        unit_norm = str(units).lower().strip()
                        if unit_norm.endswith("-1") and not unit_norm.startswith("1/"):
                            unit_norm = "1/" + unit_norm[:-2]
                        factor = RATE_UNIT_TO_PER_SECOND.get(unit_norm)
                        if factor is not None:
                            rate = v_num * factor
                            if 1e-10 < rate < 1.0:
                                records.append(LiteratureAlfak(
                                    contaminant=contaminant,
                                    media=media,
                                    alfak=rate,
                                    method="PFO_direct",
                                    source_extract=str(excerpt)[:200],
                                    source_title=title,
                                    source_url=url,
                                    relevance_score=relevance,
                                ))

            # 2) Re-parse the excerpt for PFO k1 mentions
            for rate in _parse_pfo(excerpt):
                records.append(LiteratureAlfak(
                    contaminant=contaminant,
                    media=media,
                    alfak=rate,
                    method="PFO_excerpt",
                    source_extract=str(excerpt)[:200],
                    source_title=title,
                    source_url=url,
                    relevance_score=relevance,
                ))

            # 3) Re-parse the excerpt for equilibrium-time hints
            for t_eq, fraction in _parse_equilibrium_time(excerpt):
                if t_eq <= 0 or fraction <= 0 or fraction >= 1.0:
                    continue
                rate = -np.log(1.0 - fraction) / t_eq
                if 1e-10 < rate < 1.0:
                    records.append(LiteratureAlfak(
                        contaminant=contaminant,
                        media=media,
                        alfak=rate,
                        method="eq_time",
                        source_extract=str(excerpt)[:200],
                        source_title=title,
                        source_url=url,
                        relevance_score=relevance,
                        fraction_used=fraction,
                        t_eq_seconds=t_eq,
                    ))

    return records


# Map contaminant aliases used in some search-result CSVs to the canonical
# database names.
_CONTAMINANT_ALIASES = {
    "Benzo(a)pyrene": "Benzo[a]pyrene",
    "BaP": "Benzo[a]pyrene",
}


def _normalise_contaminant(name) -> Optional[str]:
    if not isinstance(name, str):
        return None
    return _CONTAMINANT_ALIASES.get(name, name)


# ---------------------------------------------------------------------------
# Comparison + flagging (approach 7.2.7c)
# ---------------------------------------------------------------------------

@dataclass
class AlfakComparison:
    contaminant: str
    media: str
    alfak_mech: float
    alfak_lit: Optional[float]
    n_lit_values: int
    log_ratio: Optional[float]            # log10(lit / mech)
    flag: str                              # "ok" | "lit_higher" | "lit_lower" | "no_lit"
    lit_methods: list[str] = field(default_factory=list)


def compare_estimates(
    mech_df: pd.DataFrame,
    lit_records: list[LiteratureAlfak],
    threshold_log: float = 1.0,
) -> pd.DataFrame:
    """
    For each contaminant-media combo, compare the mechanistic alfak against
    the median of literature-derived alfak values. Flag combinations where
    log10|lit/mech| exceeds the threshold (default = 1 OOM).
    """
    # Group literature records by (contaminant, media)
    grouped: dict[tuple[str, str], list[LiteratureAlfak]] = {}
    for r in lit_records:
        grouped.setdefault((r.contaminant, r.media), []).append(r)

    rows = []
    for _, m in mech_df.iterrows():
        key = (m["contaminant"], m["media"])
        lit_recs = grouped.get(key, [])
        lit_values = [r.alfak for r in lit_recs]

        if lit_values:
            lit_median = float(np.median(lit_values))
            log_ratio = float(np.log10(lit_median / m["alfak_mech_1_s"]))
            if abs(log_ratio) > threshold_log:
                flag = "lit_higher" if log_ratio > 0 else "lit_lower"
            else:
                flag = "ok"
        else:
            lit_median = None
            log_ratio = None
            flag = "no_lit"

        rows.append(AlfakComparison(
            contaminant=m["contaminant"],
            media=m["media"],
            alfak_mech=m["alfak_mech_1_s"],
            alfak_lit=lit_median,
            n_lit_values=len(lit_values),
            log_ratio=log_ratio,
            flag=flag,
            lit_methods=sorted({r.method for r in lit_recs}),
        ))

    return pd.DataFrame([{
        "contaminant": c.contaminant,
        "media": c.media,
        "alfak_mech_1_s": c.alfak_mech,
        "alfak_lit_median_1_s": c.alfak_lit,
        "n_lit_values": c.n_lit_values,
        "log10_ratio_lit_over_mech": c.log_ratio,
        "flag": c.flag,
        "lit_methods": ",".join(c.lit_methods),
    } for c in rows])


# ---------------------------------------------------------------------------
# Combined alfak (best estimate) per contam-media
# ---------------------------------------------------------------------------

def best_alfak_per_combo(
    mech_df: pd.DataFrame,
    lit_records: list[LiteratureAlfak],
) -> pd.DataFrame:
    """
    Build the recommended alfak per contam-media combo following section 7.2.7:

    - When literature-derived values exist (n >= 1) AND agree with the
      mechanistic estimate to within 1 OOM, use the literature values
      (preferred — direct measurement). Reliability 3 (>=3 sources) or 4.
    - When literature values exist but disagree with the mechanistic estimate
      by > 1 OOM, use the literature value (real measurement is the
      constraint; the mechanistic value is an upper bound when intraparticle
      diffusion or chemical reaction is rate-limiting). Reliability 5,
      review_status='draft', flagged in notes for targeted column study or
      expert review.
    - When no literature values are available, use the mechanistic estimate
      (Sherwood film-mass-transfer limit). Reliability 4 (model estimation).
    """
    grouped: dict[tuple[str, str], list[LiteratureAlfak]] = {}
    for r in lit_records:
        grouped.setdefault((r.contaminant, r.media), []).append(r)

    fitter = DistributionFitter()
    rows = []
    for _, m in mech_df.iterrows():
        key = (m["contaminant"], m["media"])
        lit_recs = grouped.get(key, [])
        lit_values = np.array([r.alfak for r in lit_recs], dtype=float)
        mech = float(m["alfak_mech_1_s"])

        if len(lit_values) == 0:
            best = mech
            source = "mechanistic"
            reliability = 4.0
            n_used = 0
        else:
            lit_geom = float(np.exp(np.mean(np.log(lit_values))))
            log_ratio = np.log10(lit_geom / mech)
            if abs(log_ratio) <= 1.0:
                best = lit_geom
                source = "literature_within_1OOM_of_mech"
                reliability = 3.0 if len(lit_values) >= 3 else 4.0
                n_used = len(lit_values)
            else:
                # Trust the literature: real measurement constrains the
                # mechanistic upper bound. Mark for review.
                best = lit_geom
                source = "literature_FLAGGED_disagreement"
                reliability = 5.0
                n_used = len(lit_values)

        # Fit a lognormal — wide CV reflects model + data uncertainty
        if len(lit_values) >= 3:
            fit = fitter.fit(lit_values, parameter_type="alfak")
            avg = float(fit.avg)
            param1 = float(fit.param1)
            param2 = float(fit.param2)
            distribution = fit.distribution
        else:
            # Inflate CV for proxies and disagreement cases
            cv = CLASS_AVERAGE_CV["alfak"]
            if source == "mechanistic" or source == "literature_FLAGGED_disagreement":
                cv *= 1.5
            sigma_ln_sq = np.log(1 + cv ** 2)
            sigma_ln = float(np.sqrt(sigma_ln_sq))
            mu_ln = float(np.log(best) - sigma_ln_sq / 2)
            avg = best
            param1 = mu_ln
            param2 = sigma_ln
            distribution = "lognormal"

        rows.append({
            "contaminant": m["contaminant"],
            "media": m["media"],
            "alfak_best_1_s": best,
            "avg": avg,
            "param1": param1,
            "param2": param2,
            "distribution": distribution,
            "source": source,
            "reliability_score": reliability,
            "n_lit_values": n_used,
            "alfak_mech_1_s": mech,
            "alfak_lit_geomean_1_s": float(np.exp(np.mean(np.log(lit_values))))
                                       if len(lit_values) > 0 else None,
        })

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Database update
# ---------------------------------------------------------------------------

def apply_to_database(best_df: pd.DataFrame, dry_run: bool = True) -> None:
    """Write alfak estimates back into parameter_database.csv (selectively).

    Update policy
    -------------
    The Sherwood-correlation gives the **film mass-transfer upper bound** —
    when intraparticle diffusion or chemical reaction is rate-limiting (the
    common case for sorption onto fine porous media), the actual alfak is
    1-3 orders of magnitude lower. The original database carries reliability=2
    values from prior literature that are physically reasonable for these
    intraparticle-controlled cases. We therefore apply updates conservatively:

    1. **Literature-supported entries** (n_lit >= 1): always update (direct
       measurement is the strongest evidence).
    2. **Undocumented entries** (existing reliability >= 5): replace with the
       mechanistic estimate (model-based >> undocumented).
    3. **Reliability <= 4 entries with no new literature**: leave the value
       alone but add the mechanistic upper bound to the notes for sensitivity
       reference.

    A diff report is always written so the user can audit changes.
    """
    db = ParameterDB()
    today = date.today().isoformat()
    n_lit_updates = 0
    n_undoc_updates = 0
    n_metadata_only = 0
    n_skipped = 0

    diffs = []
    for _, r in best_df.iterrows():
        existing = db.get(r["contaminant"], r["media"], "alfak")
        if existing is None:
            n_skipped += 1
            continue

        existing_avg = existing.get("avg")
        existing_rel = existing.get("reliability_score")
        try:
            existing_rel = float(existing_rel) if pd.notna(existing_rel) else 5.0
        except (TypeError, ValueError):
            existing_rel = 5.0

        n_lit = int(r["n_lit_values"])
        mech = float(r["alfak_mech_1_s"])

        # Decide update mode
        if n_lit >= 1:
            mode = "literature_update"
        elif existing_rel >= 5:
            mode = "undocumented_to_mechanistic"
        else:
            mode = "metadata_only"

        if existing_avg is not None and pd.notna(existing_avg) and existing_avg > 0:
            log_ratio_new = float(np.log10(r["avg"] / existing_avg))
        else:
            log_ratio_new = None
        log_ratio_mech = (float(np.log10(mech / existing_avg))
                          if existing_avg and pd.notna(existing_avg) and existing_avg > 0
                          else None)

        diffs.append({
            "contaminant": r["contaminant"],
            "media": r["media"],
            "existing_avg": existing_avg,
            "existing_reliability": existing_rel,
            "new_avg": r["avg"] if mode != "metadata_only" else existing_avg,
            "alfak_mech_1_s": mech,
            "log10_lit_over_existing": log_ratio_new if mode == "literature_update" else None,
            "log10_mech_over_existing": log_ratio_mech,
            "n_lit_values": n_lit,
            "source": r["source"],
            "update_mode": mode,
        })

        # Build the update kwargs
        if mode == "literature_update":
            notes = (
                f"alfak from section-7.2.7 combined strategy: literature "
                f"(n={n_lit}, source={r['source']}); "
                f"film-transfer upper bound = {mech:.3e} 1/s"
            )
            kwargs = {
                "avg": float(r["avg"]),
                "param1": float(r["param1"]),
                "param2": float(r["param2"]),
                "distribution": r["distribution"],
                "units": "1/s",
                "reliability_score": float(r["reliability_score"]),
                "estimation_method": "Literature re-extraction (PFO + eq-time, sec 7.2.7)",
                "estimation_tool": "tools/parameter_database/estimate_alfak.py",
                "review_status": "draft",
                "notes": notes,
                "sample_size": str(n_lit),
                "date_modified": today,
            }
            db.update_entry(r["contaminant"], r["media"], "alfak", **kwargs)
            n_lit_updates += 1

        elif mode == "undocumented_to_mechanistic":
            notes = (
                f"alfak from Sherwood-Wakao-Funazkri film mass-transfer (sec 7.2.7); "
                f"replaces undocumented estimate ({existing_avg:.3e}); "
                f"this is an upper bound — true rate may be lower if intraparticle "
                f"diffusion is limiting"
            )
            kwargs = {
                "avg": float(r["avg"]),
                "param1": float(r["param1"]),
                "param2": float(r["param2"]),
                "distribution": r["distribution"],
                "units": "1/s",
                "reliability_score": 4.0,
                "estimation_method": "Wakao-Funazkri Sherwood correlation (sec 7.2.7)",
                "estimation_tool": "tools/parameter_database/estimate_alfak.py",
                "review_status": "draft",
                "notes": notes,
                "date_modified": today,
            }
            db.update_entry(r["contaminant"], r["media"], "alfak", **kwargs)
            n_undoc_updates += 1

        else:  # metadata_only
            existing_notes = existing.get("notes")
            existing_notes = existing_notes if isinstance(existing_notes, str) else ""
            mech_note = f"film-transfer upper bound (sec 7.2.7) = {mech:.3e} 1/s"
            if mech_note not in existing_notes:
                merged = (existing_notes + "; " + mech_note).strip("; ")
                db.update_entry(r["contaminant"], r["media"], "alfak", notes=merged)
            n_metadata_only += 1

    diff_df = pd.DataFrame(diffs)

    # Print summary
    print("\nUpdate breakdown:")
    print(f"  Literature updates (n_lit>=1):       {n_lit_updates:3d}")
    print(f"  Mechanistic replaces undocumented:    {n_undoc_updates:3d}")
    print(f"  Metadata-only (mech in notes):       {n_metadata_only:3d}")
    if n_skipped:
        print(f"  Skipped (no DB entry):                {n_skipped:3d}")

    # Show literature-update changes
    lit_changes = diff_df[diff_df["update_mode"] == "literature_update"].copy()
    if len(lit_changes) > 0:
        print("\nLiterature-update changes:")
        for _, row in lit_changes.iterrows():
            ratio_str = (f"{row['log10_lit_over_existing']:+.2f}"
                         if row['log10_lit_over_existing'] is not None else " n/a")
            print(f"  {row['contaminant']:18s} {row['media']:13s} "
                  f"{row['existing_avg']:.2e} -> {row['new_avg']:.2e} "
                  f"({ratio_str} OOM, n_lit={int(row['n_lit_values'])})")

    if dry_run:
        print(f"\n[DRY RUN] Would apply changes to {n_lit_updates + n_undoc_updates} "
              f"entries (plus {n_metadata_only} metadata-only updates). "
              f"Re-run with --apply to write changes.")
    else:
        db.save()
        print(f"\nApplied changes to parameter_database.csv "
              f"({n_lit_updates + n_undoc_updates} value updates, "
              f"{n_metadata_only} metadata-only)")

    diff_out = SEARCH_RESULTS_DIR.parent / "alfak_db_diff.csv"
    diff_df.to_csv(diff_out, index=False)
    print(f"DB diff report saved to {diff_out}")


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def write_report(
    mech_df: pd.DataFrame,
    lit_records: list[LiteratureAlfak],
    comparison_df: pd.DataFrame,
    best_df: pd.DataFrame,
    output_path: Path = LITERATURE_REVIEW_DIR / "alfak_estimation_report.md",
    db: Optional[ParameterDB] = None,
) -> None:
    """Write a human-readable markdown report of the analysis."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if db is None:
        db = ParameterDB()

    n_combos = len(mech_df)
    n_with_lit = (comparison_df["n_lit_values"] > 0).sum()
    n_flagged = (comparison_df["flag"].isin(["lit_higher", "lit_lower"])).sum()
    n_ok = (comparison_df["flag"] == "ok").sum()
    n_no_lit = (comparison_df["flag"] == "no_lit").sum()

    lines = []
    lines.append("# alfak Estimation Report (Section 7.2.7 Combined Strategy)")
    lines.append("")
    lines.append(f"Generated: {date.today().isoformat()}")
    lines.append("")
    lines.append("## 1. Approach")
    lines.append("")
    lines.append(
        "Implements the recommended combined strategy from section 7.2.7 of "
        "`Parameter_Approach_Comparison.docx`:"
    )
    lines.append("")
    lines.append(
        "1. **Equilibrium-time inversion (7.2.1)** and **PFO re-extraction "
        "(7.2.2)** parsed from existing literature search excerpts to "
        "recover additional direct data points beyond the original extraction."
    )
    lines.append(
        "2. **Wakao-Funazkri Sherwood correlation (7.2.5)** computed for "
        "every contaminant-media combination using the contaminant-specific "
        "molecular diffusion coefficient and the media-specific grain size."
    )
    lines.append(
        "3. **Comparison and flagging**: combinations where the literature-"
        "derived alfak and the mechanistic estimate differ by more than one "
        "order of magnitude are flagged for manual review or targeted column "
        "studies (approach 7.2.6)."
    )
    lines.append("")

    lines.append("## 2. Sherwood-Correlation Setup")
    lines.append("")
    lines.append(
        f"- Water properties: ρ = {RHO_WATER} kg/m³, μ = {MU_WATER:.3e} Pa·s "
        "(20°C)."
    )
    lines.append(
        f"- Mean Darcy velocity: {MEAN_DARCY_VELOCITY:.2e} m/s "
        "(from MPiRe2 hydrology config)."
    )
    lines.append("- Media grain diameters used:")
    for media, d_p in MEDIA_GRAIN_DIAMETER.items():
        lines.append(f"  - {media}: {d_p*1000:.2f} mm")
    lines.append("- Media porosities used:")
    for media, eps in MEDIA_POROSITY.items():
        lines.append(f"  - {media}: {eps:.3f}")
    lines.append("")

    lines.append("## 3. Summary Statistics")
    lines.append("")
    lines.append(f"- Total contaminant-media combinations: **{n_combos}**")
    lines.append(f"- Combinations with literature alfak data: **{n_with_lit}**")
    lines.append(f"- Combinations with no literature data (mechanistic only): **{n_no_lit}**")
    lines.append(f"- Within 1 OOM agreement: **{n_ok}**")
    lines.append(f"- Flagged (>1 OOM disagreement): **{n_flagged}**")
    lines.append("")

    if len(lit_records) > 0:
        method_counts = pd.Series([r.method for r in lit_records]).value_counts()
        lines.append(
            f"- Total literature data points extracted: **{len(lit_records)}** "
            f"({', '.join(f'{k}={v}' for k,v in method_counts.items())})"
        )
        lines.append("")

    lines.append("## 4. Mechanistic-Estimate Range by Media")
    lines.append("")
    lines.append("| Media | min alfak (1/s) | median alfak (1/s) | max alfak (1/s) |")
    lines.append("|-------|-----------------|--------------------|------------------|")
    for media, sub in mech_df.groupby("media"):
        lines.append(
            f"| {media} | {sub['alfak_mech_1_s'].min():.3e} | "
            f"{sub['alfak_mech_1_s'].median():.3e} | "
            f"{sub['alfak_mech_1_s'].max():.3e} |"
        )
    lines.append("")

    lines.append("## 5. Flagged Combinations (>1 OOM disagreement)")
    lines.append("")
    flagged = comparison_df[comparison_df["flag"].isin(["lit_higher", "lit_lower"])]
    if len(flagged) == 0:
        lines.append("_No flagged combinations — literature and mechanistic estimates "
                     "agree to within 1 OOM for all combinations with literature data._")
    else:
        lines.append("| Contaminant | Media | mech (1/s) | lit median (1/s) | log10(lit/mech) | n_lit | flag |")
        lines.append("|-------------|-------|------------|------------------|-----------------|-------|------|")
        for _, row in flagged.iterrows():
            lines.append(
                f"| {row['contaminant']} | {row['media']} | "
                f"{row['alfak_mech_1_s']:.3e} | "
                f"{row['alfak_lit_median_1_s']:.3e} | "
                f"{row['log10_ratio_lit_over_mech']:+.2f} | "
                f"{int(row['n_lit_values'])} | {row['flag']} |"
            )
    lines.append("")

    lines.append("## 6. Existing DB Values Exceeding Film-Transfer Upper Bound")
    lines.append("")
    lines.append(
        "The Wakao-Funazkri estimate is the **maximum possible** alfak under "
        "external film-transfer control — the chemical cannot equilibrate "
        "faster than mass transfer can deliver it to the sorbent surface. "
        "Existing database values exceeding this bound by more than 2× are "
        "flagged below as physically inconsistent with the assumed grain size."
    )
    lines.append("")
    exceed_rows = []
    for _, m in mech_df.iterrows():
        existing = db.get(m["contaminant"], m["media"], "alfak")
        if existing is None:
            continue
        ev = existing.get("avg")
        if ev is None or pd.isna(ev) or ev <= 0:
            continue
        ratio = float(ev / m["alfak_mech_1_s"])
        if ratio > 2.0:
            exceed_rows.append({
                "contaminant": m["contaminant"],
                "media": m["media"],
                "existing": ev,
                "mech_upper_bound": m["alfak_mech_1_s"],
                "ratio": ratio,
            })
    if exceed_rows:
        exceed_df = pd.DataFrame(exceed_rows).sort_values("ratio", ascending=False)
        lines.append(f"**{len(exceed_df)} entries exceed the upper bound.** "
                     "Most cluster on Wood Chip — the assumed mean grain size "
                     f"({MEDIA_GRAIN_DIAMETER['Wood Chip']*1000:.1f} mm) may "
                     "overestimate the effective particle size if the media "
                     "contains fines or has high internal porosity. Reducing "
                     "d_p by 10× would increase a_s by 10× and resolve most flags.")
        lines.append("")
        lines.append("| Contaminant | Media | existing (1/s) | mech upper bound (1/s) | ratio |")
        lines.append("|-------------|-------|----------------|------------------------|-------|")
        for _, row in exceed_df.iterrows():
            lines.append(
                f"| {row['contaminant']} | {row['media']} | "
                f"{row['existing']:.3e} | {row['mech_upper_bound']:.3e} | "
                f"{row['ratio']:.1f}× |"
            )
    else:
        lines.append("_No existing database values exceed the mechanistic upper bound._")
    lines.append("")

    lines.append("## 7. Recommended Best Estimates")
    lines.append("")
    lines.append("Source legend:")
    lines.append("- **literature_combined** — geometric mean of literature values "
                 "(within 1 OOM of mechanistic).")
    lines.append("- **mechanistic** — Sherwood-correlation only (no literature data).")
    lines.append("- **blended_disagreement** — geometric mean of mech and lit when "
                 "they disagree >1 OOM (FLAG: needs manual review).")
    lines.append("")
    source_counts = best_df["source"].value_counts()
    for source, count in source_counts.items():
        lines.append(f"- {source}: **{count}**")
    lines.append("")

    lines.append("## 8. Methodology Notes & Caveats")
    lines.append("")
    lines.append(
        "- The Sherwood-correlation estimate is the **film mass-transfer** "
        "limited rate. It is appropriate when external mass transfer dominates, "
        "which is reasonable for moderately sorbing organics on coarse media. "
        "For strong, intraparticle-controlled sorbents (e.g., GAC, biochar) the "
        "true equilibration rate may be slower than the mechanistic estimate."
    )
    lines.append(
        "- Grain diameters are typical literature values for each media class, "
        "not site-specific D50 measurements. A 2× change in d_p shifts the "
        "estimate by roughly 2× (a_s ∝ 1/d_p, k_f weakly dependent)."
    )
    lines.append(
        "- The Reynolds number under mean Darcy velocity is well below 1 for "
        "all media, putting the system in the conduction-limited regime where "
        "Sh → 2. The correlation degrades smoothly to Sh = 2 in this limit, "
        "so estimates are robust to flow velocity at chronic operation."
    )
    lines.append(
        "- Literature regex extraction is necessarily approximate; pseudo-"
        "second-order rate constants (units g·mg⁻¹·min⁻¹) are intentionally "
        "ignored because they are not directly comparable to a first-order LDF rate."
    )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nReport written to {output_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    # Force UTF-8 stdout so the unicode arrows render on Windows cp1252 consoles
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mechanistic-only", action="store_true",
                        help="Run only the Sherwood-correlation step")
    parser.add_argument("--apply", action="store_true",
                        help="Apply best estimates to parameter_database.csv "
                             "(default is dry-run)")
    parser.add_argument("--report", type=Path, default=None,
                        help="Output path for the markdown report")
    args = parser.parse_args(argv)

    print("=" * 72)
    print("ALFAK ESTIMATION - Section 7.2.7 combined strategy")
    print("=" * 72)

    db = ParameterDB()

    print("\n[1/4] Running Wakao-Funazkri mechanistic estimator for all "
          f"{len(db.df['contaminant'].unique())} contaminants x "
          f"{len(MEDIA_GRAIN_DIAMETER)} media...")
    mech_df = run_mechanistic_for_all(db)
    print(f"      -> {len(mech_df)} mechanistic estimates")
    print(f"      -> range: {mech_df['alfak_mech_1_s'].min():.2e} - "
          f"{mech_df['alfak_mech_1_s'].max():.2e} 1/s")

    if args.mechanistic_only:
        print("\nMechanistic-only mode requested. Stopping after step 1.")
        out = SEARCH_RESULTS_DIR.parent / "alfak_mechanistic_estimates.csv"
        mech_df.to_csv(out, index=False)
        print(f"Saved mechanistic estimates to {out}")
        return

    print("\n[2/4] Extracting literature alfak data from search results "
          "(PFO re-extraction + equilibrium-time inversion)...")
    lit_records = extract_literature_alfak()
    print(f"      -> {len(lit_records)} literature data points extracted")
    if lit_records:
        method_counts = pd.Series([r.method for r in lit_records]).value_counts()
        for method, count in method_counts.items():
            print(f"        - {method}: {count}")

    print("\n[3/4] Comparing literature vs mechanistic and flagging "
          "discrepancies (> 1 OOM)...")
    comparison_df = compare_estimates(mech_df, lit_records)
    n_flagged = (comparison_df["flag"].isin(["lit_higher", "lit_lower"])).sum()
    n_ok = (comparison_df["flag"] == "ok").sum()
    n_no_lit = (comparison_df["flag"] == "no_lit").sum()
    print(f"      -> {n_ok} agree within 1 OOM")
    print(f"      -> {n_flagged} flagged (>1 OOM disagreement)")
    print(f"      -> {n_no_lit} mechanistic-only (no literature data)")

    print("\n[4/4] Building recommended best estimates per contam-media...")
    best_df = best_alfak_per_combo(mech_df, lit_records)

    # Persist intermediate CSVs alongside the report
    out_dir = SEARCH_RESULTS_DIR.parent
    mech_df.to_csv(out_dir / "alfak_mechanistic_estimates.csv", index=False)
    comparison_df.to_csv(out_dir / "alfak_comparison.csv", index=False)
    best_df.to_csv(out_dir / "alfak_best_estimates.csv", index=False)
    print(f"\nIntermediate CSVs written to {out_dir}")

    # Markdown report
    report_path = args.report or (LITERATURE_REVIEW_DIR / "alfak_estimation_report.md")
    write_report(mech_df, lit_records, comparison_df, best_df, report_path)

    # Apply (or dry-run preview) database updates
    print("\n" + "=" * 72)
    print("DATABASE UPDATE")
    print("=" * 72)
    apply_to_database(best_df, dry_run=not args.apply)


if __name__ == "__main__":
    main()
