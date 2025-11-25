# -*- coding: utf-8 -*-
"""
Created on Wed Mar 21 17:06:47 2012

@author: Anja

Note: the "LW" suffix refers to the authors' initials, not the
Lax-Wendroff numerical scheme.
"""
import sys
from pathlib import Path

# Add project root to path for imports
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))


import numpy as np

from project_paths import input_path, output_path, ensure_directories

# Read dt from geom.txt instead of hardcoding
geom_lines = input_path('geom.txt').read_text().splitlines()
dt = float(geom_lines[3])
ensure_directories()

##hydrograph
#tStart = 0 #s
#qStart = 0.01 #m3/s
#tMax = 2700 #s
#qMax = 0.01 #m3/s
#tEnd = 7200 #s
#qEnd = 0.01 #m3/s

#mm = 3600.0/dt
#m = 0
flow = []
vPET = []
parameters = []
design = []
koef = []

with input_path('hydrograph_resampled.txt').open('r') as thefileR:  # in terms of m3/s
    for line in thefileR:
        flow.append(float(line))

with input_path('PET.txt').open('r') as thefile3:
    for line in thefile3:
        vPET.append(float(line))

with input_path('koeficijenti.txt').open('r') as thefileK:
    for line in thefileK:
        parameters.append(float(line))

with input_path('design.txt').open('r') as thefileD:
    for line in thefileD:
        design.append(float(line))

with input_path('koef.txt').open('r') as thefileK2:
    for line in thefileK2:
        koef.append(float(line))

#########################################################################################
##                             HELP functions 			       ##	
#########################################################################################

##------------------------------------------------------------------------------------##
#                         Volume-depth function                                        #
##------------------------------------------------------------------------------------##
# This function gives depth for known volume in the "pond"
# V - volume in the pond, m3
# Ap - pond bottom area, m2 
# h - depth in the pond, m 
#
def biorHV(V,Ap):
    h = V/Ap
    return h
##------------------------------------------------------------------------------------##
#                         Depth-volume function                                        #
##------------------------------------------------------------------------------------##
# This function gives depth for known volume in the "pond"
# V - volume in the pond, m3
# Df - filter depth, m
# nf - filter porosity, m
# Af - filter bottom area, m2 
# Ap - pond bottom area, m2 
# h - depth in the pond, m (measured from the filter bottom)
#
def biorVH(h,Ap):
    V = h*Ap
    return V

##------------------------------------------------------------------------------------##
#                      Depth in WSUD - weir flow - function                            #
##------------------------------------------------------------------------------------##
# For a given WSUD depth gives the value of weir flow
# 
# Q - flow over weir (m3/s)
# kQ - weir coefficient (-) default 0.35
# expQ - weir exponent (-) default 1.5 (rectangular weir)
# width - weir width (m)
# Hover - weir overflow height (m)
# Q = kQ*width*(2g)^0.5*(H-Hover)^expQ
# h - water depth in WSUD (m) 


def biorQH(h,kQ,expQ,width,Hover):    
    if h<=Hover: #no outflow
        Q = 0.0
    else:
        Q = kQ*width*(2*9.81)**0.5*(h-Hover)**expQ
    return Q
 

##------------------------------------------------------------------------------------##
#                      Weir flow - depth in WSUD - function                            #
##------------------------------------------------------------------------------------##
# For a given WSUD weir flow gives the value of the depth in WSUD
# 
# Q - flow over weir (m3/s)
# kQ - weir coefficient (-) default 0.35
# expQ - weir exponent (-) default 1.5 (rectangular weir)
# width - weir width (m)
# Hover - weir overflow height (m)
# Q = kQ*width*(2g)^0.5*(H-Hover)^expQ
# H - water depth in WSUD (m) 

def biorHQ(Q,kQ,expQ,width,Hover):    
    if Q==0.0: #no outflow
        H = Hover ### NO!!
    elif Q>0:
        H = (Q/(kQ*width*(2*9.81)**0.5))**(1/expQ)+Hover
    else:
        print('Q negative')
        H = Hover ### maybe to include a switch to go back and calculate H, mass balance is not satisfied....
    return H 

    
##------------------------------------------------------------------------------------##
#                        Bioretention current flows function                           #
##------------------------------------------------------------------------------------##
#  
# Q - flow over weir (m3/s)
# kQ - weir coefficient (-) default 0.35
# expQ - weir exponent (-) default 1.5 (rectangular weir)
# width - weir width (m)
# Hover - weir overflow height (m)
# Q = kQ*width*(2g)^0.5*(H-Hover)^expQ
# H - water depth in WSUD (m) 
# ....... ADD COMMENTS!
# Af - horizontal area of the filter
# Cs - side infiltration coefficient
# P - unlined perimeter

def cQinfszMAX(Ks,Af,Cs,P,Dsz,flagLin):
    # Maximum infiltration at the bottom of the bioretention <=> max level in the submerged zone
    if flagLin == 1: #if bioretention is lined, no infiltration
        QinfszMAX = 0.0
    else:
        QinfszMAX = Ks*(Af+Cs*P*Dsz)
    return QinfszMAX
    
def cQpf(hp,Ap,Kf,Af,Df,nf,s,hsz,Dsz,nsz,QinfszMAX,Qin,dt,underdrain):
    # Infiltration from the pond to the filter material
    Qpf = min (hp*Ap/dt+Qin,Kf*(hp+Df)*Af/Df)
    if underdrain == 0: #no underdrain pipe, restrict to capacity of lower levels
        Qpf = min(Qpf,(max((1.0-s),0)*nf*Af*Df/dt+max(Dsz-hsz,0)*nsz*Af/dt+QinfszMAX))
    return Qpf
    
def cQinfp(hp,Ap,Ks,Cs,P,Af,Qin,Qpf,dt):
    # Infiltration from the pond to the surrounding soil
    Qinfp = min((Ks*(Cs*P*hp+(Ap-Af))),(max(hp*Ap/dt+(Qin-Qpf),0.0))) 
    return Qinfp
    
def cQover(hp,Ap,kWeir,wWeir,expWeir,hW,Qin,Qpf,Qinfp,dt):
    if hp<=hW:
        Qover = 0.0
    else:
        Qover = min((kWeir*wWeir*(2*9.81)**0.5*(hp-hW)**expWeir),(max(((hp-hW)*Ap/dt+(Qin-Qpf-Qinfp)),0.0)))
    return Qover
    
def cQfs(s,Af,Df,nf,hsz,Dsz,nsz,Ks,Cs,P,sh,flagPIPE,b,QinfszMAX,Qpf,Qhc,dt,Kf,hp):
#    sEST = s+(Qpf)*dt/(nf*Af*Df)
    sEST = s+Qpf*dt/(nf*Af*Df)
#    sEST = s
    Qavail = (s-sh)*nf*Af*Df/dt+Qpf+Qhc
    if sEST<0.999: #unsaturated
        Qfs = Af*Kf*(hp+Df)*(min(sEST,1)**b)/Df
    else: #saturated
        Qfs = Qpf
    if flagPIPE == 0: #no pipe - restrict to the capacity of saturated zone
        Qfs = min(Qfs,(max((Dsz-hsz),0)*nsz*Af/dt+QinfszMAX+Qhc))
    #check if enough water is available
    Qfs = min(Qfs,Qavail)
    return Qfs

def cQet(s,Af,Df,nf,sh,ss,sw,Ew,Emax,Qpf,Qfs,Qhc,dt):
#    sEST = s+0.5*(Qpf+QpfP-Qfs-QfsP-QetP+QhcP)*dt/(nf*Af*Df)
    sEST = s
    Qavail = (s-sh)*Af*nf*Df/dt+Qpf-Qfs+Qhc
#    Qavail = (s-sh)*Af*nf*Df/dt
    if sEST<=sh:
        Qet = 0.0
    elif sEST<=sw: #potential
        Qet = Af*Ew*(sEST-sh)/(sw-sh)
    elif sEST<=ss:
        Qet = Af*(Ew+(Emax-Ew)*(sEST-sw)/(ss-sw))  
    else:
        Qet = Af*Emax
    Qet = min (Qet,Qavail)
    return Qet

def cQhc(s,Af,Df,nf,ss,sfc,Cr,hsz,nsz,Dsz,Qpf,dt):
#    sEST = s+0.5*(Qpf+QpfP-Qfs-QfsP-Qet-QetP-QhcP)*dt/(nf*Af*Df)
    sEST = s
    if Dsz == 0:
        Qhc = 0.0
    else:
        if sEST<=ss:
            Qhc = 0.0
        elif sEST<sfc:
            Qhc = min((Af*Cr*(min(sEST,1)-ss)*(sfc-min(sEST,1))),max(max((1.0-s),0)*Af*nf*Df/dt-Qpf,0),Af*hsz*nsz/dt)
            if Qhc<0.0:
                Qhc = 0.0
        else:
            Qhc = 0.0
    return Qhc

def cQpipe(hsz,hPipe,Af,nsz,Dsz,Qfs,Qhc,Qinfsz,dt):
    Qpipe = max((hsz-hPipe)*Af*nsz/dt+Qfs-Qhc-Qinfsz,0) #CHECK!
    return Qpipe
    
def cQinfsz(hsz,hszP,Af,Dsz,nsz,Ks,Cs,P,flagLin,QinfszMAX,Qfs,Qhc,dt):
    if flagLin == 1: #lined
        Qinfsz = 0.0
    else:
        Qinfsz = min((Ks*(Af+Cs*P*hsz)),max((Af*nsz*hsz/dt+Qfs-Qhc),0))
#        if Qinfsz<0.0:
#            Qinfsz = 0.0
    Qinfsz = min(Qinfsz,QinfszMAX)
    return Qinfsz    



##------------------------------------------------------------------------------------##
#                     Regula-falsi - function                            #
##------------------------------------------------------------------------------------##
# Performing mass balance and finding outflow using regula-falsi method
# Regula falsi finds root using secant method in an interval
# the interval needs to include a solution
# 
# V - estimated volume in WSUD (m3)
# Qin1 - inflow to WSUD at time n (m3/s)
# Qin2 - inflow to WSUD at time n+1 (m3/s)
# Qout1 - outflow from WSUD at time n (m3/s)
# dt - time step (s)
def regulaBIOR(V,Qin1,Qin2,Qout1,dt,kQ,expQ,width,Hover,Ap): 
    # iteration parameters
    it = 1 
    maxiter = 500
    tolQ = 10**(-6) #tolerance     
    # arbitraty limit values    
    Qmin = 0.0 
    Qlower = 0.0
    Qupper = 1000.0
    if Qout1<Qmin:
        Qout1 = Qmin
    Q20 = Qout1 #estimating left boundary of the interval
    Q21 = (Qin1+Qin2+Qout1)/3.0 #estimate right boundary of the interval
    H20 = biorHQ(Q20,kQ,expQ,width,Hover)
    V20 = biorVH(H20,Ap)
    fQ20 = Q20/2.0+V20/dt-V/dt
    if (fQ20>0.0) & (Q20<Qupper): #check sign and assign
        Qupper = Q20
    if (fQ20<0.0) & (Q20>Qlower):
        Qlower = Q20
    while it<maxiter:
        if Q21 == Q20: # if the two boundaries are the same, change
            Q21 = Q21+1.0*tolQ*Q21
        H21 = biorHQ(Q21,kQ,expQ,width,Hover)
        V21 = biorVH(H21,Ap)
        fQ21 = Q21/2.0+V21/dt-V/dt
        if (fQ21>0.0) & (Q21<Qupper):
            Qupper = Q21
        if (fQ21<0.0) & (Q21>Qlower):
            Qlower = Q21
        if Q21 == Q20: # if the two boundaries are the same, change - I think this is redundant 
            Q21 = Qlower+0.25*(Qupper+Qlower)
            H21 = biorHQ(Q21,kQ,expQ,width,Hover)
            V21 = biorVH(H21,Ap)
            fQ21 = Q21/2.0+V21/dt-V/dt
        if fQ21 == fQ20: # if the function values are equal, regula falsi cannot do it, find middle 
            if fQ21<10**(-7):
                Q22 = Q21
            else:
                Q22 = (Qupper+Qlower)/2.0
            Qout2 = Q22
            break
        Q22 = Q21-((Q21-Q20)/(fQ21-fQ20))*fQ21 #secant intercept with f = 0
        if abs((Q22-Q21)/Q21)<tolQ:
            H22 = biorHQ(Q22,kQ,expQ,width,Hover)
            V22 = biorVH(H22,Ap)
            fQ22 = Q22/2.0+V22/dt-V/dt
            testVAL = 10**(-4)
            if (Q22>=0.0) & (0.1*Q22<testVAL):
                testVAL = 0.1*Q22
            if abs(fQ22)<=testVAL:
                Qout2 = Q22
                break
######## ->>>> if abs ----
            if abs(fQ22)<=10**(-6):
                Qout2 = Q22
                break
        
#            #### getting it in the interval ####
        if Q22>Qupper:
            Q22 = (Qupper+Qlower)/2.0
        if Q22<Qlower:
            Q22 = (Qupper+Qlower)/2.0
#            ####                            ####
        H22 = biorHQ(Q22,kQ,expQ,width,Hover)
        V22 = biorVH(H22,Ap)
        fQ22 = Q22/2.0+V22/dt-V/dt

        if (fQ22>0) & (Q22<Qupper): #prepare for another iteration, check sign
            Qupper = Q22
        if (fQ22<0) & (Q22>Qlower):
            Qlower = Q22
        Q20 = Q21
        Q21 = Q22
        fQ20 = fQ21
        it = it+1
        Qout2 = Q22
        Hout2 = H22
    return Qout2
#### PROVERI - u WetlandNew i infiltration koji si poslala piteru su najnoviji
##------------------------------------------------------------------------------------##
#                                CSTR function                                         #
##------------------------------------------------------------------------------------##
# Gives outflow concentrations for a particular WSUD type with known hydraulics 
# and inflow concentrations
# 
# NUMc - number of "treatment" cells - continious stirred reactors in WSUD
# NUMp - number of quality parameters being modeled ##### NOT NEEDED HERE!!!
# Qin1 - inflow at the beginning of the time step (m3/s)
# Qout1 - outflow at the beginning of the time step (m3/s)
# satisfiedV - demand met (m3)
# seepLoss - water loss from WSUD through seepage (m3)
# V - water volume in the WSUD at the beginning of the time step (m3)
# Cin - pollutant concentration coming in the WSUD (mg/l)
# C - vector of pollutant concetrations in each "treatment" cells, should have
# NUMc elements at the beginning of the time step (mg/L)
# k - empirical constant representing decay rate (m/year)
# Cstar - empirical background concentration (mg/L)
# hLoad - total hydraulical load in the WSUD system including inflow, outflow
# seepage, and satisfying demand (m/year) - evaporation is treated separately
# dt - time step (s)
# surfA - WSUD water surface area (m2)
# evap - water volume evaporated from WSUD per time step (m3)
# Qin(i), Qout(i) - inflow and outflow from a particular "treatment" cell (m3/s)

def cstr(NUMc,Qin1,Qout1,satisfiedV,seepLoss,V,Cin,Cprev,k,Cstar,hLoad,dt,surfA,evap):
    Qin = []
    Qout = []
    C1 = []
    C2 = []
    C = []
    # step 0 - finding flows at "treatment" cell boundaries
    print ('NUMc', NUMc)
    for i in range(NUMc):
        # do linear interpolation of flows between inflow and outflow
        Qout.append((1.0-(i+1.0)/NUMc)*Qin1+(i+1.0)/NUMc*Qout1)
        if i==0:
            Qin.append(Qin1)
        else:
            Qin.append(Qout[i-1])
    print ('Qin, Qout', Qin, Qout)
    Vcell = V/NUMc #water volume in one "treatment" cell
    # step 1 - mixing/dilution
    for i in range(NUMc):
        if Qin[i]<10**(-7): # no flow = no change
            C1.append(Cprev[i])
        elif i == 0:
            C1.append((Cprev[i]*Vcell+Qin1*Cin*dt)/(Vcell+Qin1*dt))
        else:
            # be aware that this routine takes inflow concentration from the previous cell
            # from the same time step (a bit abstract, but it's mixing) - C1[i-1]
            C1.append((Cprev[i]*Vcell+Qin[i]*C1[i-1]*dt)/(Vcell+Qin[i]*dt))
    # step 2 - decay
    if (Qin1+Qout1)>0.0:
        detentionTime =2*V/(Qin1+Qout1) #estimate of detention time CHECK IF TO INCLUDE OTHER OUTFLOWS
        timeRatio = dt/detentionTime
    else:
        timeRatio = 1.0 # detention time approaching infinity, there is all the time for reactions
    if timeRatio>1.0:
        timeRatio = 1.0
    RF = 1.0-np.exp((-1)*k*timeRatio/hLoad)
    print ('rf', RF)
    for i in range(NUMc):
        C2.append(C1[i]-(C1[i]-Cstar)*RF)
    # step 3 - evaporation
    eFactor = 1+evap/V #evaporation factor constant throughout cells
    for i in range(NUMc):
        C.append(C2[i]*eFactor)
    return C

##########################################################################################    
# bioretention!
#define WSUD parameters
#Flows
LowBypass = 0.0      #Low bypass flow
HighBypass = 0.0       #High bypass flow
   
#Geometry
HmaxWSUD = design[4]    #WSUD maximum depth in m, pond+extended depth
Ap = design[0]          #bottom pond area m2
As = design[1]          #surface pond area m2

#Filter parameters
Af = design[2]         #bottom filter area m2 
nf = parameters[1]       #filter effective porosity -
Df = design[7]          #filter depth m
P = design[10]           #length of unlined perimeter m
Ks = design[14]#saturated soil permeability coefficient m/s
Kf = parameters[0]/(1000*3600)#filter permeability coefficient m/s
#Kf = 3.652E-05      #from flow measurements
Cs = design[9]             #side flow coefficient -  
sh = koef[8]           #hygroscopic point moisture -
sw = koef[10]           #wilting point moisture -
sfc = koef[7]         #field capacity -
ss = koef[6]         #plant stress point moisture -
Ew = koef[11] #evaporation at wilting point m/s
#Emax = 0.008/(86400)#maximum evapotranspiration m/s
###the one below was
#Emax = 50/(31*24*3600*1000) #potential evaport. m/s
#Cr = 4*Emax/(2.5*((sfc-ss)**2)) #related to capillary rise
b = koef[9]              #saturated curve parameter - 

#-----------------------------------#
# soil texture  -   curve parameter #
# sand          -   11              #
# loamy sand    -   13              #
# sandy loam    -   13              #
# silt loam     -   14              #
# loam          -   14              #
#-----------------------------------#

#Submerged zone
Dsz = design[6]          #depth of submerged zone m
nsz = koef[5]         #submerged zone effective porosity - 
flagLin = 1         #1 - lining, 0 - no lining    
underdrain = 1      #submerged zone YES   

#define weir parameters
kWeir = design[12]    #Weir coefficient, dimensionless
expWeir = design[13]    #Weir exponent, dimensionless
wWeir = design[11]      #Weir width in m
hW = design[5]         #Weir overflow height in m
VOLover = hW*Ap    #Total volume of water before overflow m3

#define pipe parameters
hPipe = design[8]       #Pipe overflow height in m
flagPIPE = 1        #pipe indicator - 1 - pipe, 0 - no pipe

#PET = 1.0/30.5 #potential evapotranspiration, m/day ~1m/month 
Tday = 24*3600 #whole day, s

#Flow parameters and initial values
vecHp = []
vecQin = []
vecQover = []
vecQpf = []
vecQinfp = []
vecQfs = []
vecQhc = []
vecs = []
vecQet = []
vecQinfsz = []
vecQpipe = []
vecHsz = []
vecDELTAP = []
vecDELTAF = []
vecDELTAD = []
vecSaveS = []
vecSat = []
QinP = 0.0
QoverP = 0.0
QpfP = 0.0
QinfpP = 0.0
QfsP = 0.0
QhcP = 0.0
QetP = 0.0
QinfszP = 0.0
QpipeP = 0.0


#Quality parameters etc.
C = []
Cprev = [0.1, 0.1, 0.1, 0.1]
C.append(Cprev)
NUMc = len(Cprev)
#k = 2100.0
k = 0.0
Cstar = 0.1
    
minV = 10**(-7)   #minimum water volume in the WSUD pond (m3)

#initial 
hp = design[3] #starting water depth m
hpP = hp  #previous pond depth m
Vp = biorVH(hp,Ap)
s = parameters[2] #starting filter moisture -
sP = s
hsz = parameters[3]*hPipe #starting submerged zone water level m
hszP = hsz
flagOUT = False    #check if the flows have been calculated in timestep
Qinfsz = 0.0

QinfszMAX = cQinfszMAX(Ks,Af,Cs,P,Dsz,flagLin)

for t in range(len(flow)):
#for t in range(4):    
        routQ = flow[t] 
        PET = vPET[t] #is in mm/5 min
        Emax = PET/1000.0/30.0 #converted to m/s
        Cr = 4*Emax/(2.5*((sfc-ss)**2)) #related to capillary rise
        # Inflow at current t
        Qin = routQ ######## LEAVE FOR BYPASS ##########

#==============================================================================
#         POND
#==============================================================================
        Qpf = cQpf(hp,Ap,Kf,Af,Df,nf,s,hsz,Dsz,nsz,QinfszMAX,Qin,dt,underdrain)
        Qinfp = cQinfp(hp,Ap,Ks,Cs,P,Af,Qin,Qpf,dt)
        Vcheck = hp*Ap+dt*(0.5*(QinP+Qin)-Qpf-Qinfp)
        if Vcheck>(hW*Ap):
            # there is overflow
            Qover = regulaBIOR(Vcheck,QinP,Qin,QoverP,dt,kWeir,expWeir,wWeir,hW,Ap)
        else:
            Qover = 0.0
        ### water balance ###
        hp = max(hp+dt/Ap*(0.5*(QinP+Qin-QoverP-Qover)-Qpf-Qinfp),0.0)
#==============================================================================
#         FILTER
#==============================================================================
        Qhc = cQhc(s,Af,Df,nf,ss,sfc,Cr,hsz,nsz,Dsz,Qpf,dt)
        Qfs = cQfs(s,Af,Df,nf,hsz,Dsz,nsz,Ks,Cs,P,sh,flagPIPE,b,QinfszMAX,Qpf,Qhc,dt,Kf,hp)
        Qet = cQet(s,Af,Df,nf,sh,ss,sw,Ew,Emax,Qpf,Qfs,Qhc,dt)
        ### water balance ###
        s = max(s+dt/(Af*Df*nf)*(Qpf+Qhc-Qfs-Qet),0.0)
        if s<0.999:
            vecSat.append('yes')
        else:
            vecSat.append('no')
#==============================================================================
#         SUBMERGED ZONE
#==============================================================================
        Qinfsz = cQinfsz(hsz,hszP,Af,Dsz,nsz,Ks,Cs,P,flagLin,QinfszMAX,Qfs,Qhc,dt)
        Qpipe = cQpipe(hsz,hPipe,Af,nsz,Dsz,Qfs,Qhc,Qinfsz,dt)
        ### water balance ###
        hsz = max(hsz+dt/Af*(Qfs-Qhc-Qinfsz-Qpipe),0.0)
        

        #save all for next time step
        QinP = Qin
        QoverP = Qover
        QpfP = Qpf
        QinfpP = Qinfp
        QfsP = Qfs
        QhcP = Qhc
        QetP = Qet
        QinfszP = Qinfsz
        QpipeP = Qpipe
        hpP = hp
        sP = s
        hszP = hsz
        
        #save all results
        vecQin.append(Qin)
        vecQover.append(Qover)
        vecQpf.append(Qpf)
        vecQinfp.append(Qinfp)
        vecQfs.append(Qfs)
        vecQhc.append(Qhc)
        vecQet.append(Qet)
        vecQinfsz.append(Qinfsz)
        vecQpipe.append(Qpipe)
        vecHp.append(hpP)
        vecs.append(sP)
        vecHsz.append(hszP)


thefile = output_path('OUTPUTC2.txt').open('w')
RESULT = ['t Qin Qover Qpf Qinfp Qfs Qhc Qet Qinfsz Qpipe hp s hsz unsat']
#RESULT = ['t Qin Qover Qpf Qinfp Qfs Qhc Qet Qinfsz Qpipe hp s hsz DELTAP DELTAF DELTAD']
resultPRIM = []

for r in range (len(flow)):
#for r in range (4):    
    if r == 0:
            RESULT.append(str(r*dt)+' '+str(vecQin[r])+' '+str(vecQover[r])+' '+str(vecQpf[r])+
            ' '+str(vecQinfp[r])+' '+str(vecQfs[r])+' '+str(vecQhc[r])+' '+str(vecQet[r])+
            ' '+str(vecQinfsz[r])+' '+str(vecQpipe[r])+' '+str(vecHp[r])+' '+str(vecs[r])+' '+str(vecHsz[r])+' '+str(vecSat[r]))
#            RESULT.append(str(r*dt)+' '+str(vecQin[r])+' '+str(vecQover[r])+' '+str(vecQpf[r])+
#            ' '+str(vecQinfp[r])+' '+str(vecQfs[r])+' '+str(vecQhc[r])+' '+str(vecQet[r])+
#            ' '+str(vecQinfsz[r])+' '+str(vecQpipe[r])+' '+str(vecHp[r])+' '+str(vecs[r])+' '+str(vecHsz[r])+
#            ' '+str(vecDELTAP[len(vecDELTAP[r])-1])+' '+str(vecDELTAF[len(vecDELTAF[r])-1])+' '+str(vecDELTAD[len(vecDELTAD[r])-1]))
            resultPRIM.append(vecQpipe[r]*1000.0)
    else:
        if r<1199:
            resultPRIM.append(vecQpipe[r]*1000.0)
        
                    
        RESULT.append(str(r*dt)+' '+str(vecQin[r])+' '+str(vecQover[r])+' '+str(vecQpf[r])+
        ' '+str(vecQinfp[r])+' '+str(vecQfs[r])+' '+str(vecQhc[r])+' '+str(vecQet[r])+
        ' '+str(vecQinfsz[r])+' '+str(vecQpipe[r])+' '+str(vecHp[r])+' '+str(vecs[r])+' '+str(vecHsz[r])+' '+str(vecSat[r]))
#        RESULT.append(str(r*dt)+' '+str(vecQin[r])+' '+str(vecQover[r])+' '+str(vecQpf[r])+
#        ' '+str(vecQinfp[r])+' '+str(vecQfs[r])+' '+str(vecQhc[r])+' '+str(vecQet[r])+
#        ' '+str(vecQinfsz[r])+' '+str(vecQpipe[r])+' '+str(vecHp[r])+' '+str(vecs[r])+' '+str(vecHsz[r])+
#        ' '+str(vecDELTAP[r][len(vecDELTAP[r])-1])+' '+str(vecDELTAF[r][len(vecDELTAF[r])-1])+' '+str(vecDELTAD[r][len(vecDELTAD[r])-1]))



for item in RESULT:
    thefile.write("%s\n" % item)

thefile.close()   

thefile2 = output_path('OUTPUTC2f.txt').open('w')
for item in resultPRIM:
    thefile2.write("%s\n" % item)
thefile2.close()     
