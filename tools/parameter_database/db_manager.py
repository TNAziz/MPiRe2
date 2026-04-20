"""
Parameter Database Manager

CRUD operations on the MPiRe2 parameter database CSV, with export,
gap analysis, and validation capabilities.

Usage:
    from tools.parameter_database.db_manager import ParameterDB
    db = ParameterDB()
    db.gap_report()
    db.export_contam_txt('Copper', 'Base', 'data/inputs/contam.txt')
"""
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_CSV = ROOT_DIR / "data" / "parameters" / "parameter_database.csv"
SCHEMA_PATH = ROOT_DIR / "data" / "parameters" / "schema.json"

VALID_DISTRIBUTIONS = {"uniform", "normal", "lognormal", "gamma", "weibull"}

# Parameters expected by core/transport.py contam.txt format (9 lines):
# halfbio, Kd, alfak, cBack, skBack, H'_c, (kL/kG), K_Lgsur, Kvol
CONTAM_TXT_PARAMS = ["halfbio", "Kd", "alfak", "cBack", "skBack"]


class ParameterDB:
    """Manages the MPiRe2 parameter database CSV."""

    def __init__(self, csv_path=None):
        self.csv_path = Path(csv_path) if csv_path else DEFAULT_CSV
        self.df = pd.read_csv(self.csv_path)
        # Ensure string columns are object dtype (not float64 when all-NaN)
        str_cols = [
            "distribution", "references", "ref_type", "doi_list",
            "estimation_method", "estimation_tool", "review_status", "notes",
        ]
        for col in str_cols:
            if col in self.df.columns:
                self.df[col] = self.df[col].astype(object)
        self._load_schema()

    def _load_schema(self):
        if SCHEMA_PATH.exists():
            with open(SCHEMA_PATH) as f:
                self.schema = json.load(f)
            self.valid_contaminants = set(self.schema["properties"]["contaminant"]["enum"])
            self.valid_media = set(self.schema["properties"]["media"]["enum"])
            self.valid_parameters = set(self.schema["properties"]["parameter"]["enum"])
        else:
            self.schema = None
            self.valid_contaminants = set(self.df["contaminant"].unique())
            self.valid_media = set(self.df["media"].unique())
            self.valid_parameters = set(self.df["parameter"].unique())

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------
    def get(self, contaminant, media, parameter):
        """Get a single entry as a dict, or None if not found."""
        mask = (
            (self.df["contaminant"] == contaminant)
            & (self.df["media"] == media)
            & (self.df["parameter"] == parameter)
        )
        rows = self.df[mask]
        if len(rows) == 0:
            return None
        return rows.iloc[0].to_dict()

    def list_entries(self, contaminant=None, media=None, parameter=None):
        """Filter entries by any combination of contaminant/media/parameter."""
        mask = pd.Series(True, index=self.df.index)
        if contaminant:
            mask &= self.df["contaminant"] == contaminant
        if media:
            mask &= self.df["media"] == media
        if parameter:
            mask &= self.df["parameter"] == parameter
        return self.df[mask].copy()

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def update_entry(self, contaminant, media, parameter, **kwargs):
        """Update fields for an existing entry. Automatically sets date_modified."""
        mask = (
            (self.df["contaminant"] == contaminant)
            & (self.df["media"] == media)
            & (self.df["parameter"] == parameter)
        )
        if mask.sum() == 0:
            raise KeyError(f"No entry for {contaminant}/{media}/{parameter}")

        kwargs["date_modified"] = date.today().isoformat()
        for key, value in kwargs.items():
            if key not in self.df.columns:
                raise ValueError(f"Unknown column: {key}")
            self.df.loc[mask, key] = value

    def add_entry(self, contaminant, media, parameter, units, avg, **kwargs):
        """Add a new entry. Raises if entry already exists."""
        if self.get(contaminant, media, parameter) is not None:
            raise ValueError(f"Entry already exists: {contaminant}/{media}/{parameter}")

        row = {
            "contaminant": contaminant,
            "media": media,
            "parameter": parameter,
            "units": units,
            "avg": avg,
            "date_added": date.today().isoformat(),
            "date_modified": date.today().isoformat(),
            "review_status": "draft",
        }
        row.update(kwargs)
        self.df = pd.concat([self.df, pd.DataFrame([row])], ignore_index=True)

    def save(self, path=None):
        """Write current state to CSV."""
        out = Path(path) if path else self.csv_path
        self.df.to_csv(out, index=False)
        print(f"Saved {len(self.df)} entries to {out}")

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def validate(self):
        """Run validation checks against the schema. Returns list of issues."""
        issues = []

        # Check required columns
        required = ["contaminant", "media", "parameter", "units", "avg", "review_status"]
        for col in required:
            n_missing = self.df[col].isna().sum()
            if n_missing > 0:
                issues.append(f"Required column '{col}' has {n_missing} missing values")

        # Check enum values
        bad_contam = set(self.df["contaminant"].dropna()) - self.valid_contaminants
        if bad_contam:
            issues.append(f"Invalid contaminants: {bad_contam}")

        bad_media = set(self.df["media"].dropna()) - self.valid_media
        if bad_media:
            issues.append(f"Invalid media: {bad_media}")

        bad_param = set(self.df["parameter"].dropna()) - self.valid_parameters
        if bad_param:
            issues.append(f"Invalid parameters: {bad_param}")

        bad_dist = set(self.df["distribution"].dropna()) - VALID_DISTRIBUTIONS
        if bad_dist:
            issues.append(f"Invalid distributions: {bad_dist}")

        # Check distribution parameters consistency
        has_dist = self.df["distribution"].notna()
        missing_p1 = has_dist & self.df["param1"].isna()
        missing_p2 = has_dist & self.df["param2"].isna()
        if missing_p1.sum() > 0:
            issues.append(f"{missing_p1.sum()} entries have distribution but missing param1")
        if missing_p2.sum() > 0:
            issues.append(f"{missing_p2.sum()} entries have distribution but missing param2")

        # Check physical bounds
        neg_avg = (self.df["avg"] < 0).sum()
        if neg_avg > 0:
            issues.append(f"{neg_avg} entries have negative avg values")

        # Check reliability scores in range
        rs = self.df["reliability_score"].dropna()
        bad_rs = ((rs < 1) | (rs > 5)).sum()
        if bad_rs > 0:
            issues.append(f"{bad_rs} entries have reliability_score outside [1,5]")

        if not issues:
            print("Validation passed: no issues found.")
        else:
            print(f"Validation found {len(issues)} issue(s):")
            for i, issue in enumerate(issues, 1):
                print(f"  {i}. {issue}")

        return issues

    # ------------------------------------------------------------------
    # Gap analysis
    # ------------------------------------------------------------------
    def gap_report(self):
        """Print a summary of data quality gaps."""
        n = len(self.df)
        print("=" * 70)
        print("PARAMETER DATABASE GAP REPORT")
        print("=" * 70)
        print(f"Total entries: {n}")
        print()

        # Distribution coverage
        no_dist = self.df["distribution"].isna().sum()
        print(f"Entries WITHOUT distribution: {no_dist}/{n} ({100*no_dist/n:.0f}%)")

        has_dist = n - no_dist
        print(f"Entries WITH distribution:    {has_dist}/{n} ({100*has_dist/n:.0f}%)")
        print()

        # By parameter
        print("Missing distributions by parameter:")
        for param in sorted(self.valid_parameters):
            subset = self.df[self.df["parameter"] == param]
            missing = subset["distribution"].isna().sum()
            total = len(subset)
            print(f"  {param:10s}: {missing:3d}/{total:3d} missing ({100*missing/max(total,1):.0f}%)")
        print()

        # Reliability scores
        print("Reliability score distribution:")
        rs = self.df["reliability_score"]
        for score in [1, 2, 3, 4, 5]:
            count = (rs == score).sum()
            print(f"  Score {score}: {count:3d} ({100*count/n:.0f}%)")
        print(f"  Missing: {rs.isna().sum():3d} ({100*rs.isna().sum()/n:.0f}%)")
        print()

        # Review status
        print("Review status:")
        for status in ["original", "draft", "reviewed", "accepted"]:
            count = (self.df["review_status"] == status).sum()
            print(f"  {status:10s}: {count:3d}")
        print()

        # Entries needing work (no distribution + high-impact parameters)
        priority_params = ["Kd", "halfbio", "Kvol", "alfak", "Dm"]
        priority_gaps = self.df[
            (self.df["parameter"].isin(priority_params))
            & (self.df["distribution"].isna())
        ]
        print(f"Priority gaps (Kd/halfbio/Kvol/alfak/Dm without distribution): {len(priority_gaps)}")

        return {
            "total": n,
            "no_distribution": no_dist,
            "priority_gaps": len(priority_gaps),
        }

    def coverage_matrix(self):
        """
        Return a DataFrame showing distribution coverage per contaminant x media.
        Values = fraction of parameters with a distribution assigned.
        """
        rows = []
        for contam in sorted(self.valid_contaminants):
            row = {"contaminant": contam}
            for media in sorted(self.valid_media):
                subset = self.df[
                    (self.df["contaminant"] == contam) & (self.df["media"] == media)
                ]
                if len(subset) == 0:
                    row[media] = np.nan
                else:
                    row[media] = subset["distribution"].notna().mean()
            rows.append(row)

        return pd.DataFrame(rows).set_index("contaminant")

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def export_contam_txt(self, contaminant, media, output_path):
        """
        Export parameters to contam.txt format expected by core/transport.py.

        Format (9 lines, database units -- transport.py converts internally):
            [0] halfbio (d)      - biodegradation half-life
            [1] Kd (L/kg)        - sorption partition coefficient
            [2] alfak (1/s)      - kinetic sorption rate
            [3] cBack (mg/L)     - dissolved background concentration
            [4] skBack (mg/kg)   - sorbed background concentration
            [5] H'_c (-)         - unused, set to 0
            [6] kL/kG (-)        - unused, set to 0
            [7] K_Lgsur (-)      - unused, set to 0
            [8] Kvol (1/d)       - volatilization rate

        Note: Kvol is stored in 1/d in the database and written here in 1/d.
        core/transport.py converts to 1/s internally (divides by 86400).
        """
        values = {}
        for param in CONTAM_TXT_PARAMS + ["Kvol"]:
            entry = self.get(contaminant, media, param)
            if entry is None:
                raise ValueError(f"Missing {param} for {contaminant}/{media}")
            values[param] = entry["avg"]

        lines = [
            str(values["halfbio"]),
            str(values["Kd"]),
            str(values["alfak"]),
            str(values["cBack"]),
            str(values["skBack"]),
            "0",  # H'_c
            "0",  # kL/kG
            "0",  # K_Lgsur
            str(values["Kvol"]),
        ]

        output_path = Path(output_path)
        output_path.write_text("\n".join(lines) + "\n")
        print(f"Wrote contam.txt for {contaminant}/{media} to {output_path}")

    def export_excel(self, output_path):
        """Export current database back to Excel for backward compatibility."""
        self.df.to_excel(output_path, index=False, sheet_name="Parameter Summary")
        print(f"Exported {len(self.df)} entries to {output_path}")


if __name__ == "__main__":
    db = ParameterDB()
    db.validate()
    print()
    db.gap_report()
    print()
    print("Coverage matrix (fraction of parameters with distributions):")
    print(db.coverage_matrix().to_string(float_format="{:.0%}".format))
