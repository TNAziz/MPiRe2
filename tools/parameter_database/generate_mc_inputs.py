"""
Monte Carlo Input Generator

Generates MCStartingConditions2.csv for the MPiRe2 HPC runner,
with N parameter sets for each contaminant-media combination.

Usage:
    # Generate 1000 MC parameter sets for all contaminant-media combos:
    python -m tools.parameter_database.generate_mc_inputs

    # Single contaminant-media:
    python -m tools.parameter_database.generate_mc_inputs --contaminant Copper --media Base

    # Custom N and seed:
    python -m tools.parameter_database.generate_mc_inputs --n-sets 500 --seed 12345

    # Generate individual contam.txt files for a set:
    python -m tools.parameter_database.generate_mc_inputs --contam-txt --contaminant Copper --media Base
"""
import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from tools.parameter_database.db_manager import ParameterDB

# Import sampler from sibling package
import sys
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))
from tools.parameter_sampling.pollutant_parameter_sampler import PollutantParameterSampler

OUTPUT_DIR = ROOT_DIR / "data" / "mc_inputs"

# Parameters required by transport model (contam.txt format)
CONTAM_PARAMS = ["halfbio", "Kd", "alfak", "cBack", "skBack", "Kvol"]

# Metadata to record for reproducibility
METADATA_KEYS = ["database_version", "n_sets", "seed", "generation_date",
                 "contaminants", "media_types"]


def generate_mc_csv(contaminant=None, media=None, n_sets=1000, seed=42,
                    output_dir=None):
    """
    Generate MCStartingConditions2.csv with N parameter sets.

    Each row = one MC realization with columns for all transport parameters.

    Args:
        contaminant: Single contaminant (None = all)
        media: Single media type (None = all)
        n_sets: Number of MC parameter sets
        seed: Random seed for reproducibility
        output_dir: Output directory (default: data/mc_inputs/)

    Returns:
        Path to generated CSV
    """
    output_dir = Path(output_dir) if output_dir else OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    sampler = PollutantParameterSampler(seed=seed)
    db = ParameterDB()

    # Determine contaminants and media to process
    contaminants = [contaminant] if contaminant else sampler.contaminants
    media_types = [media] if media else sampler.media_types

    print("=" * 70)
    print("MONTE CARLO INPUT GENERATOR")
    print("=" * 70)
    print(f"N sets:        {n_sets}")
    print(f"Seed:          {seed}")
    print(f"Contaminants:  {len(contaminants)}")
    print(f"Media types:   {len(media_types)}")
    print(f"Total combos:  {len(contaminants) * len(media_types)}")
    print()

    all_records = []

    for contam in contaminants:
        for med in media_types:
            # Generate parameter sets
            mc_df = sampler.generate_mc_parameter_sets(
                contam, med, n_sets=n_sets, seed=seed
            )

            # Add metadata columns
            mc_df.insert(0, "contaminant", contam)
            mc_df.insert(1, "media", med)

            all_records.append(mc_df)
            print(f"  Generated {n_sets} sets for {contam}/{med}")

    # Combine all
    combined = pd.concat(all_records, ignore_index=True)

    # Save
    if contaminant and media:
        safe_name = f"{contaminant}_{media}".replace(" ", "_")
        csv_path = output_dir / f"MC_{safe_name}_n{n_sets}_s{seed}.csv"
    else:
        csv_path = output_dir / f"MCStartingConditions2_n{n_sets}_s{seed}.csv"

    combined.to_csv(csv_path, index=False)
    print(f"\nSaved {len(combined)} rows to {csv_path}")

    # Save metadata
    meta = {
        "database_version": str(sampler.source_path),
        "n_sets": n_sets,
        "seed": seed,
        "generation_date": date.today().isoformat(),
        "contaminants": contaminants,
        "media_types": media_types,
        "total_rows": len(combined),
        "parameters": list(combined.columns),
    }
    meta_path = csv_path.with_suffix(".json")
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Saved metadata to {meta_path}")

    return csv_path


def generate_contam_txt_set(contaminant, media, n_sets=1000, seed=42,
                            output_dir=None):
    """
    Generate a directory of contam.txt files, one per MC realization.

    This is an alternative to the single CSV approach, for compatibility
    with the existing transport model runner.

    Args:
        contaminant: Contaminant name
        media: Media type
        n_sets: Number of MC parameter sets
        seed: Random seed
        output_dir: Output directory

    Returns:
        Path to output directory
    """
    output_dir = Path(output_dir) if output_dir else OUTPUT_DIR
    safe_name = f"{contaminant}_{media}".replace(" ", "_")
    set_dir = output_dir / f"contam_txt_{safe_name}_n{n_sets}"
    set_dir.mkdir(parents=True, exist_ok=True)

    sampler = PollutantParameterSampler(seed=seed)

    # Generate all sets at once
    mc_df = sampler.generate_mc_parameter_sets(
        contaminant, media, n_sets=n_sets, seed=seed
    )

    print(f"Generating {n_sets} contam.txt files for {contaminant}/{media}...")

    for i in range(n_sets):
        row = mc_df.iloc[i]

        # contam.txt format (9 lines, database units):
        # [0] halfbio (d), [1] Kd (L/kg), [2] alfak (1/s), [3] cBack (mg/L),
        # [4] skBack (mg/kg), [5-7] unused, [8] Kvol (1/d)
        # Note: transport.py converts Kvol from 1/d to 1/s internally
        lines = [
            str(row.get("halfbio", 0)),
            str(row.get("Kd", 0)),
            str(row.get("alfak", 0)),
            str(row.get("cBack", 0)),
            str(row.get("skBack", 0)),
            "0",  # H'_c (not in DB)
            "0",  # kL/kG (not in DB)
            "0",  # K_Lgsur (not in DB)
            str(row.get("Kvol", 0)),
        ]

        contam_path = set_dir / f"contam_{i:04d}.txt"
        contam_path.write_text("\n".join(lines) + "\n")

    print(f"Wrote {n_sets} files to {set_dir}")

    # Save metadata
    meta = {
        "contaminant": contaminant,
        "media": media,
        "n_sets": n_sets,
        "seed": seed,
        "generation_date": date.today().isoformat(),
        "format": "contam.txt (9 lines)",
    }
    meta_path = set_dir / "metadata.json"
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)

    return set_dir


def print_summary(csv_path):
    """Print summary statistics of generated MC inputs."""
    df = pd.read_csv(csv_path)

    print("=" * 70)
    print("MC INPUT SUMMARY")
    print("=" * 70)
    print(f"File: {csv_path}")
    print(f"Total rows: {len(df)}")
    print(f"Contaminants: {df['contaminant'].nunique()}")
    print(f"Media types: {df['media'].nunique()}")
    print()

    # Statistics per parameter
    param_cols = [c for c in df.columns
                  if c not in ("contaminant", "media", "realization")]

    print(f"{'Parameter':<12} {'Mean':>12} {'Std':>12} {'Min':>12} {'Max':>12}")
    print("-" * 60)
    for col in param_cols:
        vals = df[col].dropna()
        if len(vals) > 0:
            print(f"{col:<12} {vals.mean():12.4g} {vals.std():12.4g} "
                  f"{vals.min():12.4g} {vals.max():12.4g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate Monte Carlo parameter input sets"
    )
    parser.add_argument("--contaminant", type=str, default=None)
    parser.add_argument("--media", type=str, default=None)
    parser.add_argument("--n-sets", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=str, default=None)
    parser.add_argument("--contam-txt", action="store_true",
                        help="Generate individual contam.txt files")
    parser.add_argument("--summary", type=str, default=None,
                        help="Print summary of an existing MC CSV file")

    args = parser.parse_args()

    if args.summary:
        print_summary(args.summary)
    elif args.contam_txt:
        if not args.contaminant or not args.media:
            parser.error("--contam-txt requires --contaminant and --media")
        generate_contam_txt_set(
            args.contaminant, args.media, args.n_sets, args.seed,
            args.output_dir
        )
    else:
        generate_mc_csv(
            args.contaminant, args.media, args.n_sets, args.seed,
            args.output_dir
        )
