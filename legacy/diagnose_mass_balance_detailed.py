#!/usr/bin/env python3
"""
Detailed Mass Balance Diagnostic Tool

This script adds comprehensive mass tracking to transport.py to identify
where mass balance errors occur. It tracks mass in each compartment at
each time step and generates detailed diagnostic outputs.

Usage:
    python diagnose_mass_balance_detailed.py
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))



import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from project_paths import input_path, output_path, ensure_directories

def thomas_algorithm(a, b, c, d):
    """
    Solves a tridiagonal system of equations Ax = d.
    a, b, c are the diagonals of A.
    """
    n = len(d)
    c_prime = np.zeros(n)
    d_prime = np.zeros(n)
    x = np.zeros(n)

    # Forward elimination
    c_prime[0] = c[0] / b[0]
    d_prime[0] = d[0] / b[0]
    for i in range(1, n):
        m = 1.0 / (b[i] - a[i] * c_prime[i-1])
        c_prime[i] = c[i] * m
        d_prime[i] = (d[i] - a[i] * d_prime[i-1]) * m

    # Backward substitution
    x[n-1] = d_prime[n-1]
    for i in range(n-2, -1, -1):
        x[i] = d_prime[i] - c_prime[i] * x[i+1]

    return x

def transport(i,n,vQpf,vQfs,CUTT,Abott,nf,vS,alfa,dz,fe,Kd,ro):
    Vz = ((n-i)/(n+0.0)*vQpf+(i)/(n+0.0)*vQfs)/(Abott*nf*vS)
    if Vz < CUTT:
        Vz = 0.0
    Dz = alfa*Vz
    R = 1+ro*fe*Kd/nf
    return (Vz, Dz, R)

def run_diagnostic_transport():
    """Run transport model with detailed mass tracking"""

    ensure_directories()

    # Load input files
    INPUT = []
    with input_path('koef.txt').open('r') as thefile1:
        for line in thefile1:
            INPUT.append(float(line))

    GEOM = []
    with input_path('geom.txt').open('r') as thefile2:
        for line in thefile2:
            GEOM.append(float(line))

    design = []
    with input_path('design.txt').open('r') as thefile_design:
        for line in thefile_design:
            design.append(float(line))
    Ap = design[0]

    # Load hydraulic outputs
    Qpf = []
    Qfs = []
    s = []
    hp = []
    hsz = []
    cin = []
    Qpipe = []
    Qin = []
    Qover = []
    Qinfp = []
    Qinfsz = []

    with output_path('OUTPUTC2.txt').open('r') as thefile3:
        rows = thefile3.readlines()[1:]
    for line in rows:
            data = line.split()
            Qin.append(float(data[1]))
            Qover.append(float(data[2]))
            Qpf.append(float(data[3]))
            Qinfp.append(float(data[4]))
            Qfs.append(float(data[5]))
            Qinfsz.append(float(data[8]))
            s.append(float(data[11]))
            hp.append(float(data[10]))
            hsz.append(float(data[12]))
            Qpipe.append(float(data[9]))
    thefile3.close()

    with input_path('Cin.txt').open('r') as thefileCin:
        for line in thefileCin:
            cin.append(float(line))

    contam = []
    with input_path('contam.txt').open('r') as thefileC:
        for line in thefileC:
            contam.append(float(line))

    # Parameters
    HalfBio = contam[0]
    alfa = INPUT[12]
    Kvol = contam[8]
    Kd1 = contam[1]
    ro = INPUT[0]
    fe1 = INPUT[1]
    alfak1 = contam[2]
    cBack = contam[3]
    skBack = contam[4]

    # Geometry
    Abott = GEOM[0]
    foc1 = INPUT[2]
    foc2 = INPUT[3]
    nsz = INPUT[5]
    nf = INPUT[4]
    Df = GEOM[1]
    n = int(GEOM[2])
    dt = GEOM[3]

    Kd2 = Kd1*foc2/foc1
    fe2 = fe1
    alfak2 = alfak1
    dz = Df/n

    CUTT1 = max(Qfs)
    CUTT = 10**((np.log10(CUTT1/Abott))-3) if CUTT1 > 0 else 0

    Bio1 = np.log(2)/(HalfBio*86400) if HalfBio > 0 else 0
    Bio2 = Bio1

    # Initialize state
    cp = [cBack]
    cf = np.full(n, cBack)
    skp = np.full(n, skBack)
    cS = [cBack]
    sKS = [skBack]

    # Diagnostic tracking arrays
    time_steps = []
    mass_pond_dissolved = []
    mass_filter_dissolved = []
    mass_filter_sorbed = []
    mass_sz_dissolved = []
    mass_sz_sorbed = []
    mass_total = []

    cumulative_mass_in = []
    cumulative_mass_out_pipe = []
    cumulative_mass_out_overflow = []
    cumulative_mass_out_infp = []
    cumulative_mass_out_infsz = []
    cumulative_mass_biodegraded = []
    cumulative_mass_volatilized = []

    retardation_factors = []

    # Initialize cumulative trackers
    total_mass_in = 0.0
    total_mass_out_pipe = 0.0
    total_mass_out_overflow = 0.0
    total_mass_out_infp = 0.0
    total_mass_out_infsz = 0.0
    total_mass_biodegraded = 0.0
    total_mass_volatilized = 0.0

    # Calculate initial mass
    mass_initial_pond = cBack * (hp[0] * Ap) * 1000.0
    s_initial = s[0]
    mass_initial_filter_water = cBack * (s_initial * nf * Df * Abott) * 1000.0
    mass_initial_filter_soil = skBack * (ro * 1000.0) * (Df * Abott)
    mass_initial_sz_water = cBack * (nsz * hsz[0] * Abott) * 1000.0
    mass_initial_sz_soil = skBack * (ro * 1000.0) * (hsz[0] * Abott)
    total_initial_mass = (mass_initial_pond + mass_initial_filter_water +
                         mass_initial_filter_soil + mass_initial_sz_water +
                         mass_initial_sz_soil)

    print(f"="*70)
    print(f"DETAILED MASS BALANCE DIAGNOSTIC")
    print(f"="*70)
    print(f"\nParameters:")
    print(f"  Kd = {Kd1:.4f} L/kg")
    print(f"  HalfBio = {HalfBio:.2f} hours")
    print(f"  Kvol = {Kvol:.2e} m/s")
    print(f"  Retardation R = 1 + {ro:.3f} * {fe1:.3f} * {Kd1:.3f} / {nf:.3f}")
    R_calc = 1 + ro*fe1*Kd1/nf
    print(f"               = {R_calc:.2f}")
    print(f"\nInitial Mass: {total_initial_mass:.2f} mg")
    print(f"  - Pond dissolved: {mass_initial_pond:.2f} mg")
    print(f"  - Filter dissolved: {mass_initial_filter_water:.2f} mg")
    print(f"  - Filter sorbed: {mass_initial_filter_soil:.2f} mg")
    print(f"  - SZ dissolved: {mass_initial_sz_water:.2f} mg")
    print(f"  - SZ sorbed: {mass_initial_sz_soil:.2f} mg")
    print(f"\nStarting time-stepping loop...")
    print(f"  Total time steps: {len(Qfs)-1}")
    print(f"  Time step dt: {dt} seconds")
    print()

    vreme = 0.0

    # Time-stepping loop
    for t in range(len(Qfs)-1):
        # Store old cf for comparison
        cf_old = cf.copy()

        # Pond concentration
        V_pond = hp[t] * Ap
        Q_out = Qpf[t] + Qover[t]
        min_volume = 2.0 * Q_out * dt

        if hp[t] > 0 and V_pond > min_volume:
            concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap)-(Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap)-cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt+cp[t])
        else:
            concpond = cin[t]

        # Track volatilization
        if Kvol>0.0 and hp[t] > 0:
            mass_pond_before_vol = concpond * hp[t] * Ap * 1000.0
            if cin[t]>0.0:
                vreme = vreme+dt
            else:
                vreme = 0.0
            concpond=concpond*np.exp(-Kvol*vreme)
            mass_pond_after_vol = concpond * hp[t] * Ap * 1000.0
            mass_volatilized_this_step = mass_pond_before_vol - mass_pond_after_vol
            total_mass_volatilized += mass_volatilized_this_step

        if concpond <= 0.0:
            concpond = np.float64(0.0)
        cp.append(concpond)

        # Mass fluxes
        mass_in_this_step = Qin[t] * cin[t] * dt * 1000.0
        mass_out_pipe_this_step = Qpipe[t] * cS[t] * dt * 1000.0
        mass_out_overflow_this_step = Qover[t] * cp[t] * dt * 1000.0
        mass_out_infp_this_step = Qinfp[t] * cp[t] * dt * 1000.0
        mass_out_infsz_this_step = Qinfsz[t] * cS[t] * dt * 1000.0

        total_mass_in += mass_in_this_step
        total_mass_out_pipe += mass_out_pipe_this_step
        total_mass_out_overflow += mass_out_overflow_this_step
        total_mass_out_infp += mass_out_infp_this_step
        total_mass_out_infsz += mass_out_infsz_this_step

        # Biodegradation in filter
        mass_biodegraded_filter_this_step = 0.0
        for i in range(n):
            Bio = Bio1 if i <= 1 else Bio2
            mass_lost_in_cell = Bio * cf[i] * dt * (s[t] * nf * dz * Abott) * 1000.0
            mass_biodegraded_filter_this_step += mass_lost_in_cell
            total_mass_biodegraded += mass_lost_in_cell

        # Biodegradation in SZ
        mass_biodegraded_sz_this_step = 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0
        total_mass_biodegraded += mass_biodegraded_sz_this_step

        # Filter calculations (Crank-Nicolson)
        a = np.zeros(n)
        b = np.zeros(n)
        c_vec = np.zeros(n)
        d = np.zeros(n)
        sk = np.zeros(n)

        for i in range(n):
            if i > 1:
                Kd, Bio, fe, alfak = Kd2, Bio2, fe2, alfak2
            else:
                Kd, Bio, fe, alfak = Kd1, Bio1, fe1, alfak1

            (Vz, Dz, R) = transport(i, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, fe, Kd, ro)

            alpha_cn = Dz * dt / (2 * dz**2)
            beta_cn = Vz * dt / (4 * dz)

            a[i] = -alpha_cn - beta_cn
            b[i] = 1 + 2 * alpha_cn
            c_vec[i] = -alpha_cn + beta_cn

            c_prev_i_minus_1 = cf[i-1] if i > 0 else cp[t]
            c_prev_i_plus_1 = cf[i+1] if i < n-1 else cf[i]

            d[i] = (alpha_cn + beta_cn) * c_prev_i_minus_1 + \
                   (1 - 2 * alpha_cn) * cf[i] + \
                   (alpha_cn - beta_cn) * c_prev_i_plus_1

            sek_i = (1 - fe) * Kd * cf[i]
            Aprim_i = alfak * ro * (sek_i - skp[i])
            sk[i] = skp[i] + dt * Aprim_i / ro

            A_i = 1 / (s[t] * nf) * Aprim_i
            d[i] -= (A_i / R + Bio * cf[i]) * dt * (1/R)

        d[0] -= a[0] * cp[t+1]
        a[0] = 0
        b[n-1] += c_vec[n-1]
        c_vec[n-1] = 0

        c_new = thomas_algorithm(a, b, c_vec, d)
        c_new[c_new < 0] = 0

        cf = c_new
        skp = sk

        # SZ calculation
        AA = np.float64(cS[t]*(hsz[t]*nsz*Abott+hsz[t]*ro*fe*Kd*Abott))
        BB = np.float64(0.5*(cf[n-1]*Qfs[t]+c_new[n-1]*Qfs[t+1])*dt-0.5*dt*cS[t]*Qpipe[t]-0.5*Bio*cS[t]*hsz[t]*nsz*Abott*dt)
        CC = np.float64(ro*Abott*0.5*(hsz[t]+hsz[t+1])*alfak*((1-fe2)*Kd2*cS[t]-sKS[t])*dt)
        DD = np.float64(hsz[t+1]*nsz*Abott+ro*fe2*Kd2*Abott*hsz[t+1]+0.5*Qpipe[t+1]*dt+0.5*Bio*hsz[t+1]*nsz*Abott*dt)

        next_cS = np.float64((AA+BB-CC)/DD) if DD > 0 else 0.0
        cS.append(max(next_cS, 0.0))

        next_sKS = np.float64(sKS[t]+dt*alfak*((1-fe2)*Kd2*cS[t]-sKS[t]))
        sKS.append(max(next_sKS, 0.0))

        # Calculate current total mass in system
        current_mass_pond = cp[t+1] * hp[t+1] * Ap * 1000.0 if hp[t+1] > 0 else 0.0
        current_mass_filter_dissolved = np.sum(cf) * s[t+1] * nf * dz * Abott * 1000.0
        current_mass_filter_sorbed = np.sum(skp) * ro * 1000.0 * dz * Abott
        current_mass_sz_dissolved = cS[t+1] * nsz * hsz[t+1] * Abott * 1000.0
        current_mass_sz_sorbed = sKS[t+1] * ro * 1000.0 * hsz[t+1] * Abott
        current_total_mass = (current_mass_pond + current_mass_filter_dissolved +
                            current_mass_filter_sorbed + current_mass_sz_dissolved +
                            current_mass_sz_sorbed)

        # Store diagnostic data
        time_steps.append(t * dt)
        mass_pond_dissolved.append(current_mass_pond)
        mass_filter_dissolved.append(current_mass_filter_dissolved)
        mass_filter_sorbed.append(current_mass_filter_sorbed)
        mass_sz_dissolved.append(current_mass_sz_dissolved)
        mass_sz_sorbed.append(current_mass_sz_sorbed)
        mass_total.append(current_total_mass)

        cumulative_mass_in.append(total_initial_mass + total_mass_in)
        cumulative_mass_out_pipe.append(total_mass_out_pipe)
        cumulative_mass_out_overflow.append(total_mass_out_overflow)
        cumulative_mass_out_infp.append(total_mass_out_infp)
        cumulative_mass_out_infsz.append(total_mass_out_infsz)
        cumulative_mass_biodegraded.append(total_mass_biodegraded)
        cumulative_mass_volatilized.append(total_mass_volatilized)

        # Calculate retardation factor for first cell
        (_, _, R) = transport(0, n, Qpf[t], Qfs[t], CUTT, Abott, nf, s[t], alfa, dz, fe1, Kd1, ro)
        retardation_factors.append(R)

        # Print progress
        if (t+1) % 100 == 0 or t == len(Qfs)-2:
            print(f"  Step {t+1}/{len(Qfs)-1}: Total mass = {current_total_mass:.2f} mg")

    # Final mass balance
    total_mass_out = total_mass_out_pipe + total_mass_out_overflow + total_mass_out_infp + total_mass_out_infsz
    final_total_mass_stored = mass_total[-1]
    total_mass_reacted = total_mass_biodegraded + total_mass_volatilized

    mass_balance_error = (total_initial_mass + total_mass_in) - (total_mass_out + final_total_mass_stored + total_mass_reacted)
    total_mass_input = total_initial_mass + total_mass_in
    relative_error_percent = (mass_balance_error / total_mass_input) * 100 if total_mass_input > 0 else 0

    # Print summary
    print(f"\n" + "="*70)
    print(f"FINAL MASS BALANCE")
    print(f"="*70)
    print(f"\nInputs:")
    print(f"  Initial Mass:        {total_initial_mass:12.2f} mg")
    print(f"  Total Mass In:       {total_mass_in:12.2f} mg")
    print(f"  Total Input:         {total_mass_input:12.2f} mg")
    print(f"\nOutputs:")
    print(f"  Mass Out (Pipe):     {total_mass_out_pipe:12.2f} mg ({100*total_mass_out_pipe/total_mass_input:6.2f}%)")
    print(f"  Mass Out (Overflow): {total_mass_out_overflow:12.2f} mg ({100*total_mass_out_overflow/total_mass_input:6.2f}%)")
    print(f"  Mass Out (Pond Inf): {total_mass_out_infp:12.2f} mg ({100*total_mass_out_infp/total_mass_input:6.2f}%)")
    print(f"  Mass Out (SZ Inf):   {total_mass_out_infsz:12.2f} mg ({100*total_mass_out_infsz/total_mass_input:6.2f}%)")
    print(f"  Total Mass Out:      {total_mass_out:12.2f} mg ({100*total_mass_out/total_mass_input:6.2f}%)")
    print(f"\nStorage:")
    print(f"  Pond dissolved:      {mass_pond_dissolved[-1]:12.2f} mg ({100*mass_pond_dissolved[-1]/total_mass_input:6.2f}%)")
    print(f"  Filter dissolved:    {mass_filter_dissolved[-1]:12.2f} mg ({100*mass_filter_dissolved[-1]/total_mass_input:6.2f}%)")
    print(f"  Filter sorbed:       {mass_filter_sorbed[-1]:12.2f} mg ({100*mass_filter_sorbed[-1]/total_mass_input:6.2f}%)")
    print(f"  SZ dissolved:        {mass_sz_dissolved[-1]:12.2f} mg ({100*mass_sz_dissolved[-1]/total_mass_input:6.2f}%)")
    print(f"  SZ sorbed:           {mass_sz_sorbed[-1]:12.2f} mg ({100*mass_sz_sorbed[-1]/total_mass_input:6.2f}%)")
    print(f"  Total Stored:        {final_total_mass_stored:12.2f} mg ({100*final_total_mass_stored/total_mass_input:6.2f}%)")
    print(f"\nRemoval:")
    print(f"  Biodegraded:         {total_mass_biodegraded:12.2f} mg ({100*total_mass_biodegraded/total_mass_input:6.2f}%)")
    print(f"  Volatilized:         {total_mass_volatilized:12.2f} mg ({100*total_mass_volatilized/total_mass_input:6.2f}%)")
    print(f"  Total Reacted:       {total_mass_reacted:12.2f} mg ({100*total_mass_reacted/total_mass_input:6.2f}%)")
    print(f"\nMass Balance:")
    print(f"  Error:               {mass_balance_error:12.2f} mg")
    print(f"  Relative Error:      {relative_error_percent:12.4f} %")
    print(f"\nRetardation Factor R: {np.mean(retardation_factors):.2f} (mean)")
    print(f"="*70)

    # Save diagnostic data
    diagnostic_file = output_path('mass_balance_diagnostic.csv')
    with open(diagnostic_file, 'w') as f:
        f.write("time,mass_pond,mass_filter_dissolved,mass_filter_sorbed,mass_sz_dissolved,mass_sz_sorbed,mass_total,")
        f.write("cumulative_in,cumulative_out_pipe,cumulative_out_overflow,cumulative_out_infp,cumulative_out_infsz,")
        f.write("cumulative_biodegraded,cumulative_volatilized,retardation_factor\n")
        for i in range(len(time_steps)):
            f.write(f"{time_steps[i]:.1f},{mass_pond_dissolved[i]:.6f},{mass_filter_dissolved[i]:.6f},")
            f.write(f"{mass_filter_sorbed[i]:.6f},{mass_sz_dissolved[i]:.6f},{mass_sz_sorbed[i]:.6f},{mass_total[i]:.6f},")
            f.write(f"{cumulative_mass_in[i]:.6f},{cumulative_mass_out_pipe[i]:.6f},{cumulative_mass_out_overflow[i]:.6f},")
            f.write(f"{cumulative_mass_out_infp[i]:.6f},{cumulative_mass_out_infsz[i]:.6f},")
            f.write(f"{cumulative_mass_biodegraded[i]:.6f},{cumulative_mass_volatilized[i]:.6f},{retardation_factors[i]:.4f}\n")

    print(f"\n✓ Diagnostic data saved to: {diagnostic_file}")

    # Create diagnostic plots
    fig, axes = plt.subplots(3, 2, figsize=(16, 12))
    fig.suptitle(f'Mass Balance Diagnostic (Kd={Kd1:.2f} L/kg, HalfBio={HalfBio:.1f} h)',
                 fontsize=14, fontweight='bold')

    # Plot 1: Mass in each compartment
    ax1 = axes[0, 0]
    ax1.plot(time_steps, mass_pond_dissolved, label='Pond dissolved', linewidth=2)
    ax1.plot(time_steps, mass_filter_dissolved, label='Filter dissolved', linewidth=2)
    ax1.plot(time_steps, mass_filter_sorbed, label='Filter sorbed', linewidth=2)
    ax1.plot(time_steps, mass_sz_dissolved, label='SZ dissolved', linewidth=2)
    ax1.plot(time_steps, mass_sz_sorbed, label='SZ sorbed', linewidth=2)
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Mass (mg)')
    ax1.set_title('Mass in Each Compartment')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Plot 2: Total mass vs cumulative in/out
    ax2 = axes[0, 1]
    total_out = [pipe + overflow + infp + infsz for pipe, overflow, infp, infsz in
                 zip(cumulative_mass_out_pipe, cumulative_mass_out_overflow,
                     cumulative_mass_out_infp, cumulative_mass_out_infsz)]
    ax2.plot(time_steps, cumulative_mass_in, label='Cumulative In', linewidth=2, linestyle='--')
    ax2.plot(time_steps, mass_total, label='Total Stored', linewidth=2)
    ax2.plot(time_steps, total_out, label='Cumulative Out', linewidth=2)
    ax2.plot(time_steps, cumulative_mass_biodegraded, label='Cumulative Biodegraded', linewidth=2)
    ax2.plot(time_steps, cumulative_mass_volatilized, label='Cumulative Volatilized', linewidth=2)
    ax2.set_xlabel('Time (s)')
    ax2.set_ylabel('Mass (mg)')
    ax2.set_title('Cumulative Mass Balance')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    # Plot 3: Mass balance error over time
    ax3 = axes[1, 0]
    mass_balance_error_time = []
    for i in range(len(time_steps)):
        error = (cumulative_mass_in[i] - (total_out[i] + mass_total[i] +
                cumulative_mass_biodegraded[i] + cumulative_mass_volatilized[i]))
        mass_balance_error_time.append(error)
    ax3.plot(time_steps, mass_balance_error_time, linewidth=2, color='red')
    ax3.axhline(y=0, color='green', linestyle='--', linewidth=1, alpha=0.7)
    ax3.set_xlabel('Time (s)')
    ax3.set_ylabel('Mass Balance Error (mg)')
    ax3.set_title('Mass Balance Error Evolution')
    ax3.grid(True, alpha=0.3)

    # Plot 4: Relative error over time
    ax4 = axes[1, 1]
    relative_error_time = []
    for i in range(len(time_steps)):
        rel_err = (mass_balance_error_time[i] / cumulative_mass_in[i]) * 100 if cumulative_mass_in[i] > 0 else 0
        relative_error_time.append(rel_err)
    ax4.plot(time_steps, relative_error_time, linewidth=2, color='red')
    ax4.axhline(y=0, color='green', linestyle='--', linewidth=1, alpha=0.7)
    ax4.axhline(y=2, color='orange', linestyle='--', linewidth=1, alpha=0.7, label='±2% threshold')
    ax4.axhline(y=-2, color='orange', linestyle='--', linewidth=1, alpha=0.7)
    ax4.set_xlabel('Time (s)')
    ax4.set_ylabel('Relative Error (%)')
    ax4.set_title('Relative Mass Balance Error Evolution')
    ax4.legend()
    ax4.grid(True, alpha=0.3)

    # Plot 5: Outflow breakdown
    ax5 = axes[2, 0]
    ax5.plot(time_steps, cumulative_mass_out_pipe, label='Pipe', linewidth=2)
    ax5.plot(time_steps, cumulative_mass_out_overflow, label='Overflow', linewidth=2)
    ax5.plot(time_steps, cumulative_mass_out_infp, label='Pond infiltration', linewidth=2)
    ax5.plot(time_steps, cumulative_mass_out_infsz, label='SZ infiltration', linewidth=2)
    ax5.set_xlabel('Time (s)')
    ax5.set_ylabel('Cumulative Mass Out (mg)')
    ax5.set_title('Outflow Pathways')
    ax5.legend()
    ax5.grid(True, alpha=0.3)

    # Plot 6: Retardation factor
    ax6 = axes[2, 1]
    ax6.plot(time_steps, retardation_factors, linewidth=2, color='purple')
    ax6.set_xlabel('Time (s)')
    ax6.set_ylabel('Retardation Factor R')
    ax6.set_title('Retardation Factor Over Time')
    ax6.grid(True, alpha=0.3)

    plt.tight_layout()

    plot_file = output_path('mass_balance_diagnostic.png')
    plt.savefig(plot_file, dpi=300, bbox_inches='tight')
    print(f"✓ Diagnostic plot saved to: {plot_file}")

    return {
        'relative_error': relative_error_percent,
        'mass_balance_error': mass_balance_error,
        'total_input': total_mass_input,
        'total_output': total_mass_out,
        'total_stored': final_total_mass_stored,
        'total_reacted': total_mass_reacted,
        'retardation_factor': np.mean(retardation_factors)
    }


if __name__ == '__main__':
    results = run_diagnostic_transport()
    print(f"\nDiagnostic complete. Check output files for detailed analysis.")
