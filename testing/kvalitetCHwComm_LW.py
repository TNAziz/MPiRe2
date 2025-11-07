# -*- coding: utf-8 -*-
import sys
"""
Created on Sat May 30 11:22:10 2014

@author: Anja
"""

import numpy as np
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from project_paths import input_path, output_path, ensure_directories

#==============================================================================
# Open txt files to read data
#==============================================================================
ensure_directories()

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

with input_path('Cin.txt').open('r') as thefileCin: # in terms of mg/L
    for line in thefileCin:
        cin.append(float(line))

contam = []
with input_path('contam.txt').open('r') as thefileC:
    for line in thefileC:
        contam.append(float(line))

#==============================================================================
# INPUT data are parameters
#==============================================================================
HalfBio = contam[0]
alfa = INPUT[12]
Kvol = contam[8]
Kd1 = contam[1]
ro = INPUT[0]
fe1 = INPUT[1]
alfak1 = contam[2]
cBack = contam[3]
skBack = contam[4]

#==============================================================================
# GEOM data is geometry
#==============================================================================
Abott = GEOM[0]
foc1 = INPUT[2]
foc2 = INPUT[3]
nsz = INPUT[5]
nf = INPUT[4]
Df = GEOM[1]
n = GEOM[2]
n = int(n)
dt = GEOM[3]

Kd2 = Kd1*foc2/foc1
fe2 = fe1
alfak2 = alfak1
dz=Df/n

#==============================================================================
# Transport function
#==============================================================================
def transport(i,n,vQpf,vQfs,CUTT,Abott,nf,vS,alfa,dz,fe,Kd,ro):    
    Vz = ((n-i)/(n+0.0)*vQpf+(i)/(n+0.0)*vQfs)/(Abott*nf*vS) 
    if Vz < CUTT:
        Vz = 0.0
    Dz = alfa*Vz
    if Dz>0:
        Pe = Vz*dz/Dz
    else:
        Pe = 100.0
    R = 1+ro*fe*Kd/nf
    return (Vz, Dz, Pe, R) 

#==============================================================================
# Initializing vectors
#==============================================================================
CUTT1=max(Qfs)
CUTT=10**((np.log10(CUTT1/Abott))-3) if CUTT1 > 0 else 0

Bio1 = np.log(2)/(HalfBio*86400) if HalfBio > 0 else 0 #1/s
Bio2 = Bio1

cp = [cBack]
cf = []
skp = []

for i in range(n):
    cf.append(cBack)
    skp.append(skBack)

cS = [cBack]
sKS = [skBack]

vreme = 0.0

# --- Mass Balance Initializers ---
total_mass_in = 0.0
total_mass_out_pipe = 0.0
total_mass_out_overflow = 0.0
total_mass_out_infp = 0.0
total_mass_out_infsz = 0.0
total_mass_reacted = 0.0

# Calculate Initial Mass in System
mass_initial_pond = cBack * (hp[0] * Ap) * 1000.0
s_initial = s[0]
mass_initial_filter_water = cBack * (s_initial * nf * Df * Abott) * 1000.0
mass_initial_filter_soil = skBack * (ro * 1000.0) * (Df * Abott)
mass_initial_sz_water = cBack * (nsz * hsz[0] * Abott) * 1000.0
mass_initial_sz_soil = skBack * (ro * 1000.0) * (hsz[0] * Abott)
total_initial_mass = mass_initial_pond + mass_initial_filter_water + mass_initial_filter_soil + mass_initial_sz_water + mass_initial_sz_soil

for t in range(len(Qfs)-1):
    sek = []
    sk = []
    c = []
    #==============================================================================
    #         Pond concentration calculation
    #==============================================================================
    if hp[t] > 0:
        concpond = np.float64((Qin[t]*cin[t]/(hp[t]*Ap)-(Qpf[t]+Qover[t])*cp[t]/(hp[t]*Ap)-cp[t]/hp[t]*(hp[t+1]-hp[t])/dt)*dt+cp[t])
    else:
        concpond = 0.0
    
    if Kvol>0.0:
        if cin[t]>0.0:
            vreme = vreme+dt
        else:
            vreme = 0.0
        concpond=concpond*np.exp(-Kvol*vreme)
    if concpond <= 0.0:
        concpond = np.float64(0.0)
    cp.append(concpond)

    # --- Mass Balance Accumulation ---
    total_mass_in += Qin[t] * cin[t] * dt * 1000.0
    total_mass_out_pipe += Qpipe[t] * cS[t] * dt * 1000.0
    total_mass_out_overflow += Qover[t] * cp[t] * dt * 1000.0
    total_mass_out_infp += Qinfp[t] * cp[t] * dt * 1000.0
    total_mass_out_infsz += Qinfsz[t] * cS[t] * dt * 1000.0

    # Accumulate reacted mass in filter
    for i in range(n):
        Bio = Bio1 if i <= 1 else Bio2
        mass_lost_in_cell = Bio * cf[i] * dt * (s[t] * nf * dz * Abott) * 1000.0
        total_mass_reacted += mass_lost_in_cell
    
    # Accumulate reacted mass in submerged zone
    total_mass_reacted += 0.5 * Bio2 * cS[t] * hsz[t] * nsz * Abott * dt * 1000.0

    #==============================================================================
    #         Filter calculations
    #==============================================================================
    for i in range(n):
        if i>1:
            Kd = Kd2
            Bio = Bio2
            fe = fe2
            alfak = alfak2
        else:
            Kd = Kd1
            Bio = Bio1
            fe = fe1
            alfak = alfak1
        
        (Vz1, Dz, Pe, R) = transport(i,n,Qpf[t],Qfs[t],CUTT,Abott,nf,s[t],alfa,dz,fe,Kd,ro)  
        (Vz2, Dz2, Pe2, R2) = transport((i+1),n,Qpf[t],Qfs[t],CUTT,Abott,nf,s[t],alfa,dz,fe,Kd,ro)
      
        sek.append(np.float64((1-fe)*Kd*cf[i]))
        Aprim = np.float64(alfak*ro*(sek[i]-skp[i]))
        A = 1/(s[t]*nf*R)*Aprim
        sk.append(np.float64(skp[i] + dt*Aprim/ro))

        if Pe <= 2:
            if i == 0:
                conc = np.float64(s[t]/s[t+1]*cf[i]+dt/R*(-0.5*(Vz1+Vz2)*(cf[i+1]-cp[t])/(1.5*dz)+Dz*((cf[i+1]-cf[i])/dz-(cf[i]-cp[t])/(0.5*dz))/(0.75*dz))-A*dt)
            else:
                if i == (n-1):
                    conc = np.float64(s[t]/s[t+1]*cf[i]+dt/R*(-0.5*(Vz1+Vz2)*(cf[i]-cf[i-1])/(dz)+Dz*((cf[i]-2*cf[i]+cf[i-1])/(dz**2)))-A*dt)
                else:
                    conc = np.float64(s[t]/s[t+1]*cf[i]+dt/R*(-0.5*(Vz1+Vz2)*(cf[i+1]-cf[i-1])/(2*dz)+Dz*((cf[i+1]-2*cf[i]+cf[i-1])/(dz**2)))-A*dt)
        else:
            if i == 0:
                conc = np.float64(s[t]/s[t+1]*cf[i]+dt/R*(-Vz1*(cf[i]-cp[t])/(0.5*dz)+Dz*((cf[i+1]-cf[i])/dz-(cf[i]-cp[t])/(0.5*dz))/(0.75*dz))-A*dt)
            else:
                if i == (n-1):
                    conc = np.float64(s[t]/s[t+1]*cf[i]+dt/R*(-Vz1*(cf[i]-cf[i-1])/(dz)+Dz*((cf[i]-2*cf[i]+cf[i-1])/(dz**2)))-A*dt) 
                else:
                    conc = np.float64(s[t]/s[t+1]*cf[i]+dt/R*(-Vz1*(cf[i]-cf[i-1])/(dz)+Dz*((cf[i+1]-2*cf[i]+cf[i-1])/(dz**2)))-A*dt)
        
        if conc<=0.0:
            c.append(np.float64(0.0))
            if Pe <=2:
                if i == 0:
                    A = np.float64((cf[i]+dt/R*(-0.5*(Vz1+Vz2)*(cf[i+1]-cp[t])/(1.5*dz)+Dz*((cf[i+1]-cf[i])/dz-(cf[i]-cp[t])/(0.5*dz))/(0.75*dz)))/dt)
                else:
                    if i == (n-1):
                        A = np.float64((cf[i]+dt/R*(-0.5*(Vz1+Vz2)*(cf[i]-cf[i-1])/(dz)+Dz*((cf[i]-2*cf[i]+cf[i-1])/(dz**2))))/dt)
                    else:
                        A = np.float64((cf[i]+dt/R*(-0.5*(Vz1+Vz2)*(cf[i+1]-cf[i-1])/(2*dz)+Dz*((cf[i+1]-2*cf[i]+cf[i-1])/(dz**2))))/dt)
            else:
                if i == 0:
                    A = np.float64((cf[i]+dt/R*(-Vz1*(cf[i]-cp[t])/(0.5*dz)+Dz*((cf[i+1]-cf[i])/dz-(cf[i]-cp[t])/(0.5*dz))/(0.75*dz)))/dt)
                else:
                    if i == (n-1):
                        A = np.float64((cf[i]+dt/R*(-Vz1*(cf[i]-cf[i-1])/(dz)+Dz*((cf[i]-2*cf[i]+cf[i-1])/(dz**2))))/dt)
                    else:
                        A = np.float64((cf[i]+dt/R*(-Vz1*(cf[i]-cf[i-1])/(dz)+Dz*((cf[i+1]-2*cf[i]+cf[i-1])/(dz**2))))/dt)
            Aprim = A*nf*R*s[t]
            sk.pop()
            sk.append(skp[i]+dt*Aprim/ro)
        else:
            conc1 = conc-Bio*dt*cf[i]
            if conc1<0.0:
                c.append(0.0)
            else:
                c.append(conc1)
    
    #==============================================================================
    # Do the same for saturated zone
    #==============================================================================
    AA = np.float64(cS[t]*(hsz[t]*nsz*Abott+hsz[t]*ro*fe*Kd*Abott))
    BB = np.float64(0.5*(cf[n-1]*Qfs[t]+c[n-1]*Qfs[t+1])*dt-0.5*dt*cS[t]*Qpipe[t]-0.5*Bio*cS[t]*hsz[t]*nsz*Abott*dt)
    CC = np.float64(ro*Abott*0.5*(hsz[t]+hsz[t+1])*alfak*((1-fe2)*Kd2*cS[t]-sKS[t])*dt)
    DD = np.float64(hsz[t+1]*nsz*Abott+ro*fe2*Kd2*Abott*hsz[t+1]+0.5*Qpipe[t+1]*dt+0.5*Bio*hsz[t+1]*nsz*Abott*dt)
    
    next_cS = np.float64((AA+BB-CC)/DD) if DD > 0 else 0.0
    cS.append(max(next_cS, 0.0))
    
    next_sKS = np.float64(sKS[t]+dt*alfak*((1-fe2)*Kd2*cS[t]-sKS[t]))
    sKS.append(max(next_sKS, 0.0))
    
    #Save for next moment
    cf = c
    skp = sk

#==============================================================================
# Getting the wanted data out
#==============================================================================
timesMeas = list(range(len(Qfs)+1))
TIMES = []
for line in timesMeas:
    TIMES.append((int(line)-1))

RESULT = []
RESULT2 = []

for tt in range(len(TIMES)):
    time = TIMES[tt]
    if time < len(cS) and time < len(Qpipe):
        RESULT.append(cS[time])
        RESULT2.append(cS[time]*Qpipe[time]*1000.0)

#==============================================================================
# outC.txt is concentration file
#==============================================================================
with output_path('outC.txt').open('w') as thefile5:
    for item in RESULT:
        thefile5.write("%s\n" % item)
#==============================================================================
# outM.txt is flux file                
#==============================================================================
with output_path('outM.txt').open('w') as thefile6:
    for item in RESULT2:
        thefile6.write("%s\n" % item)



# --- Comprehensive Mass Balance Final Calculation ---

final_pond_volume_m3 = hp[-1] * Ap

mass_stored_pond = cp[-1] * final_pond_volume_m3 * 1000.0



final_filter_water_volume_m3 = s[-1] * nf * dz * Abott

mass_stored_filter_water = np.sum(cf) * final_filter_water_volume_m3 * 1000.0



mass_stored_filter_soil = np.sum(skp) * (ro * 1000.0) * (dz * Abott)



final_sz_volume_m3 = nsz * hsz[-1] * Abott

mass_stored_sz_water = cS[-1] * final_sz_volume_m3 * 1000.0



mass_stored_sz_soil = sKS[-1] * (ro * 1000.0) * (hsz[-1] * Abott)



total_mass_out = total_mass_out_pipe + total_mass_out_overflow + total_mass_out_infp + total_mass_out_infsz

final_total_mass_stored = mass_stored_pond + mass_stored_filter_water + mass_stored_filter_soil + mass_stored_sz_water + mass_stored_sz_soil



# The equation is: Initial + In = Out + Stored + Reacted

mass_balance_error = (total_initial_mass + total_mass_in) - (total_mass_out + final_total_mass_stored + total_mass_reacted)



# Avoid division by zero if there is no mass input

total_mass_input_for_error_calc = total_initial_mass + total_mass_in

relative_error_percent = (mass_balance_error / total_mass_input_for_error_calc) * 100 if total_mass_input_for_error_calc > 0 else 0



print("\n--- Comprehensive Mass Balance Check (Original Model) ---")

print(f"Initial Mass: {total_initial_mass:.2f} mg")

print(f"Total Mass In: {total_mass_in:.2f} mg")

print("---------------------------------")
print(f"Mass Out (Pipe): {total_mass_out_pipe:.2f} mg")
print(f"Mass Out (Overflow): {total_mass_out_overflow:.2f} mg")
print(f"Mass Out (Pond Infiltration): {total_mass_out_infp:.2f} mg")
print(f"Mass Out (SZ Infiltration): {total_mass_out_infsz:.2f} mg")
print(f"Total Mass Out: {total_mass_out:.2f} mg")

print(f"Final Mass Stored: {final_total_mass_stored:.2f} mg")

print(f"Total Mass Reacted: {total_mass_reacted:.2f} mg")

print("---------------------------------")

print(f"Mass Balance Error: {mass_balance_error:.2f} mg")

print(f"Relative Error: {relative_error_percent:.4f} %")
