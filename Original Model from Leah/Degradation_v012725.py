
"""
Created on Sat May 30 11:22:10 2014

@author: Anja
"""
import numpy
import numpy as np  # Keep for compatibility

#==============================================================================
#       General function to set all values in a list or dict
#==============================================================================
def setall(d, keys, value):
    for k in keys:
        d[k] = value


#==============================================================================
#       Function to calculate Pe
#==============================================================================
def get_Pe(alfa, dz):
    Pe = dz/alfa
    return Pe

#==============================================================================
# Transport function returns:
# Vz - true velocity in vertical direction as linear interpolation of flows (m/s)
# R - retardation factor (-)
#==============================================================================
def transport(i,n,Qpf,Qfs,Qet,Qhc,CUTT,Abott,nf,vS,alfa,dz,fe,Kd,ro):    
    Vz = ((n-i)/(n+0.0)*(Qpf-Qet)+(i)/(n+0.0)*(Qfs-Qhc))/(Abott) 
    if Vz < CUTT:
        Vz = 0.0
    return Vz

#==============================================================================
#   Calculate Cp
#   uses Heun method, volatilization is included
#==============================================================================
def fcp(t, Ap, cp, hp, dt, cin, Qin, Qpf, Qover, Qinfp, Kvol):
    
    #Heun's Method
    # fC_o = -cp[t-1]*(hp[t]-hp[t-1])/(dt*hp[t-1]) + cin[t-1]*Qin[t-1]/(Ap*hp[t-1]) - cp[t-1]*(Qpf[t-1]+Qover[t-1]+Qinfp[t-1])/(Ap*hp[t-1]) - Kvol*cp[t-1]
    # C_o = cp[t-1]+dt*fC_o
    # fC_1 = -C_o*(hp[t+1]-hp[t])/(dt*hp[t]) + cin[t]*Qin[t]/(Ap*hp[t]) - C_o*(Qpf[t]+Qover[t]+Qinfp[t])/(Ap*hp[t])- Kvol*C_o
    # conc = cp[t-1] + dt*(fC_o + fC_1)/2
    # Vol_value = dt*(Kvol*cp[t-1]+Kvol*C_o)/2
    
    #Backwards Time
    conc = cp[t-1]+ dt/(Ap*hp[t-1])*(-Ap*cp[t-1]*(hp[t]-hp[t-1])/dt + cin[t-1]*Qin[t-1]- cp[t-1]*(Qpf[t-1]+Qover[t-1]+Qinfp[t-1]) - Ap*hp[t-1]*Kvol*cp[t-1])
    Vol_value = dt*Kvol*cp[t-1]

    return conc, Vol_value
#==============================================================================
#   Set of functions to calculate Cf at different i's
#       format: delta_<d2c/dx2 differencing type>_<i location>
#       where back is backwards, cent is central
#==============================================================================

#------------------------------------------------------------------------------
#   central differencing
#------------------------------------------------------------------------------
def delta_cent_i0_1(t, ro, fe, Kd, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    delta = (cp-cf[i])*(nf*s[t-1]+ro*fe*Kd)/dt
    return delta

def delta_cent_i1_1(t, ro, fe, Kd, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_for = cf[i+1]
    cf_mid = cf[i]
    cf_back = cf[i]

    delta = numpy.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i+1]-q[i])/(2*dz)*(cf[i+1]-cf[i])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta


def delta_cent_i2ton_1(t, ro, fe, Kd, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_for = cf[i+1]
    cf_mid = cf[i]
    cf_back = cf[i-1]

    delta = numpy.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i+1]-q[i-1])/(2*dz)*(cf[i+1]-cf[i-1])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta

def delta_cent_i1_t1_1(t, ro, fe, Kd, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_for = cf[i+1]
    cf_mid = cf[i]
    cf_back = cf[i]

    delta = numpy.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i+1]-q[i])/(2*dz)*(cf[i+1]-cf[i])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta


def delta_cent_i2ton_t1_1(t, ro, fe, Kd, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_for = cf[i+1]
    cf_mid = cf[i]
    cf_back = cf[i-1]

    delta = numpy.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i+1]-q[i-1])/(2*dz)*(cf[i+1]-cf[i-1])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta

def delta_cent_in_1(t, ro, fe, Kd, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_mid = cf[i]
    cf_back = cf[i-1]
    if hsz < hPipe:
        cf_for = cf[i]
    else:
        cf_for = cS

    delta = numpy.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i]-q[i-1])/(2*dz)*(cf_for-cf[i-1])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta

def delta_cent_in_t1_1(t, ro, fe, Kd, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_mid = cf[i]
    cf_back = cf[i-1]
    if hsz < hPipe:
        cf_for = cf[i]
    else:
        cf_for = cS

    delta = numpy.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*q[i]*(alfa-dz/2+dt/2*q[i])*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i]-q[i-1])/(2*dz)*(cf_for-cf[i-1])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta

#==============================================================================
#   Calculate cS
#==============================================================================
def fcS(t, np, nsz, hsz, Asz, Dsz, cS, dt, ro, fe, Kd, cfn, Qfs, Qhc, Qpipe, Qinfsz, skS_tminus1, sekS_tminus1, seS_tminus1, alfak, Bio):
    V_l_tminus1 = nsz*hsz[t-1]*Asz*1000 #L
    V_l_t = nsz*hsz[t]*Asz*1000
    V_s = Dsz*Asz*1000 #L
    if hsz[t-1] > 0.0:
        concSZ = numpy.float64(cS + dt/(nsz*Asz*hsz[t-1]+ro*Asz*fe*Kd*hsz[t-1])*(-(hsz[t]-hsz[t-1])/dt*(nsz*Asz*cS)-Asz*hsz[t-1]*alfak*ro*(sekS_tminus1-skS_tminus1)
                            +cfn*Qfs-cS*(Qhc+Qpipe+Qinfsz)-Bio*cS*hsz[t-1]*Asz*nsz))
        delta_seS = fe*Kd*(concSZ-cS)*ro*V_s
        delta_skS = dt*alfak*(sekS_tminus1-skS_tminus1)*ro*hsz[t-1]*Asz*1000 #mg
        biodeg = Bio*cS*dt*V_l_tminus1 #mg

        #check - is concSZ less than zero? if so, need to adjust biodeg or sk
        if concSZ < 0:
            mass_error = abs(concSZ)*V_l_tminus1
            if delta_skS <= 0:
                if mass_error > biodeg:
                    print("Error at t =", t, ": more mass error than accounted for")
                else: #mass_error <= biodeg
                    biodeg = biodeg - mass_error
                    
            else: #delta_skS > 0
                if mass_error > (delta_skS + biodeg):
                    print("Error at t =", t, ": more mass error than accounted for") 
                elif alfak < Bio: #biodeg takes precedence                    
                    if delta_skS >= mass_error:
                        biodeg = biodeg - (mass_error - delta_skS)
                        delta_skS = 0.0
                    else: #mass_error < delta_skS
                        delta_skS = delta_skS - mass_error
                    
                else: #alfak > Bio, sk takes precedence
                    if mass_error >= biodeg:
                        delta_skS = delta_skS - (mass_error - biodeg)
                        biodeg = 0.0
                    else: #mass_error < biodeg
                        biodeg = biodeg - mass_error
                    
            concSZ = numpy.float64(cS + dt/((nsz*Asz*hsz[t-1]+ro*Asz*fe*Kd*hsz[t-1])*1000)*(-(hsz[t]-hsz[t-1])/dt*(nsz*Asz*cS)*1000
                                +cfn*Qfs*1000-cS*(Qhc+Qpipe+Qinfsz)*1000-biodeg/dt-delta_skS/dt))
            delta_seS = fe*Kd*(concSZ-cS)*ro*V_s
        else:
            pass
        skS = skS_tminus1 + delta_skS/(ro*V_s)
        seS = seS_tminus1 + delta_seS/(ro*V_s)                
               
                                                           
    else:
        concSZ = 0.0
        biodeg = 0.0
        skS = skS_tminus1
        seS = seS_tminus1
        delta_skS = 0.0
    return concSZ, skS, seS, biodeg, delta_skS
                    
#==============================================================================
#   Check sk
#==============================================================================
def check_sk(dt,t, dz, nf, s, Af, alfak, kdeg, cf_tminus1, cf_t, ro, fe, Kd, qin, cin, qout, cout, sk_tminus1, sek_tminus1, se_tminus1):
# Mass available = Mass In - Mass Instantaneously Sorbed - Mass Reacted if 
# reaction is faster than alfa-k
    V_l_tminus1 = nf*s[t-1]*Af*dz*1000 #volume of water in one spatial step in L 
    V_l_t = nf*s[t]*Af*dz*1000
    V_s = Af*dz*1000 #volume of solid in one spatial step in L
    
    delta_sk = dt*alfak*(sek_tminus1-sk_tminus1)*ro*V_s #mg
    biodeg = kdeg*cf_tminus1*dt*V_l_tminus1 #mg
    
    #add in finishing calculation of cf_t here
    conc = cf_t - dt/(nf*s[t-1]+ro*fe*Kd)*(delta_sk/(dt*V_s)+biodeg*nf*s[t-1]/(dt*V_l_tminus1))
    delta_se = fe*Kd*(conc-cf_tminus1)*ro*V_s #mg
    
    if conc < 0:
        #check how much mass was used over what's available
        mass_error = abs(cf_t)*V_l_tminus1
        if delta_sk <= 0:
            if mass_error > biodeg:
                print("Error at t =", t, ": more mass error than accounted for")
            else: #mass_error <= biodeg
                biodeg = biodeg - mass_error

        else: #delta_sk > 0
            if mass_error > (biodeg + delta_sk):
                print("Error at t =", t, ": more mass error than accounted for") 
            elif alfak < kdeg: #biodeg takes precedence                    
                if delta_sk >= mass_error:
                    biodeg = biodeg - (mass_error - delta_sk)
                    delta_sk = 0.0
                else: #mass_error < delta_sk
                    delta_sk = delta_sk - mass_error
                
            else: #alfak > kdeg, sk takes precedence
                if mass_error >= biodeg:
                    delta_sk = delta_sk - (mass_error - biodeg)
                    biodeg = 0.0
                else: #mass_error < biodeg
                    biodeg = biodeg - mass_error
        conc = cf_t - dt/(nf*s[t-1]+ro*fe*Kd)*(delta_sk/(dt*V_s)+biodeg*nf*s[t-1]/(dt*V_l_tminus1))
        delta_se = fe*Kd*(conc-cf_tminus1)*ro*V_s #mg

    else: #conc > 0
        pass
    cf_t = conc
    sk = sk_tminus1 + delta_sk/(ro*V_s)                
    se = se_tminus1 + delta_se/(ro*V_s)      
    
    return sk, se, cf_t, biodeg, delta_se, delta_sk

#==============================================================================
# Define run function
#==============================================================================
def run(contaminant,np,n,dt,dz,Abott,hPipe,Kd,Bio,fe,alfak,Kvol,Imax,Km,CPUmin,nf,s,
        alfa,ro,nsz,Dsz,cp,cftemp,sktemp,setemp,cS,sKS,cin,max_cin,Ap,A_root,cpBack, cBack, skBack, tau, Dm, dir):

    #import hydraulics model data
    Qin = []
    Qinfl = []
    Qover = []
    Qpf = []
    Qinfp = []
    Qfs = []
    Qet = []
    s = []
    hp = []
    hsz = []
    Qpipe = []
    Qinfsz = []
    Qhc = []
    BioDeg = []
    PlantUptake = []
    Vol = []


    filename = open(dir+'OUTPUTC2.txt','r')
    rows = filename.readlines()[1:]
    for line in rows:
        data = line.split()
        Qin.append(float(data[1]))
        Qinfl.append(float(data[2]))
        Qover.append(float(data[3]))
        Qpf.append(float(data[4]))
        Qinfp.append(float(data[5]))
        Qfs.append(float(data[6]))
        Qhc.append(float(data[7]))
        Qet.append(float(data[8]))
        s.append(float(data[12]))
        hp.append(float(data[11]))
        hsz.append(float(data[13]))
        Qpipe.append(float(data[10]))
        Qinfsz.append(float(data[9]))
    filename.close()

#==============================================================================
# Cutting out values of flow more than 3 order of magnitude lower than maximum flow
# this speeds up calculations substantially and makes minimal impact on out values
#==============================================================================
    CUTT1=max(Qfs)
    CUTT=10**((numpy.log10(CUTT1/Abott))-3)
    
    #set up array structures for degradation model
    sekList = []
    skList = []
    seList = []
    cfList = []
    qList = []
    sekS = []
    seS = []
    delta_skSList = []
    delta_skList = []
    delta_seList = []
    check_se_count = 0

#==============================================================================
#   check for instantaneous sorption
#==============================================================================
    if dt > 0.8*1/alfak:
        alfak = 0.0
        fe = 1.0
        #all soil sites are prone to instantaneous sorption, no kinetic sorption occurs
        print("Only Instantaneous Sorption - "+contaminant)
   
#==============================================================================
#   calculate everything at t = 0
#==============================================================================
    t = 0
    #POND
    Vol_value = 0.0
    if hp[t] == 0 and Qinfl[t] > 0:
        cpond = (cin[t]*Qin[t])/Qinfl[t] #Qinfl = Qin + Qrain
    elif hp[t] == 0 and Qinfl[t] <= 0:
        cpond = 0.0
    else:
        cpond = cpBack
    cp.append(numpy.float64(cpond))
    
    #FILTER
    sek = []
    sk = []
    se = []
    cf = []
    qL = []
    bioFilt = []
    Uptake = []
    delta_sk_set = []
    delta_se_set = []
    for i in range(n+1): #where i=0 is pond-filter interface and i=n is filter-SZ interface
        # getting transport data values    
        q = transport(i,n,Qpf[t],Qfs[t],Qet[t],Qhc[t],CUTT,Abott,nf,s[t],alfa,dz,fe,Kd,ro)  
        qL.append(numpy.float64(q))

        if i > 0:
            sek.append(numpy.float64((1-fe)*Kd*cftemp[i]))
            se.append(numpy.float64(setemp[i]))
            sk.append(numpy.float64(sktemp[i]))

        else:
            sek.append(0.0)
            se.append(0.0)
            sk.append(0.0)
        cf.append(numpy.float64(cftemp[i]))
        Uptake_value = 0.0
        delta_sk_set.append(0.0)
        delta_se_set.append(0.0)
    
    #SUBMERGED ZONE
    if hsz[t] == 0:
        cS.append(0.0)
    else:
        cS.append(cBack)
    sKS.append(skBack)
    sekS.append(numpy.float64((1-fe)*Kd*cS[t]))
    seS.append(numpy.float64(fe*Kd*cS[t]))
    bioSZ = 0.0
            
    sekList.append(sek)
    skList.append(sk)
    seList.append(se)
    cfList.append(cf)
    qList.append(qL)
    delta_skSList.append(0.0)
    delta_skList.append(delta_sk_set)
    delta_seList.append(delta_se_set)
    BioDeg.append(sum(bioFilt)+bioSZ)
    Vol.append(Vol_value*Ap*hp[t]*1000) #mg
    PlantUptake.append(sum(Uptake))
    
#==============================================================================
#   Decide which functions to use based on Pe
#==============================================================================
    delta_fcns1 = {0: delta_cent_i0_1, 1: delta_cent_i1_1, n: delta_cent_in_1}
    setall(delta_fcns1, range(2,n), delta_cent_i2ton_1)
    delta_fcns1_t1 = {0: delta_cent_i0_1, 1: delta_cent_i1_t1_1, n: delta_cent_in_t1_1}
    setall(delta_fcns1_t1, range(2,n), delta_cent_i2ton_t1_1)
#==============================================================================
#   calculate everything at t = 1
#==============================================================================
    t = 1
    #POND
    if hp[t] == 0 and Qinfl[t] > 0:
        cpond = cin[t]*Qin[t]/Qinfl[t]
        Vol_value = 0.0
    elif hp[t] == 0 and Qinfl[t] <= 0:
        cpond = 0.0
        Vol_value = 0.0
    elif hp[t-1] == 0 and hp[t] > 0 and Qinfl[t-1] > 0:
        cpond = cin[t-1]*Qin[t-1]/Qinfl[t-1]
        Vol_value = 0.0
    elif hp[t-1] == 0 and hp[t] > 0 and Qinfl[t-1] <= 0:
        cpond = 0.0
        Vol_value = 0.0
    else:
        cpond, Vol_value = fcp(t, Ap, cp, hp, dt, cin, Qin, Qpf, Qover, Qinfp, Kvol)
    if cpond <= 0.0:
        cpond = 0.0
    cp.append(numpy.float64(cpond))
    Vol.append(Vol_value*Ap*hp[t]*1000) #mg
    
    #FILTER
    sek = []
    sk = []
    se = []
    cf = []
    qL = []
    delta_sk_set = []
    delta_se_set = []
    bioFilt = []
    Uptake = []
    for i in range(n+1): #where i=0 is pond-filter interface and i=n is filter-SZ interface
        # getting transport data values    
        q = transport(i,n,Qpf[t],Qfs[t],Qet[t],Qhc[t],CUTT,Abott,nf,s[t],alfa,dz,fe,Kd,ro)  
        qL.append(numpy.float64(q))

        fcn = delta_fcns1_t1[i]
        delta = fcn(t, ro, fe, Kd, np, i, nf, s, cp[t], cfList[t-1], cS[t-1], dt, dz, qList[t-1], alfa, hsz[t-1], hPipe, tau, Dm)

        conc = cfList[t-1][i]+dt/(nf*s[t-1]+ro*fe*Kd)*delta
        
#==============================================================================
#           Account for Sorption & Biodegradation
#==============================================================================               
        if i > 0:
            sk_value, se_value, conc, biodeg_value, delta_se, delta_sk = check_sk(dt,t, dz, nf, s, Abott, alfak, Bio, cfList[t-1][i], conc, ro, fe, Kd, qList[t-1][i-1],
                          cfList[t-1][i-1], qList[t-1][i], cfList[t-1][i], skList[t-1][i], sekList[t-1][i], seList[t-1][i])
            sek_value = (1-fe)*Kd*conc #mg/kg

        else:
            sk_value = 0.0
            se_value = 0.0
            sek_value = 0.0
            biodeg_value = 0.0
            delta_se = 0.0
            delta_sk = 0.0
            
        if sek_value < 0:
            sek_value = 0.0
                    
        if sk_value <= 0.0:
            conc = conc + abs(sk_value)*ro/(nf*s[t-1])          
            sk_value = 0.0
            
        if se_value <= 0.0:
            se_value = 0.0
        
        sk.append(sk_value)
        sek.append(sek_value)
        se.append(se_value)
        bioFilt.append(biodeg_value) #mg
        delta_sk_set.append(delta_sk)
        delta_se_set.append(delta_se)

#=============================================================================
#           Plant Uptake for Phosphorus
#=============================================================================
        denom = Km+conc-CPUmin
        if contaminant == "SRP" and i > 0 and denom != 0 and conc > 0:
            Uptake_value = Imax*(conc-CPUmin)/(Km+conc-CPUmin)*(A_root/n)*dt #mg
            if Uptake_value < 0.0:
                Uptake_value = 0.0
            conc = conc - Uptake_value/(nf*s[t-1]*Abott*dz*1000) #mg/L
            if conc <= 0.0:
                Uptake_value = Uptake_value - abs(conc)*nf*s[t-1]*Abott*dz*1000 #mg
                conc = 0.0
        else:
            Uptake_value = 0.0
        Uptake.append(Uptake_value)

#==============================================================================
#  save filter concentration 
#==============================================================================
                
        cf.append(numpy.float64(conc))
    #SUBMERGED ZONE

    concSZ, skS_value, seS_value, bioSZ, delta_skS = fcS(t, np, nsz, hsz, Abott, Dsz, cS[t-1], dt, ro, fe, Kd, cfList[t-1][n], Qfs[t-1], Qhc[t-1], Qpipe[t-1], Qinfsz[t-1],
                 sKS[t-1], sekS[t-1], seS[t-1], alfak, Bio)         

    if skS_value < 0.0:
            if hsz[t-1] > 0:
                concSZ = concSZ + abs(skS_value)*ro*Abott*Dsz*1000/(Abott*hsz[t-1]*nsz*1000)
            else:
                concSZ = concSZ + abs(skS_value)*ro*Abott*Dsz*1000/(Abott*hsz[t]*nsz*1000)
            skS_value = 0.0
        
    if seS_value < 0.0:
        seS_value = 0.0
        
    if concSZ < 0.0:
        concSZ = 0.0
    
    cS.append(numpy.float64(concSZ))
    sekS.append(numpy.float64((1-fe)*Kd*cS[t]))
    seS.append(seS_value)
    sKS.append(skS_value)
    sekList.append(sek)
    skList.append(sk)
    seList.append(se)
    cfList.append(cf)
    qList.append(qL)
    delta_skSList.append(delta_skS)
    delta_seList.append(delta_se_set)
    delta_skList.append(delta_sk_set)
    BioDeg.append(sum(bioFilt)+bioSZ)
    Vol.append(Vol_value*Ap*hp[t-1]*1000) #mg
    PlantUptake.append(sum(Uptake))

#    for t in range(2,64):    
    for t in range(2,len(Qfs)):
        sek = []
        sk = []
        se = []
        cf = []
        qL = []
        bioFilt = []
        Uptake = []
        delta_se_set = []
        delta_sk_set = []

#==============================================================================
#         Pond concentration calculation - instantaneous mixing
#==============================================================================

        if hp[t] == 0 and Qinfl[t] > 0:
            cpond = cin[t]*Qin[t]/Qinfl[t]
            Vol_value = 0.0
        elif hp[t] == 0 and Qinfl[t] <= 0:
            cpond = 0.0
            Vol_value = 0.0
        elif hp[t-1] == 0 and hp[t] > 0 and Qinfl[t-1] > 0:
            cpond = cin[t-1]*Qin[t-1]/Qinfl[t-1]
            Vol_value = 0.0
        elif hp[t-1] == 0 and hp[t] > 0 and Qinfl[t-1] <= 0:
            cpond = 0.0
            Vol_value = 0.0
        else:
            cpond, Vol_value = fcp(t, Ap, cp, hp, dt, cin, Qin, Qpf, Qover, Qinfp, Kvol)
        if cpond <= 0.0:
            cpond = 0.0
        cp.append(numpy.float64(cpond))
        Vol.append(Vol_value*Ap*hp[t]*1000) #mg
    
#==============================================================================
# Starting spatial discretization, calculating q and R
#==============================================================================
        for i in range(n+1): #where i=0 is pond-filter interface and i=n is filter-SZ interface
        # getting transport data values    
            q = transport(i,n,Qpf[t],Qfs[t],Qet[t],Qhc[t],CUTT,Abott,nf,s[t],alfa,dz,fe,Kd,ro)  
            qL.append(numpy.float64(q))
        
                
#==============================================================================
#          CALCULATE CONCENTRATION IN FILTER ZONE
# Depending on Peclet number (using central or upwing differencing)
# doing transport with estimated sorption calculation
# conc - estimated pollutant concentration in water at time point t
#==============================================================================
            fcn = delta_fcns1[i]
            delta = fcn(t, ro, fe, Kd, np, i, nf, s, cp[t], cfList[t-1], cS[t-1], dt, dz, qList[t-1], alfa, hsz[t-1], hPipe, tau, Dm)

                
#check that conc is not above maximum (influent maximum)
#find max conc for this storm event
            conc = cfList[t-1][i]+dt/(nf*s[t-1]+ro*fe*Kd)*delta

#==============================================================================
#           Account for Sorption & Biodegradation
#==============================================================================               
            if i > 0:
                sk_value, se_value, conc, biodeg_value, delta_se, delta_sk = check_sk(dt,t, dz, nf, s, Abott, alfak, Bio, cfList[t-1][i], conc, ro, fe, Kd, qList[t-1][i-1],
                          cfList[t-1][i-1], qList[t-1][i], cfList[t-1][i], skList[t-1][i], sekList[t-1][i], seList[t-1][i])
                sek_value = (1-fe)*Kd*conc #mg/kg

            else:
                sk_value = 0.0
                se_value = 0.0
                sek_value = 0.0
                biodeg_value = 0.0
                delta_se = 0.0
                delta_sk = 0.0
                
            if sek_value < 0:
                sek_value = 0.0
                        
            if sk_value <= 0.0:
                conc = conc + abs(sk_value)*ro/(nf*s[t-1])           
                sk_value = 0.0
            
            if se_value <= 0.0:
                se_value = 0.0
            
            sk.append(sk_value)
            sek.append(sek_value)
            se.append(se_value)
            bioFilt.append(biodeg_value) #mg
            delta_se_set.append(delta_se)
            delta_sk_set.append(delta_sk)


#=============================================================================
#           Plant Uptake for Phosphorus
#=============================================================================
            denom = Km+conc-CPUmin
            if contaminant == "SRP" and i > 0 and denom != 0 and conc > 0:
                Uptake_value = Imax*(conc-CPUmin)/(Km+conc-CPUmin)*(A_root/n)*dt #mg
                if Uptake_value < 0.0:
                    Uptake_value = 0.0
                conc = conc - Uptake_value/(nf*s[t-1]*Abott*dz*1000) #mg/L
                if conc <= 0.0:
                    Uptake_value = Uptake_value - abs(conc)*nf*s[t-1]*Abott*dz*1000 #mg
                    conc = 0.0
            else:
                Uptake_value = 0.0
            Uptake.append(Uptake_value)

#==============================================================================
#  save filter concentration 
#==============================================================================
            if conc < 0:
                conc = 0.0
            cf.append(numpy.float64(conc))
                

#==============================================================================
#       CALCULATE CONCENTRATION IN SUBMERGED ZONE
#==============================================================================

        concSZ, skS_value, seS_value, bioSZ, delta_skS = fcS(t, np, nsz, hsz, Abott, Dsz, cS[t-1], dt, ro, fe, Kd, cfList[t-1][n], Qfs[t-1], Qhc[t-1], Qpipe[t-1], Qinfsz[t-1],
                     sKS[t-1], sekS[t-1], seS[t-1], alfak, Bio)         
    
        if skS_value < 0.0:
            if hsz[t-1] > 0:
                concSZ = concSZ + abs(skS_value)*ro*Abott*Dsz*1000/(Abott*hsz[t-1]*nsz*1000)
            else:
                concSZ = concSZ + abs(skS_value)*ro*Abott*Dsz*1000/(Abott*hsz[t]*nsz*1000)
            skS_value = 0.0
        
        if seS_value < 0.0:
            seS_value = 0.0

        if concSZ < 0.0:
            concSZ = 0.0
        
        cS.append(numpy.float64(concSZ))
        sekS.append(numpy.float64((1-fe)*Kd*cS[t]))
        seS.append(seS_value)
        sKS.append(skS_value)
        sekList.append(sek)
        skList.append(sk)
        seList.append(se)
        cfList.append(cf)
        qList.append(qL)
        delta_skSList.append(delta_skS)
        delta_skList.append(delta_sk_set)
        delta_seList.append(delta_se_set)
        BioDeg.append(sum(bioFilt)+bioSZ)
        Vol.append(Vol_value*Ap*hp[t-1]*1000) #mg
        PlantUptake.append(sum(Uptake))
    
    if check_se_count > 0:        
        print("Times check_se function was used: ", check_se_count)
    
    return cp, cS, sKS, seS, sekS, sekList, skList, seList, cfList, qList, BioDeg, Vol, PlantUptake

