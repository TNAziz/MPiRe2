"""
Utility helpers for resolving project directories in a consistent way.

Keeps all scripts agnostic to the working directory by centralizing the
location of input data, temporary files, and generated outputs.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
INPUT_DIR = DATA_DIR / "inputs"
TMP_DIR = DATA_DIR / "tmp"
OUTPUT_DIR = BASE_DIR / "outputs"
PLOTS_DIR = OUTPUT_DIR / "plots"


def ensure_directories() -> None:
    """Ensure that the key output directories exist before writing files."""
    for directory in (OUTPUT_DIR, PLOTS_DIR, TMP_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def input_path(filename: str) -> Path:
    """Return the path to a file inside data/inputs."""
    return INPUT_DIR / filename


def tmp_path(filename: str) -> Path:
    """Return the path to a file inside data/tmp."""
    return TMP_DIR / filename


def output_path(filename: str) -> Path:
    """Return the path to a file inside outputs."""
    ensure_directories()
    return OUTPUT_DIR / filename


def plot_path(filename: str) -> Path:
    """Return the path to a file inside outputs/plots."""
    ensure_directories()
    return PLOTS_DIR / filename
