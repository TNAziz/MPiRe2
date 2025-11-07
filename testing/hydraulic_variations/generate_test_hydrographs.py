#!/usr/bin/env python3
"""
Generate synthetic hydrographs for hydraulic variation testing

Creates four test scenarios:
1. Wet (high flow) - Large storm with sustained ponding
2. Dry (low flow) - Small storm with minimal ponding
3. Intermediate - Moderate storm with cycling ponding
4. Extreme variable - Rapid fluctuations to stress-test regime transitions
"""

import sys
from pathlib import Path
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from project_paths import input_path, output_path

def generate_wet_hydrograph(duration_hours=10, dt_seconds=30):
    """
    Generate high-flow scenario with sustained ponding

    Characteristics:
    - Peak flow > 0.01 m³/s
    - Long duration storm
    - Slow recession
    """
    n_steps = int(duration_hours * 3600 / dt_seconds)
    time = np.linspace(0, duration_hours, n_steps)

    # Large storm: rapid rise, sustained peak, slow recession
    peak_flow = 0.015  # m³/s (high)
    rise_time = 1.0    # hours
    peak_duration = 3.0  # hours
    fall_time = 4.0    # hours

    flow = np.zeros(n_steps)

    for i, t in enumerate(time):
        if t < rise_time:
            # Rising limb (exponential rise)
            flow[i] = peak_flow * (1 - np.exp(-3 * t / rise_time))
        elif t < rise_time + peak_duration:
            # Sustained peak with small variations
            noise = 0.1 * peak_flow * np.sin(2 * np.pi * (t - rise_time) / 0.5)
            flow[i] = peak_flow + noise
        else:
            # Recession (exponential decay)
            t_recession = t - (rise_time + peak_duration)
            flow[i] = peak_flow * np.exp(-t_recession / fall_time)

    # Add baseflow
    baseflow = 0.0001  # m³/s
    flow += baseflow

    return flow

def generate_dry_hydrograph(duration_hours=10, dt_seconds=30):
    """
    Generate low-flow scenario with minimal ponding

    Characteristics:
    - Peak flow < 0.005 m³/s
    - Short duration
    - Frequent near-zero flow
    """
    n_steps = int(duration_hours * 3600 / dt_seconds)
    time = np.linspace(0, duration_hours, n_steps)

    # Small storm: quick rise and fall
    peak_flow = 0.004  # m³/s (low)
    rise_time = 0.5    # hours
    fall_time = 2.0    # hours

    flow = np.zeros(n_steps)

    for i, t in enumerate(time):
        if t < rise_time:
            # Rapid rise
            flow[i] = peak_flow * (t / rise_time)**2
        elif t < rise_time + fall_time:
            # Rapid recession
            t_recession = t - rise_time
            flow[i] = peak_flow * np.exp(-2 * t_recession / fall_time)
        else:
            # Baseflow only
            flow[i] = 0.00005

    # Add minimal baseflow
    baseflow = 0.00005  # m³/s (very low)
    flow += baseflow

    return flow

def generate_intermediate_hydrograph(duration_hours=10, dt_seconds=30):
    """
    Generate intermediate-flow scenario with cycling ponding

    Characteristics:
    - Peak flow ≈ 0.007 m³/s
    - Multiple smaller peaks
    - Cycling between ponding and no-ponding
    """
    n_steps = int(duration_hours * 3600 / dt_seconds)
    time = np.linspace(0, duration_hours, n_steps)

    # Multiple pulses of varying intensity
    flow = np.zeros(n_steps)
    baseflow = 0.0001  # m³/s

    # Primary storm
    peak1_time = 2.0
    peak1_flow = 0.008
    for i, t in enumerate(time):
        if 1.0 < t < 4.0:
            # Primary pulse
            t_rel = (t - peak1_time)
            flow[i] += peak1_flow * np.exp(-t_rel**2 / 0.5)

    # Secondary storm
    peak2_time = 6.0
    peak2_flow = 0.006
    for i, t in enumerate(time):
        if 5.0 < t < 8.0:
            # Secondary pulse
            t_rel = (t - peak2_time)
            flow[i] += peak2_flow * np.exp(-t_rel**2 / 0.3)

    # Add baseflow
    flow += baseflow

    return flow

def generate_extreme_variable_hydrograph(duration_hours=10, dt_seconds=30):
    """
    Generate highly variable flow to stress-test regime transitions

    Characteristics:
    - Rapid fluctuations
    - Frequent ponding/draining cycles
    - Tests numerical stability at transitions
    """
    n_steps = int(duration_hours * 3600 / dt_seconds)
    time = np.linspace(0, duration_hours, n_steps)

    # Base oscillation
    flow = 0.005 + 0.004 * np.sin(2 * np.pi * time / 1.0)  # 1-hour period

    # Add higher frequency variations
    flow += 0.002 * np.sin(2 * np.pi * time / 0.25)  # 15-min period

    # Add random noise
    np.random.seed(42)  # Reproducibility
    flow += 0.001 * np.random.randn(n_steps)

    # Ensure non-negative
    flow = np.maximum(flow, 0.0001)

    # Add occasional spikes
    spike_times = [2.5, 5.0, 7.5]
    for spike_t in spike_times:
        mask = (np.abs(time - spike_t) < 0.2)
        flow[mask] += 0.008 * np.exp(-((time[mask] - spike_t) / 0.1)**2)

    return flow

def resample_to_match_original(flow, original_length=1203):
    """
    Resample generated hydrograph to match original data length

    The original hydrograph has 1203 points with dt=30s
    """
    if len(flow) == original_length:
        return flow

    # Linear interpolation to match length
    x_original = np.linspace(0, 1, len(flow))
    x_resampled = np.linspace(0, 1, original_length)
    flow_resampled = np.interp(x_resampled, x_original, flow)

    return flow_resampled

def save_hydrograph(flow, filename, description):
    """Save hydrograph to file with statistics"""
    filepath = Path(__file__).parent / 'hydrographs' / filename
    np.savetxt(filepath, flow, fmt='%.10f')

    print(f"\n{description}")
    print(f"  Saved to: {filename}")
    print(f"  Length: {len(flow)} points")
    print(f"  Duration: {len(flow) * 30 / 3600:.2f} hours (dt=30s)")
    print(f"  Peak flow: {np.max(flow):.6f} m³/s")
    print(f"  Mean flow: {np.mean(flow):.6f} m³/s")
    print(f"  Min flow: {np.min(flow):.6f} m³/s")
    print(f"  Total volume: {np.sum(flow) * 30:.4f} m³")

def main():
    print("="*70)
    print("GENERATING SYNTHETIC HYDROGRAPHS FOR HYDRAULIC VARIATION TESTING")
    print("="*70)

    # Read original hydrograph to get length
    original = np.loadtxt(input_path('hydrograph_resampled.txt'))
    target_length = len(original)
    print(f"\nTarget length (to match original): {target_length} points")
    print(f"Duration: {target_length * 30 / 3600:.2f} hours")

    # Generate scenarios
    print("\n" + "="*70)
    print("SCENARIO 1: WET CONDITIONS (High Flow)")
    print("="*70)
    wet = generate_wet_hydrograph()
    wet_resampled = resample_to_match_original(wet, target_length)
    save_hydrograph(wet_resampled, 'wet_high_flow.txt',
                   'High-flow scenario: Large storm with sustained ponding')

    print("\n" + "="*70)
    print("SCENARIO 2: DRY CONDITIONS (Low Flow)")
    print("="*70)
    dry = generate_dry_hydrograph()
    dry_resampled = resample_to_match_original(dry, target_length)
    save_hydrograph(dry_resampled, 'dry_low_flow.txt',
                   'Low-flow scenario: Small storm with minimal ponding')

    print("\n" + "="*70)
    print("SCENARIO 3: INTERMEDIATE CONDITIONS")
    print("="*70)
    intermediate = generate_intermediate_hydrograph()
    intermediate_resampled = resample_to_match_original(intermediate, target_length)
    save_hydrograph(intermediate_resampled, 'intermediate.txt',
                   'Intermediate scenario: Multiple pulses with cycling ponding')

    print("\n" + "="*70)
    print("SCENARIO 4: EXTREME VARIABILITY")
    print("="*70)
    extreme = generate_extreme_variable_hydrograph()
    extreme_resampled = resample_to_match_original(extreme, target_length)
    save_hydrograph(extreme_resampled, 'extreme_variable.txt',
                   'Extreme variability: Rapid fluctuations to stress transitions')

    print("\n" + "="*70)
    print("GENERATION COMPLETE")
    print("="*70)
    print(f"\nAll hydrographs saved to: testing/hydraulic_variations/hydrographs/")
    print(f"\nNext steps:")
    print(f"  1. Copy desired hydrograph to data/inputs/hydrograph_resampled.txt")
    print(f"  2. Run: python hydraulics.py")
    print(f"  3. Run: python transport.py (or tracer variant)")
    print(f"  4. Analyze results")

if __name__ == '__main__':
    main()
