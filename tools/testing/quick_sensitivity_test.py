#!/usr/bin/env python3
"""
Quick sensitivity test to verify fixes across different Kd ranges
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import subprocess
import sys
from parameter_extractor import ParameterExtractor

extractor = ParameterExtractor()

# Test scenarios spanning different Kd ranges
test_scenarios = [
    ('Zeolite', 'Benzo[a]pyrene'),   # Low Kd ~ 68 L/kg
    ('Wood Chip', 'Bifenthrin'),      # Medium Kd ~ 7,000 L/kg
    ('GAC', 'DEHP'),                  # High Kd ~ 1,200 L/kg
    ('Biochar', 'Pyrene'),            # Very high Kd ~ 161,000 L/kg
    ('GAC', 'Benzo[a]pyrene'),        # Extreme Kd ~ 13 million L/kg
]

print("="*80)
print("QUICK SENSITIVITY TEST - Post-Fix")
print("="*80)

for media, contaminant in test_scenarios:
    print(f"\nTesting: {media} + {contaminant}")
    result = extractor.create_contam_file(media, contaminant)
    print(f"  Kd = {result['Kd']:,.0f} L/kg")

    # Run simulation
    subprocess.run([sys.executable, 'hydraulics.py'], capture_output=True)
    output = subprocess.run([sys.executable, 'transport.py'], capture_output=True, text=True)

    # Parse mass balance error
    for line in output.stdout.split('\n'):
        if 'Relative Error:' in line:
            error = line.split(':')[1].strip().split('%')[0]
            print(f"  Mass balance error: {error}%")
            break

print("\n" + "="*80)
print("Test complete")
