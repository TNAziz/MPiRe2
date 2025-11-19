# -*- coding: utf-8 -*-
"""
Created on Wed Mar 21 17:06:47 2012

@author: Anja
"""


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
# hW - weir overflow height (m)
# Q = kQ*width*(2g)^0.5*(h-hW)^expQ
# h - water depth in WSUD (m) 
# Ap - area of pond (m2)
# dt - time interval (s)
# Qin - flow into the pond (m3/s)
# Qpf - flow from pond into filter
# Qinflp - flow from pond into surrounding soil


def biorQH(h,kQ,expQ,width,hW,Ap,dt,Qin,Qpf,Qinflp):    
    if h<=hW: #no outflow
        Q = 0.0
    else:
        Q = min(kQ*width*(2*9.81)**0.5*(h-hW)**expQ,((h-hW)*Ap)/dt+Qin-Qpf)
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

def biorHQ(Q,kQ,expQ,width,hW):    
    if Q==0.0: #no outflow
        H = hW ### NO!!
    elif Q>0:
        H = (Q/(kQ*width*(2*9.81)**0.5))**(1/expQ)+hW
    else:
        print('Q negative')
        H = hW ### maybe to include a switch to go back and calculate H, mass balance is not satisfied....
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

def cQinflszMAX(Ks,Af,Cs,P,Dsz,flagLin):
    # Maximum infiltration at the bottom of the bioretention <=> max level in the submerged zone
    if flagLin == 1: #if bioretention is lined, no infiltration
        QinflszMAX = 0.0
    else:
        QinflszMAX = Ks*(Af+Cs*P*Dsz)
    return QinflszMAX
    
def cQpf(hp,Ap,Kf,Af,Df,nf,s,hsz,Dsz,nsz,QinflszMAX,Qin,dt,underdrain):
    # Infiltration from the pond to the filter material
    Qpf = min(hp*Ap/dt+Qin,Kf*(hp+Df)*Af/Df)
    if underdrain == 0: #no underdrain pipe, restrict to capacity of lower levels
        Qpf = min(Qpf,(max((1.0-s),0)*nf*Af*Df/dt+max(Dsz-hsz,0)*nsz*Af/dt+QinflszMAX))
    return Qpf
    
def cQinfp(hp,Ap,Ks,Cs,P,Af,Qin,Qpf,dt,Qover):
    # Infiltration from the pond to the surrounding soil
    Qinfp = min((Ks*(Cs*P+(Ap-Af))),(max(hp*Ap/dt+(Qin-Qpf-Qover),0.0))) 
    return Qinfp
    
def cQover(hp,Ap,kWeir,wWeir,expWeir,hW,Qin,Qpf,dt):
    if hp<=hW:
        Qover = 0.0
    else:
        Qover = min((kWeir*wWeir*(2*9.81)**0.5*(hp-hW)**expWeir),(max(((hp-hW)*Ap/dt+(Qin-Qpf)),0.0)))
    return Qover
    
def cQfs(hp,s,Af,Df,nf,hsz,Dsz,nsz,Ks,Kf,Cs,P,sh,flagPIPE,b,QinflszMAX,Qpf,Qhc,dt):
#    sEST = s+(Qpf)*dt/(nf*Af*Df)
    sEST = s+Qpf*dt/(nf*Af*Df)
#    sEST = s
    Qavail = (s-sh)*nf*Af*Df/dt+Qpf+Qhc
    sEST = min(sEST,1.0)
    Qfs = min((Af*Kf*(hp+Df)*sEST**b)/Df,((s-sh)*nf*Df*Af)/dt+Qpf+Qhc)
    if flagPIPE == 0: #no pipe - restrict to the capacity of saturated zone
        Qfs = min(Qfs,(max((Dsz-hsz),0)*nsz*Af/dt+QinflszMAX+Qhc))
    #check if enough water is available
    Qfs = min(Qfs,Qavail)
    return Qfs

def cQet(s,Af,Df,nf,sh,ss,sw,Ew,Emax,Qpf,Qfs,Qhc,dt):
    sEST = s+Qpf*dt/(nf*Af*Df)
    sEST = min(sEST,1.0)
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
    sEST = s+Qpf*dt/(nf*Af*Df)
    sEST = min(sEST,1.0)
    if Dsz == 0:
        Qhc = 0.0
    else:
        if sEST<=ss:
            Qhc = 0.0
        elif sEST<sfc:
            Qhc = min((Af*Cr*(sEST-ss)*(sfc-sEST)),max((1.0-sEST)*Af*nf*Df/dt-Qpf,0),Af*hsz*nsz/dt)
            if Qhc<0.0:
                Qhc = 0.0
        else:
            Qhc = 0.0
    return Qhc

def cQpipe(hsz,hPipe,Af,nsz,Dsz,Qfs,Qhc,Qinflsz,dt):
    if hsz >= hPipe:
        Qpipe = max((hsz-hPipe)*Af*nsz/dt+Qfs-Qhc-Qinflsz,0) #CHECK!
    else: Qpipe = 0.0
    return Qpipe
    
def cQinflsz(hsz,hszP,Af,Dsz,nsz,Ks,Cs,P,flagLin,QinflszMAX,Qfs,Qhc,dt):
    if flagLin == 1: #lined
        Qinflsz = 0.0
    else:
        Qinflsz = min((Ks*(Af+Cs*P*hsz)),max((Af*nsz*hsz/dt+Qfs-Qhc),0))
#        if Qinflsz<0.0:
#            Qinflsz = 0.0
    Qinflsz = min(Qinflsz,QinflszMAX)
    return Qinflsz    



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
def regulaBIOR(V,Qin1,Qin2,Qout1,dt,kQ,expQ,width,hW,Ap): 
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
    H20 = biorHQ(Q20,kQ,expQ,width,hW)
    V20 = biorVH(H20,Ap)
    fQ20 = Q20/2.0+V20/dt-V/dt
    if (fQ20>0.0) & (Q20<Qupper): #check sign and assign
        Qupper = Q20
    if (fQ20<0.0) & (Q20>Qlower):
        Qlower = Q20
    while it<maxiter:
        if Q21 == Q20: # if the two boundaries are the same, change
            Q21 = Q21+1.0*tolQ*Q21
        H21 = biorHQ(Q21,kQ,expQ,width,hW)
        V21 = biorVH(H21,Ap)
        fQ21 = Q21/2.0+V21/dt-V/dt
        if (fQ21>0.0) & (Q21<Qupper):
            Qupper = Q21
        if (fQ21<0.0) & (Q21>Qlower):
            Qlower = Q21
        if Q21 == Q20: # if the two boundaries are the same, change - I think this is redundant 
            Q21 = Qlower+0.25*(Qupper+Qlower)
            H21 = biorHQ(Q21,kQ,expQ,width,hW)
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
            H22 = biorHQ(Q22,kQ,expQ,width,hW)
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
        H22 = biorHQ(Q22,kQ,expQ,width,hW)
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


##########################################################################################    
# bioretention!

def run(hp,Ap,flow,rain,QinP,P,QoverP,Cs,kWeir,expWeir,wWeir,hW,Kf,Af,Df,nf,s,hPipe,hsz,hszP,Dsz,nsz,dt,underdrain,ss,sfc,Ks,sh,sw,\
                   b,vPET,Ew,flagPIPE,flagLin,pd,np,dir,JobNo,JobName):
    vecHp = []
    vecQin = []
    vecQinfl = []
    vecQover = []
    vecQpf = []
    vecQinfp = []
    vecQfs = []
    vecQhc = []
    vecs = []
    vecQet = []
    vecQinflsz = []
    vecQpipe = []
    vecHsz = []
    vecSat = []
    QinflszMAX = cQinflszMAX(Ks,Af,Cs,P,Dsz,flagLin)
    for t in range(len(flow)):  
        routQ = flow[t] 
        Qrain = rain[t]
        Emax = vPET[t] #is in m/s
        Cr = 4*Emax/(2.5*((sfc-ss)**2)) #related to capillary rise
        # Inflow at current t
        Qinfl = routQ + Qrain######## LEAVE FOR BYPASS ##########
        Qin = routQ
#==============================================================================
#         POND
#==============================================================================
        Qpf = cQpf(hp,Ap,Kf,Af,Df,nf,s,hsz,Dsz,nsz,QinflszMAX,Qinfl,dt,underdrain)
        Qover = cQover(hp, Ap, kWeir, wWeir, expWeir, hW, Qinfl, Qpf, dt)
        Qinfp = cQinfp(hp,Ap,Ks,Cs,P,Af,Qinfl,Qpf,dt,Qover)
        Vcheck = hp*Ap+dt*(0.5*(QinP+Qinfl)-Qpf-Qinfp)
        if Vcheck>(hW*Ap):
            # there is overflow
            Qover = regulaBIOR(Vcheck,QinP,Qinfl,QoverP,dt,kWeir,expWeir,wWeir,hW,Ap)
        else:
            Qover = 0.0
        ### water balance ###
        hp = max(hp+dt/Ap*(Qinfl-Qover-Qpf-Qinfp),0.0)
                #adding check so hp becomes zero and not infinitesimally small
        if hp < 1E-3:
            hp = 0.0
#==============================================================================
#         FILTER
#==============================================================================
        Qhc = cQhc(s,Af,Df,nf,ss,sfc,Cr,hsz,nsz,Dsz,Qpf,dt)
        Qfs = cQfs(hp,s,Af,Df,nf,hsz,Dsz,nsz,Ks,Kf,Cs,P,sh,flagPIPE,b,QinflszMAX,Qpf,Qhc,dt)
        Qet = cQet(s,Af,Df,nf,sh,ss,sw,Ew,Emax,Qpf,Qfs,Qhc,dt)
        ### water balance ###
        s = min(max(s+dt/(Af*Df*nf)*(Qpf+Qhc-Qfs-Qet),sh),1.0)
        if s<0.999:
            vecSat.append('yes')
        else:
            vecSat.append('no')
#==============================================================================
#         SUBMERGED ZONE
#==============================================================================
        Qinflsz = cQinflsz(hsz,hszP,Af,Dsz,nsz,Ks,Cs,P,flagLin,QinflszMAX,Qfs,Qhc,dt)
        Qpipe = cQpipe(hsz,hPipe,Af,nsz,Dsz,Qfs,Qhc,Qinflsz,dt)
        ### water balance ###
        hsz = min(max(hsz+dt/(Af*nsz)*(Qfs-Qhc-Qinflsz-Qpipe),0.0),Dsz)
        if hsz < 1E-3:
            hsz = 0.0

        #save all for next time step
        QinP = Qin
        QoverP = Qover
        hpP = hp
        sP = s
        hszP = hsz
        
        #save all results
        vecQinfl.append(Qinfl)
        vecQin.append(Qin)
        vecQover.append(Qover)
        vecQpf.append(Qpf)
        vecQinfp.append(Qinfp)
        vecQfs.append(Qfs)
        vecQhc.append(Qhc)
        vecQet.append(Qet)
        vecQinflsz.append(Qinflsz)
        vecQpipe.append(Qpipe)
        vecHp.append(hpP)
        vecs.append(sP)
        vecHsz.append(hszP)


    thefile = open(dir+'/Hydro_Outputs/OUTPUTC2_'+JobName+'_'+str(JobNo)+'.txt', 'w')
    RESULT = ['t Qin Qinfl Qover Qpf Qinfp Qfs Qhc Qet Qinflsz Qpipe hp s hsz unsat']
    #RESULT = ['t Qin Qover Qpf Qinflp Qfs Qhc Qet Qinflsz Qpipe hp s hsz DELTAP DELTAF DELTAD']

    for r in range (len(flow)):
        RESULT.append(str(r*dt)+' '+str(vecQin[r])+' '+str(vecQinfl[r])+' '+str(vecQover[r])+' '+str(vecQpf[r])+
        ' '+str(vecQinfp[r])+' '+str(vecQfs[r])+' '+str(vecQhc[r])+' '+str(vecQet[r])+
        ' '+str(vecQinflsz[r])+' '+str(vecQpipe[r])+' '+str(vecHp[r])+' '+str(vecs[r])+' '+str(vecHsz[r])+' '+str(vecSat[r]))

    for item in RESULT:
        thefile.write("%s\n" % item)
    thefile.close()   
   
    return vecQin, vecQinfl, vecQover, vecQpf, vecQinfp, vecQfs, vecQhc, vecQet, vecQinflsz, vecQpipe, vecHp, vecs, vecHsz
