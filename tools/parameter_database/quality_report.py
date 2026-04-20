"""
Parameter Database Quality Report

Generates visual and text reports on data quality, gaps, and coverage.

Usage:
    python -m tools.parameter_database.quality_report
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from tools.parameter_database.db_manager import ParameterDB

FIGURES_DIR = Path(__file__).resolve().parent.parent.parent / "figures"


def generate_coverage_heatmap(db, output_path=None):
    """Create a heatmap showing distribution coverage by contaminant x media."""
    matrix = db.coverage_matrix()

    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(matrix.values, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")

    ax.set_xticks(range(len(matrix.columns)))
    ax.set_xticklabels(matrix.columns, rotation=45, ha="right", fontsize=9)
    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index, fontsize=9)

    # Annotate cells
    for i in range(len(matrix.index)):
        for j in range(len(matrix.columns)):
            val = matrix.values[i, j]
            if not np.isnan(val):
                color = "white" if val < 0.4 else "black"
                ax.text(j, i, f"{val:.0%}", ha="center", va="center",
                        fontsize=8, color=color)

    ax.set_title("Distribution Coverage: Contaminant x Media\n"
                 "(fraction of parameters with assigned distribution)",
                 fontsize=12, fontweight="bold")
    plt.colorbar(im, ax=ax, label="Coverage", shrink=0.8)
    plt.tight_layout()

    if output_path is None:
        output_path = FIGURES_DIR / "parameter_coverage_heatmap.png"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    print(f"Saved coverage heatmap to {output_path}")
    plt.close()


def generate_gap_matrix(db, output_path=None):
    """Create a heatmap showing missing distributions by parameter x contaminant."""
    params = sorted(db.valid_parameters)
    contams = sorted(db.valid_contaminants)

    matrix = np.zeros((len(contams), len(params)))
    for i, contam in enumerate(contams):
        for j, param in enumerate(params):
            subset = db.df[
                (db.df["contaminant"] == contam) & (db.df["parameter"] == param)
            ]
            if len(subset) == 0:
                matrix[i, j] = np.nan
            else:
                matrix[i, j] = subset["distribution"].isna().mean()

    fig, ax = plt.subplots(figsize=(12, 8))
    im = ax.imshow(matrix, cmap="RdYlGn_r", vmin=0, vmax=1, aspect="auto")

    ax.set_xticks(range(len(params)))
    ax.set_xticklabels(params, rotation=45, ha="right", fontsize=9)
    ax.set_yticks(range(len(contams)))
    ax.set_yticklabels(contams, fontsize=9)

    for i in range(len(contams)):
        for j in range(len(params)):
            val = matrix[i, j]
            if not np.isnan(val):
                color = "white" if val > 0.6 else "black"
                label = "ALL" if val == 1.0 else ("OK" if val == 0.0 else f"{val:.0%}")
                ax.text(j, i, label, ha="center", va="center", fontsize=7, color=color)

    ax.set_title("Missing Distributions: Contaminant x Parameter\n"
                 "(red = all media missing, green = all media have distributions)",
                 fontsize=12, fontweight="bold")
    plt.colorbar(im, ax=ax, label="Fraction missing", shrink=0.8)
    plt.tight_layout()

    if output_path is None:
        output_path = FIGURES_DIR / "parameter_gap_matrix.png"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    print(f"Saved gap matrix to {output_path}")
    plt.close()


def generate_reliability_chart(db, output_path=None):
    """Bar chart of reliability score distribution."""
    fig, ax = plt.subplots(figsize=(8, 5))

    rs = db.df["reliability_score"]
    counts = []
    labels = []
    colors_map = {1: "#2ecc71", 2: "#27ae60", 3: "#f39c12", 4: "#e67e22", 5: "#e74c3c"}

    for score in [1, 2, 3, 4, 5]:
        counts.append((rs == score).sum())
        labels.append(f"Score {score}")
    counts.append(rs.isna().sum())
    labels.append("Missing")

    colors = [colors_map.get(i, "#95a5a6") for i in [1, 2, 3, 4, 5]] + ["#bdc3c7"]
    bars = ax.bar(labels, counts, color=colors, edgecolor="white", linewidth=0.5)

    for bar, count in zip(bars, counts):
        if count > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 5,
                    str(count), ha="center", va="bottom", fontsize=10)

    score_labels = {
        1: "Direct measurement",
        2: "Analogous measurement",
        3: "Literature synthesis",
        4: "Model estimation",
        5: "Expert judgment",
    }
    legend_text = "\n".join(f"  {k}: {v}" for k, v in score_labels.items())
    ax.text(0.98, 0.95, legend_text, transform=ax.transAxes, fontsize=8,
            verticalalignment="top", horizontalalignment="right",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.5))

    ax.set_ylabel("Number of entries")
    ax.set_title("Reliability Score Distribution", fontsize=12, fontweight="bold")
    plt.tight_layout()

    if output_path is None:
        output_path = FIGURES_DIR / "parameter_reliability_scores.png"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    print(f"Saved reliability chart to {output_path}")
    plt.close()


def generate_full_report(db=None):
    """Generate all quality report outputs."""
    if db is None:
        db = ParameterDB()

    print("=" * 70)
    print("PARAMETER DATABASE QUALITY REPORT")
    print("=" * 70)
    print()

    # Text report
    db.validate()
    print()
    stats = db.gap_report()

    # Figures
    print()
    print("Generating figures...")
    generate_coverage_heatmap(db)
    generate_gap_matrix(db)
    generate_reliability_chart(db)
    print()
    print("Report complete.")

    return stats


if __name__ == "__main__":
    generate_full_report()
