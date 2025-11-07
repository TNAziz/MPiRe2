#!/usr/bin/env python3
"""
Trace the indexing logic to find the bug
"""

# Simulate the initialization and first few iterations
cp = [0.0]  # Initial pond concentration
cS = [0.0]  # Initial SZ concentration

print("Initial state:")
print(f"  cp = {cp} (length {len(cp)})")
print(f"  cS = {cS} (length {len(cS)})")

for t in range(3):
    print(f"\n--- Iteration t={t} ---")
    print(f"BEFORE calculations:")
    print(f"  cp has length {len(cp)}, cp[{t}] = {cp[t]}")
    print(f"  cS has length {len(cS)}, cS[{t}] = {cS[t]}")

    # Simulate pond calculation
    concpond = t + 0.5  # Just a dummy value
    cp.append(concpond)
    print(f"\nAFTER pond calc and append:")
    print(f"  cp = {cp} (length {len(cp)})")
    print(f"  Now cp[{t}] = {cp[t]} (used for mass OUT accounting)")
    print(f"  And cp[{t+1}] = {cp[t+1]} (the new value just calculated)")

    # This is where mass balance is accumulated
    print(f"\nMass balance uses:")
    print(f"  Qover[{t}] * cp[{t}] = Qover[{t}] * {cp[t]}")

    # This is where filter BC is set
    print(f"\nFilter boundary uses:")
    print(f"  c_top_current = cp[{t}] = {cp[t]}")
    print(f"  c_top_future = cp[{t+1}] = {cp[t+1]}")

    # Simulate SZ calculation
    next_cS = t + 0.7
    cS.append(next_cS)
    print(f"\nAFTER SZ calc and append:")
    print(f"  cS = {cS} (length {len(cS)})")

    # Check what happens with pipe discharge mass balance
    print(f"\nPipe mass OUT uses:")
    print(f"  Qpipe[{t}] * cS[{t}] = Qpipe[{t}] * {cS[t]}")
    print(f"  But cS[{t}] is the concentration from PREVIOUS iteration!")
    print(f"  The concentration during time step t is actually cS[{t+1}] = {cS[t+1]}!")

print("\n" + "="*60)
print("POTENTIAL BUG IDENTIFIED:")
print("="*60)
print("Mass OUT via pipe is calculated using cS[t] (old value)")
print("But the pipe discharge during time step t should use")
print("the concentration that exists DURING that time step!")
print("\nFor Crank-Nicolson, should we use average of cS[t] and cS[t+1]?")
