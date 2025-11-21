#!/usr/bin/env python3
"""
Debug script to examine skp values during extreme Kd simulation
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
from parameter_extractor import ParameterExtractor
from project_paths import input_path, output_path, ensure_directories
import subprocess
import sys

# Setup
ensure_directories()
extractor = ParameterExtractor()

# Create input file for extreme Kd case
print("="*80)
print("DEBUGGING skp VALUES - GAC + Benzo[a]pyrene")
print("="*80)
result = extractor.create_contam_file('GAC', 'Benzo[a]pyrene')
print(f"\nKd = {result['Kd']:,.0f} L/kg")
print(f"fe1 = {result['fe1']}")

# Run hydraulics
print("\nRunning hydraulics...")
subprocess.run([sys.executable, 'hydraulics.py'],
               capture_output=True, check=True)

# Import transport after setting up inputs
print("Running transport with debug output...")

# Modify transport.py temporarily to add debug output
import transport

# Check what skp values are at the end
print("\n" + "="*80)
print("POST-SIMULATION ANALYSIS:")
print("="*80)

# Try to read skp from the transport module if it's a global
# Or we can modify transport.py to save skp values
# For now, let's add some debug print statements to transport.py

print("""
To debug this properly, we need to add print statements to transport.py
to examine skp values during the simulation.

Key questions:
1. What are the skp values during the simulation?
2. Are they being calculated correctly with the new equilibrium formula?
3. What is np.sum(skp) at the end?
4. What is the calculated mass_stored_filter_soil?

Let me modify transport.py to add debug output...
""")
