"""
Molecular Diffusion Coefficient (Dm) Estimator

Fills all 102 missing Dm entries using:
- Metals: published ionic diffusion coefficients (Li & Gregory 1974, CRC Handbook)
- Organics: Wilke-Chang equation using LeBas molar volumes

Usage:
    python -m tools.parameter_database.estimate_dm           # preview
    python -m tools.parameter_database.estimate_dm --apply   # update database
"""
import argparse
import math
from datetime import date

import numpy as np

from tools.parameter_database.db_manager import ParameterDB

# ======================================================================
# Published ionic diffusion coefficients at 25C in water (m2/s)
# Sources: Li & Gregory (1974), CRC Handbook of Chemistry & Physics
# ======================================================================
METAL_DM = {
    "Cadmium":  7.17e-10,   # Cd2+, Li & Gregory 1974
    "Copper":   7.33e-10,   # Cu2+, Li & Gregory 1974
    "Lead":     9.45e-10,   # Pb2+, Li & Gregory 1974
    "Nickel":   6.79e-10,   # Ni2+, Li & Gregory 1974
    "Zinc":     7.03e-10,   # Zn2+, Li & Gregory 1974
}

# ======================================================================
# Organic contaminant properties for Wilke-Chang estimation
# Molar volumes estimated via LeBas additive method (cm3/mol)
# Molecular weights from PubChem (g/mol)
# ======================================================================
ORGANIC_PROPERTIES = {
    # contaminant: (MW g/mol, LeBas_Vm cm3/mol)
    "Atrazine":          (215.7, 212.6),
    "Benzo[a]pyrene":    (252.3, 219.0),
    "Bifenthrin":        (422.9, 415.4),
    "Caffeine":          (194.2, 168.4),
    "Carbendazim":       (191.2, 171.6),
    "DEHP":              (390.6, 428.8),
    "Fipronil":          (437.1, 282.4),
    "Fluoranthene":      (202.3, 183.6),
    "Pentachlorophenol": (266.3, 175.4),
    "Pyrene":            (202.3, 183.6),
    "TCPP":              (327.6, 304.2),
    "SRP":               (98.0,  57.4),   # H2PO4- / HPO4^2-, orthophosphate
}

# Wilke-Chang parameters for water as solvent
PHI_WATER = 2.6        # association factor for water
MW_WATER = 18.015      # molecular weight of water (g/mol)
MU_WATER = 0.8904e-3   # viscosity of water at 25C (Pa.s = kg/(m.s))
T_REF = 298.15         # reference temperature (K)

# SRP uses published phosphate diffusion coefficient directly
SRP_DM = 8.46e-10  # HPO4^2- at 25C, Li & Gregory 1974


def wilke_chang_dm(molar_volume_cm3):
    """
    Estimate Dm using the Wilke-Chang equation.

    Dm = 7.4e-8 * (phi * MW_solvent)^0.5 * T / (mu * Vm^0.6)

    Returns Dm in m2/s.
    """
    # Wilke-Chang gives Dm in cm2/s
    dm_cm2s = (
        7.4e-8
        * (PHI_WATER * MW_WATER) ** 0.5
        * T_REF
        / (MU_WATER * 1000 * molar_volume_cm3 ** 0.6)  # mu in cP = mPa.s
    )
    return dm_cm2s * 1e-4  # convert cm2/s to m2/s


def estimate_all_dm():
    """
    Compute Dm estimates for all 17 contaminants.

    Returns dict of {contaminant: (dm_value, method, reference)}.
    """
    results = {}

    # Metals: published values
    for contam, dm in METAL_DM.items():
        results[contam] = (dm, "published ionic diffusion coefficient", "Li & Gregory 1974; CRC Handbook")

    # SRP: published phosphate value
    results["SRP"] = (SRP_DM, "published ionic diffusion coefficient", "Li & Gregory 1974")

    # Organics: Wilke-Chang
    for contam, (mw, vm) in ORGANIC_PROPERTIES.items():
        if contam == "SRP":
            continue  # already handled
        dm = wilke_chang_dm(vm)
        results[contam] = (dm, "Wilke-Chang equation (LeBas molar volume)", "Wilke & Chang 1955")

    return results


def preview_estimates():
    """Print estimated Dm values for review."""
    results = estimate_all_dm()

    print("=" * 80)
    print("MOLECULAR DIFFUSION COEFFICIENT (Dm) ESTIMATES")
    print("=" * 80)
    print(f"{'Contaminant':<22} {'Dm (m2/s)':>12} {'Method':<45} {'Reference'}")
    print("-" * 110)

    for contam in sorted(results.keys()):
        dm, method, ref = results[contam]
        print(f"{contam:<22} {dm:12.3e} {method:<45} {ref}")

    print()
    print(f"Total: {len(results)} contaminants")
    print(f"Entries to update: {len(results) * 6} (each contaminant x 6 media)")
    print(f"Distribution: uniform(0.8*Dm, 1.2*Dm) reflecting ~20% method uncertainty")
    print(f"Reliability score: 4 (model estimation)")


def apply_estimates():
    """Update the parameter database with Dm estimates."""
    db = ParameterDB()
    results = estimate_all_dm()
    updated = 0

    for contam, (dm, method, ref) in results.items():
        for media in sorted(db.valid_media):
            entry = db.get(contam, media, "Dm")
            if entry is None:
                continue

            db.update_entry(
                contam, media, "Dm",
                avg=dm,
                param1=dm * 0.8,
                param2=dm * 1.2,
                distribution="uniform",
                cv=0.115,  # CV for uniform(0.8x, 1.2x) = (0.4x)/(sqrt(12)*x) ≈ 0.115
                reliability_score=4.0,
                estimation_method=method,
                estimation_tool="estimate_dm.py",
                ref_type="C",
                references=ref,
                review_status="draft",
            )
            updated += 1

    db.save()
    print(f"\nUpdated {updated} Dm entries in the database.")
    return updated


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Estimate Dm for all contaminants")
    parser.add_argument("--apply", action="store_true",
                        help="Apply estimates to the database (default: preview only)")
    args = parser.parse_args()

    preview_estimates()

    if args.apply:
        print()
        apply_estimates()
