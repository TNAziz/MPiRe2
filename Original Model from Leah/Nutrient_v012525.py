
"""
Created on Sat May 30 11:22:10 2014

@author: Anja
"""
#==============================================================================
#       General function to set all values in a list or dict
#==============================================================================
def setall(d, keys, value):
    for k in keys:
        d[k] = value


#==============================================================================
#       Function to calculate Pe
#==============================================================================
def get_Pe(q, D, dz):
    if D > 0:
        Pe = q*dz/D
    else:
        Pe = 100
    return Pe

#==============================================================================
# Transport function returns:
# Vz - true velocity in vertical direction as linear interpolation of flows (m/s)
# R - retardation factor (-)
#==============================================================================
def transport(i,n,vQpf,vQet,vQfs,vQhc,CUTT,Abott):    
    Vz = ((n-i)/(n+0.0)*(vQpf-vQet)+(i)/(n+0.0)*(vQfs-vQhc))/(Abott) 
    if Vz < CUTT:
        Vz = 0.0
    return Vz

#==============================================================================
#   Set of functions to calculate Cp
#==============================================================================

def fcp(t, Ap, cp, hp, dt, cin, Qin, crain, Qrain, Qpf, Qover, Qinfp, R): #R in mg
    #Heun's Method    
    # fC_o = -cp[t-1]*(hp[t]-hp[t-1])/dt/hp[t-1] + (cin[t-1]*Qin[t-1]+crain*Qrain[t-1])/(Ap*hp[t-1]) - cp[t-1]*(Qpf[t-1]+Qover[t-1]+Qinfp[t-1])/(Ap*hp[t-1]) + R/(dt*hp[t-1]*Ap*1000)
    # C_o = cp[t-1]+dt*fC_o
    # fC_1 = -C_o*(hp[t+1]-hp[t])/dt/hp[t] + (cin[t]*Qin[t]+crain*Qrain[t])/(Ap*hp[t]) - C_o*(Qpf[t]+Qover[t]+Qinfp[t])/(Ap*hp[t]) + R/(dt*hp[t-1]*Ap*1000)
    # conc = cp[t-1] + dt*(fC_o + fC_1)/2
    
    #Backwards Time
    conc = cp[t-1]+ dt/(Ap*hp[t-1])*(-Ap*cp[t-1]*(hp[t]-hp[t-1])/dt + cin[t-1]*Qin[t-1]- cp[t-1]*(Qpf[t-1]+Qover[t-1]+Qinfp[t-1]))
    return conc

#==============================================================================
#   Set of functions to calculate Csz (cS)
#==============================================================================
def fcs(t, cs_a, dt, nsz, Abott, hsz, cf, Qfs, Qhc, Qpipe, Qinfsz): 
    cs = cs_a + (dt/(nsz*Abott*hsz[t-1]))*(-(hsz[t]-hsz[t-1])/dt*(nsz*Abott*cs_a)+cf*Qfs-cs_a*(Qhc+Qpipe+Qinfsz))
   
    return cs #mg/L


#==============================================================================
#   Set of functions to calculate Cf at different i's
#       format: delta_<d2c/dx2 differencing type>_<i location>_<Pe condition>
#       where back is backwards, cent is central; Pe <= 2 is #1, Pe > 2 is #2
#==============================================================================
#------------------------------------------------------------------------------
#   central differencing
#------------------------------------------------------------------------------
def delta_cent_i0_1(t, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    delta = (cp-cf[i])*(nf*s[t-1])/dt
    return delta

def delta_cent_i1_1(t, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_for = cf[i+1]
    cf_mid = cf[i]
    cf_back = cf[i]

    delta = np.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i+1]-q[i])/(2*dz)*(cf[i+1]-cf[i])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))


    return delta

def delta_cent_i2ton_1(t, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_for = cf[i+1]
    cf_mid = cf[i]
    cf_back = cf[i-1]

    delta = np.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i+1]-q[i-1])/(2*dz)*(cf[i+1]-cf[i-1])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta

def delta_cent_in_1(t, np, i, nf, s, cp, cf, cS, dt, dz, q, alfa, hsz, hPipe, tau, Dm):
    cf_mid = cf[i]
    cf_back = cf[i-1]
    if hsz < hPipe:
        cf_for = cf[i]
    else:
        cf_for = cS

    delta = np.float64(-nf*cf[i]*(s[t]-s[t-1])/dt+s[t-1]*nf*(tau*Dm + alfa*q[i]-dz/2*q[i]+dt/2*q[i]**2)*((cf_for-2*cf_mid+cf_back)/dz**2)
                +s[t-1]*nf*(alfa-dz/2+q[i]*dt)*(q[i]-q[i-1])/(2*dz)*(cf_for-cf[i-1])/(2*dz)-q[i]*(cf[i]-cf[i-1])/(dz)-cf[i]*(q[i]-q[i-1])/(dz))

    return delta


#==============================================================================
# Check whether calculation of Cf matches reality
#==============================================================================

def check_R(conc, R, V_l): #only works for non-sorption, R must have units of mg
    if conc <= 0 and R < 0:
        R = R + abs(conc)*V_l
        conc = 0.0
    return conc, R

def check_sorp(conc, sk, Rr, Rs, V_l, V_s, ro, t): #R must have units of mg, Rr = reacted, Rs = sorbed
    if conc < 0:
        mass_error = abs(conc)*V_l
        if Rr < 0:
            if Rs >= 0: #desorption dominates
                if mass_error > abs(Rr):
                    print("Error at t =", t, ": more mass error than accounted for")
                else:
                    Rr = Rr + mass_error
                    conc = 0.0
            else: #Rs < 0, adsorption dominates 
                if mass_error > abs(Rr+Rs):
                    print("Error at t =", t, ": more mass error than accounted for")
                elif mass_error < abs(Rs):
                    Rs = Rs + mass_error
                    conc = 0.0
                    sk = sk - mass_error/(V_s*ro)
                elif mass_error < abs(Rr):
                    Rr = Rr + mass_error
                    conc = 0.0
                else: #both are less than mass_error
                    Rs = Rs + mass_error - Rr
                    sk = sk - (mass_error - Rr)/(V_s*ro)
                    Rr = 0.0
                    conc = 0.0
        else: #Rr > 0
            if Rs > 0:
                print("Error at t =", t, ": more mass error than accounted for")
            else: #Rs < 0
                if mass_error > abs(Rs):
                    print("Error at t =", t, ": more mass error than accounted for")
                else:
                    Rs = Rs + mass_error
                    conc = 0.0
                    sk = sk - mass_error/(V_s*ro)
                    
    return conc, Rr, Rs, sk

#==============================================================================
#   Defining Reaction Terms
#==============================================================================
#PONDING
def fRp_no3(k_denit_pz, K_o2, cp_o2, cp_doc, bDOCd_pz, dt, Kbdoc, cp_no3, hp):
#denitrification
    if hp > 0 and cp_o2 > 0:
        R = -k_denit_pz*(K_o2/(K_o2*cp_o2))*((cp_doc+bDOCd_pz*dt)/(cp_doc+bDOCd_pz*dt+Kbdoc))*cp_no3
    else: R = 0.0
    return R #units of mg/L*s

#FILTER & SUBMERGED ZONE
def fRf_o2(i, C_o2_tminus1, C_nh4_iminus1, k_o2, k_nit, root_radius, lamda, C_o2_root, V_l):
    #nitrification
    R_o2 = -k_o2*C_o2_tminus1 - 2*k_nit*C_nh4_iminus1
    
    #plant uptake
    if C_o2_tminus1 > C_o2_root:
        PU = lamda*(C_o2_root-C_o2_tminus1)/root_radius
    else:
        PU = 0.0
    if i == 0:
        R = 0
    else:
        R = R_o2 + PU
    return R #units of mg/L*s

def fRf_nh4(i, C_nh4, k_nit, Fm_nh4, Km_nh4, A_root, V_l):
    #nitrification
    R_nit = - k_nit*C_nh4
    
    #plant uptake
    PU = - (Fm_nh4*C_nh4/(Km_nh4 + C_nh4))*A_root/(V_l)
    
    if i == 0:
        R = 0
    else:
        R = R_nit+PU
    return R #units of mg/L*s

def fRf_no3(i, C_nh4_tminus1, k_nit, c_o2_i, s, K_o2, c_doc_tminus1, bDOCd, dt, KbDOC, k_denit, c_no3_tminus1, Fm_no3, Km_no3, A_root,V_l):
    #nitrification
    R_nit = k_nit*C_nh4_tminus1
    
    #denitrification
    if c_o2_i > 0 and s > 0:
        Of = K_o2/(K_o2+c_o2_i)
        bDOCf = (c_doc_tminus1 + bDOCd*dt)/(c_doc_tminus1 + bDOCd*dt + KbDOC)
        R_denit = -k_denit*Of*bDOCf*c_no3_tminus1
    else:
        R_denit = 0.0
    
    #plant uptake
    PU = -(Fm_no3*c_no3_tminus1/(Km_no3 + c_no3_tminus1))*A_root/V_l
    
    if i == 0:
        R = 0
    else:
        R = R_nit + R_denit + PU
    return R #units of mg/L*s
    
def fRf_doc(i, C_doc_tminus1, k_doc):
    if i == 0:
        R = 0
    else:
        R = -k_doc*C_doc_tminus1
    
    return R #units of mass/volume*time

def fbDOCd(i,bDOCd):
    if i == 0:
        R = 0.0
    else:
        R = bDOCd
    return R #units of mass/volume*time

def fsorp(k_ads, k_des, cl, cs, V_l, V_s, ro, i):
    if i > 0:
        R_ads = -k_ads*cl*V_l
        R_des = k_des*cs*V_s*ro
        R = R_ads+R_des
    else:
        R = 0.0
    return R #units of mg/s

#==============================================================================
# Define run function
#==============================================================================
def run(np,n,dt,dz,Abott,hPipe,fe,nf,s,ro,nsz,Dsz,cin_o2, cin_nh4, cin_no3, cin_doc, crain_o2, max_o2, max_nh4, max_no3, max_doc,Ap,A_root, cBack_o2, cBack_nh4, cBack_no3, cBack_doc, \
        skBack_doc, skBack_nh4, cSBack_o2, cSBack_nh4, cSBack_no3, cSBack_doc, skSBack_nh4, skSBack_doc, D_o2, D_nh4, D_no3, D_doc, k_denit_pz, K_o2, k_o2, bDOCd_pz, bDOCd, KbDOC,\
            Fm_no3, Km_no3, k_nit, k_denit, Fm_nh4, Km_nh4, kads_nh4, kdes_nh4,k_doc,kads_doc, kdes_doc, lamda, c_o2_root, alfa, tau, cpBack_o2, cpBack_nh4, cpBack_no3, cpBack_doc, root_radius, dir, JobNo, JobName):

    #import hydraulics model data
    Qin = []
    Qinfl = []
    Qover = []
    Qpf = []
    Qinfp = []
    Qet = []
    Qfs = []
    s = []
    hp = []
    hsz = []
    Qpipe = []
    Qinfsz = []
    Qhc = []


    filename = open(dir+'/Hydro_Outputs/OUTPUTC2_'+JobName+'_'+str(JobNo)+'.txt','r')
    rows = filename.readlines()[1:]
    for line in rows:
        data = line.split()
        Qin.append(float(data[1]))
        Qinfl.append(float(data[2]))
        Qover.append(float(data[3]))
        Qpf.append(float(data[4]))
        Qinfp.append(float(data[5]))
        Qet.append(float(data[8]))
        Qfs.append(float(data[6]))
        Qhc.append(float(data[7]))
        s.append(float(data[12]))
        hp.append(float(data[11]))
        hsz.append(float(data[13]))
        Qpipe.append(float(data[10]))
        Qinfsz.append(float(data[9]))
    filename.close()
    
    Qrain = np.array(Qinfl) - np.array(Qin)

#==============================================================================
# Cutting out values of flow more than 3 order of magnitude lower than maximum flow
# this speeds up calculations substantially and makes minimal impact on out values
#==============================================================================
    CUTT1=max(Qfs)
    CUTT=10**((np.log10(CUTT1/Abott))-3)
    
    #set up array structures for degradation model
    cp_o2 = []
    cp_nh4 = []
    cp_no3 = []
    cp_doc = []
    Rp_no3 = []
    qList = []

    cf_o2 = []
    cf_nh4 = []
    cf_no3 = []
    cf_doc = []
    sk_nh4 = []
    sk_doc = []
    Rfsorb_nh4 = []
    Rfsorb_doc = []
    Rf_o2 = []
    Rf_nh4 = []
    Rf_no3 = []
    Rf_doc = []
    RfbDOCd = []
    
    cS_o2 = []
    cS_nh4 = []
    cS_no3 = []
    cS_doc = []    
    skS_nh4 = []
    skS_doc = []    
    Rs_o2 = []
    Rs_nh4 = []
    Rs_no3 = []
    Rs_doc = []
    Rssorb_nh4 = []
    Rssorb_doc = []
    Rs_bDOCd = []
    
    #set up volumes (in L)
    Vf_s = Abott*dz*1000
    Vs_s = Abott*Dsz*1000
    Vf_l = []
    for t in range(len(s)):
        Vf_l.append(nf*Abott*s[t]*dz*1000)
    Vs_l = []
    for t in range(len(hsz)):
        Vs_l.append(nsz*Abott*hsz[t]*1000)
    
    
    
#==============================================================================
#   Decide which functions to use based on Pe
#==============================================================================
    delta_fcns_o2 = {}
    
    delta_fcns_nh4 = {}
    
    delta_fcns_no3 = {}
  
    delta_fcns_doc = {}

    
    for t in range(0,len(Qin)):
        qL = []
        for i in range(0,n+1):
            q = transport(i,n,Qpf[t],Qet[t],Qfs[t],Qhc[t],CUTT,Abott)  
            qL.append(np.float64(q))
        qList.append(qL)
 

#==============================================================================
#   Decide which functions based on i
#==============================================================================
    #O2
        delta_fcns_o2[t] = {0: delta_cent_i0_1, 1: delta_cent_i1_1, n: delta_cent_in_1}
        setall(delta_fcns_o2[t], range(2,n), delta_cent_i2ton_1)
        
    #NH4
        delta_fcns_nh4[t] = {0: delta_cent_i0_1, 1: delta_cent_i1_1, n: delta_cent_in_1}
        setall(delta_fcns_nh4[t], range(2,n), delta_cent_i2ton_1)
        
    #NO3
        delta_fcns_no3[t] = {0: delta_cent_i0_1, 1: delta_cent_i1_1, n: delta_cent_in_1}
        setall(delta_fcns_no3[t], range(2,n), delta_cent_i2ton_1)

    #DOC
        delta_fcns_doc[t] = {0: delta_cent_i0_1, 1: delta_cent_i1_1, n: delta_cent_in_1}
        setall(delta_fcns_doc[t], range(2,n), delta_cent_i2ton_1)


#==============================================================================
#   calculate everything at t = 0
#==============================================================================
    t = 0
    #POND
    if hp[t] == 0 and Qinfl[t] > 0:
        cpond_o2 = (cin_o2[t]*Qin[t]+crain_o2*Qrain[t])/Qinfl[t]
        cpond_nh4 = (cin_nh4[t]*Qin[t])/Qinfl[t]
        cpond_no3 = (cin_no3[t]*Qin[t])/Qinfl[t]
        cpond_doc = (cin_doc[t]*Qin[t])/Qinfl[t]
    elif hp[t] == 0 and Qinfl[t] <= 0:
        cpond_o2 = 0.0
        cpond_nh4 = 0.0
        cpond_no3 = 0.0
        cpond_doc = 0.0
    else:        
        cpond_o2 = cpBack_o2
        cpond_nh4 = cpBack_nh4
        cpond_no3 = cpBack_no3
        cpond_doc = cpBack_doc
    
    Rp_no3.append(0.0)
    cp_o2.append(np.float64(cpond_o2))
    cp_nh4.append(np.float64(cpond_nh4))
    cp_no3.append(np.float64(cpond_no3))
    cp_doc.append(np.float64(cpond_doc))
    
    #FILTER
#make sure cBack's and skBack's can't be < 0

    cf_o2.append(cBack_o2)
    cf_nh4.append(cBack_nh4)
    cf_no3.append(cBack_no3)
    cf_doc.append(cBack_doc)
    
    sk_nh4.append(skBack_nh4)
    sk_doc.append(skBack_doc)
    Rfsorb_nh4.append([0]*(n+1))
    Rfsorb_doc.append([0]*(n+1))
    
    Rf_o2.append([0]*(n+1))
    Rf_nh4.append([0]*(n+1))
    Rf_no3.append([0]*(n+1))   
    Rf_doc.append([0]*(n+1)) 
    RfbDOCd.append([0]*(n+1))
    
    #SUBMERGED ZONE
    if hsz[t] == 0:
        cS_o2.append(0.0)
        cS_nh4.append(0.0)
        cS_no3.append(0.0)
        cS_doc.append(0.0)
    else:
        cS_o2.append(cSBack_o2)
        cS_nh4.append(cSBack_nh4)
        cS_no3.append(cSBack_no3)
        cS_doc.append(cSBack_doc)
    
    skS_nh4.append(skSBack_nh4)
    skS_doc.append(skSBack_doc)
    
    Rs_o2.append(0.0)
    Rs_nh4.append(0.0)
    Rs_no3.append(0.0)
    Rs_doc.append(0.0)
    Rssorb_doc.append(0.0)
    Rssorb_nh4.append(0.0)
    Rs_bDOCd.append(0.0)

    
        
#==============================================================================
#   calculate everything at t = 1
#==============================================================================
    for t in range(1,len(Qfs)):
    #initialize temporary lists
        Rf_o2_temp = []
        cf_o2_temp = []
        Rf_nh4_temp = []
        Rfsorb_nh4_temp = []
        cf_nh4_temp = []
        sk_nh4_temp = []
        Rf_no3_temp = []
        cf_no3_temp = []
        Rf_doc_temp = []
        RbDOCd_temp = []
        Rfsorb_doc_temp = []
        cf_doc_temp = []
        sk_doc_temp = []
        
        #POND
        if hp[t] == 0 and Qinfl[t] > 0:
            cpond_o2 = (cin_o2[t]*Qin[t]+crain_o2*Qrain[t])/Qinfl[t]
            cpond_nh4 = cin_nh4[t]*Qin[t]/Qinfl[t]
            cpond_no3 = cin_no3[t]*Qin[t]/Qinfl[t]
            cpond_doc = cin_doc[t]*Qin[t]/Qinfl[t]
            Rp_no3.append(0.0)
        elif hp[t] == 0 and Qinfl[t] <= 0:
            cpond_o2 = 0.0
            cpond_nh4 = 0.0
            cpond_no3 = 0.0
            cpond_doc = 0.0
            Rp_no3.append(0.0)
        elif hp[t-1] == 0 and hp[t] > 0 and Qinfl[t-1] > 0:
            cpond_o2 = (cin_o2[t-1]*Qin[t-1]+crain_o2*Qrain[t-1])/Qinfl[t-1]
            cpond_nh4 = cin_nh4[t-1]*Qin[t-1]/Qinfl[t-1]
            cpond_no3 = cin_no3[t-1]*Qin[t-1]/Qinfl[t-1]
            cpond_doc = cin_doc[t-1]*Qin[t-1]/Qinfl[t-1]
            Rp_no3.append(0.0)
        else:
            Rp_no3.append(fRp_no3(k_denit_pz, K_o2, cp_o2[t-1], cp_doc[t-1], bDOCd_pz, dt, KbDOC, cp_no3[t-1], hp[t-1])*Ap*hp[t-1]*dt) #mg
            cpond_o2 = fcp(t, Ap, cp_o2, hp, dt, cin_o2, Qin, crain_o2, Qrain, Qpf, Qover, Qinfp, 0.0)
            cpond_nh4 = fcp(t, Ap, cp_nh4, hp, dt, cin_nh4, Qin, 0, Qrain,  Qpf, Qover, Qinfp, 0.0)
            cpond_no3 = fcp(t, Ap, cp_no3, hp, dt, cin_no3, Qin, 0, Qrain, Qpf, Qover, Qinfp, Rp_no3[t])
            cpond_doc = fcp(t, Ap, cp_doc, hp, dt, cin_doc, Qin, 0, Qrain, Qpf, Qover, Qinfp, 0.0)
        
        cpond_no3, Rp_no3[t] = check_R(cpond_no3, Rp_no3[t], Ap*hp[t-1])
        cpond_o2 *= (cpond_o2 > 0)
        cpond_nh4 *= (cpond_nh4 > 0)
        cpond_no3 *= (cpond_no3 > 0)
        cpond_doc *= (cpond_doc > 0)
        
        cp_o2.append(np.float64(cpond_o2))
        cp_nh4.append(np.float64(cpond_nh4))
        cp_no3.append(np.float64(cpond_no3))
        cp_doc.append(np.float64(cpond_doc))
            
            #FILTER
        for i in range(n+1): #where i=0 is pond-filter interface and i=n is filter-SZ interface        
            #O2
            fcn = delta_fcns_o2[t][i]
            delta = fcn(t, np, i, nf, s, cp_o2[t], cf_o2[t-1], cS_o2[t-1], dt, dz, qList[t-1], alfa, hsz[t-1], hPipe, tau, D_o2)            
                
            conc_o2 = cf_o2[t-1][i]+dt/(nf*s[t-1])*delta
            
            if i > 0:
                Rf_o2_temp.append(fRf_o2(i, cf_o2[t-1][i], cf_nh4[t-1][i], k_o2, k_nit, root_radius, lamda, c_o2_root, Vf_l[t-1])*dt*Vf_l[t-1]) #mg
                cf_o2_temp.append(conc_o2+Rf_o2_temp[i]/Vf_l[t-1]) #mg/L
            
                cf_o2_temp[i], Rf_o2_temp[i] = check_R(cf_o2_temp[i], Rf_o2_temp[i], Vf_l[t-1])
            
            else:
                Rf_o2_temp.append(0.0)
                cf_o2_temp.append(conc_o2)
                
            #NH4
            fcn = delta_fcns_nh4[t][i]
            delta = fcn(t, np, i, nf, s, cp_nh4[t], cf_nh4[t-1], cS_nh4[t-1], dt, dz, qList[t-1], alfa, hsz[t-1], hPipe, tau, D_nh4)
                
            conc_nh4 = cf_nh4[t-1][i]+dt/(nf*s[t-1])*delta
            
            if i > 0:
                Rf_nh4_temp.append(fRf_nh4(i, cf_nh4[t-1][i], k_nit, Fm_nh4, Km_nh4, A_root, Vf_l[t-1])*Vf_l[t-1]*dt) #mg
                Rfsorb_nh4_temp.append(fsorp(kads_nh4, kdes_nh4, cf_nh4[t-1][i], sk_nh4[t-1][i], Vf_l[t-1], Vf_s, ro, i)*dt) #mg
                cf_nh4_temp.append(conc_nh4+Rf_nh4_temp[i]/Vf_l[t-1]+Rfsorb_nh4_temp[i]/Vf_l[t-1]) #mg/L
                sk_nh4_temp.append(sk_nh4[t-1][i]-Rfsorb_nh4_temp[i]/(Vf_s*ro)) #mg/kg
            
                cf_nh4_temp[i], Rf_nh4_temp[i], Rfsorb_nh4_temp[i], sk_nh4_temp[i] = check_sorp(cf_nh4_temp[i], sk_nh4_temp[i], Rf_nh4_temp[i], Rfsorb_nh4_temp[i], Vf_l[t-1], Vf_s, ro, t)
            
            else:
                Rf_nh4_temp.append(0.0)
                Rfsorb_nh4_temp.append(0.0)
                cf_nh4_temp.append(conc_nh4)
                sk_nh4_temp.append(0.0)
            
            #NO3
            fcn = delta_fcns_no3[t][i]
            delta = fcn(t, np, i, nf, s, cp_no3[t], cf_no3[t-1], cS_no3[t-1], dt, dz, qList[t-1], alfa, hsz[t-1], hPipe, tau, D_no3)
                
            conc_no3 = cf_no3[t-1][i]+dt/(nf*s[t-1])*delta
            
            if i > 0:
                Rf_no3_temp.append(fRf_no3(i, cf_nh4[t-1][i], k_nit, cf_o2[t-1][i], s[t-1], K_o2, cf_doc[t-1][i], bDOCd, dt, KbDOC, k_denit,
                                       cf_no3[t-1][i], Fm_no3, Km_no3, A_root, Vf_l[t-1])*Vf_l[t-1]*dt) #mg
                cf_no3_temp.append(conc_no3 + Rf_no3_temp[i]/Vf_l[t-1])
    
                cf_no3_temp[i], Rf_no3_temp[i] = check_R(cf_no3_temp[i], Rf_no3_temp[i], Vf_l[t-1])
            
            else:
                Rf_no3_temp.append(0.0)
                cf_no3_temp.append(conc_no3)
                
            #DOC
            fcn = delta_fcns_doc[t][i]
            delta = fcn(t, np, i, nf, s, cp_doc[t], cf_doc[t-1], cS_doc[t-1], dt, dz, qList[t-1], alfa, hsz[t-1], hPipe, tau, D_doc)
                
            conc_doc = cf_doc[t-1][i]+dt/(nf*s[t-1])*delta
            
            if i > 0:
                Rf_doc_temp.append(fRf_doc(i, cf_doc[t-1][i], k_doc)*Vf_l[t-1]*dt) #mg\
                RbDOCd_temp.append(fbDOCd(i, bDOCd)*Vf_l[t-1]*dt) #mg
                Rfsorb_doc_temp.append(fsorp(kads_doc, kdes_doc, cf_doc[t-1][i], sk_doc[t-1][i], Vf_l[t-1], Vf_s, ro, i)*dt) #mg
                cf_doc_temp.append(conc_doc+Rf_doc_temp[i]/Vf_l[t-1]+RbDOCd_temp[i]/Vf_l[t-1] + Rfsorb_doc_temp[i]/Vf_l[t-1]) #mg/L
                sk_doc_temp.append(sk_doc[t-1][i]-Rfsorb_doc_temp[i]/(Vf_s*ro)) #mg/kg
            
                cf_doc_temp[i], Rf_doc_temp[i], Rfsorb_doc_temp[i], sk_doc_temp[i] = check_sorp(cf_doc_temp[i], sk_doc_temp[i], Rf_doc_temp[i], Rfsorb_doc_temp[i], Vf_l[t-1], Vf_s, ro, t)
            
            else:
                Rf_doc_temp.append(0.0)
                RbDOCd_temp.append(0.0)
                Rfsorb_doc_temp.append(0.0)
                cf_doc_temp.append(conc_doc)
                sk_doc_temp.append(0.0)
            
        Rf_o2.append(np.array(Rf_o2_temp)) #mg
        cf_o2.append(cf_o2_temp)
        Rf_nh4.append(np.array(Rf_nh4_temp)) #mg
        Rfsorb_nh4.append(np.array(Rfsorb_nh4_temp)) #mg
        cf_nh4.append(cf_nh4_temp)
        sk_nh4.append(sk_nh4_temp)
        Rf_no3.append(np.array(Rf_no3_temp)) #mg
        cf_no3.append(cf_no3_temp)
        Rf_doc.append(np.array(Rf_doc_temp)) #mg
        RfbDOCd.append(np.array(RbDOCd_temp)) #mg
        Rfsorb_doc.append(np.array(Rfsorb_doc_temp)) #mg
        cf_doc.append(cf_doc_temp)
        sk_doc.append(sk_doc_temp)        
            
        #make sure now concentrations aren't negative
        sk_nh4[t] *= (np.array(sk_nh4[t]) > 0)
        sk_doc[t] *= (np.array(sk_doc[t]) > 0)
        cf_o2[t] *= (np.array(cf_o2[t]) > 0)
        cf_nh4[t] *= (np.array(cf_nh4[t]) > 0)
        cf_no3[t] *= (np.array(cf_no3[t]) > 0)
        cf_doc[t] *= (np.array(cf_doc[t]) > 0)
    
            #SUBMERGED ZONE
        if hsz[t-1] > 0.0:
            concS_o2 = fcs(t, cS_o2[t-1], dt, nsz, Abott, hsz, cf_o2[t-1][n], Qfs[t-1], Qhc[t-1], Qpipe[t-1], Qinfsz[t-1])
            concS_nh4 = fcs(t, cS_nh4[t-1], dt, nsz, Abott, hsz, cf_nh4[t-1][n], Qfs[t-1], Qhc[t-1], Qpipe[t-1], Qinfsz[t-1])
            concS_no3 = fcs(t, cS_no3[t-1], dt, nsz, Abott, hsz, cf_no3[t-1][n], Qfs[t-1], Qhc[t-1], Qpipe[t-1], Qinfsz[t-1])
            concS_doc = fcs(t, cS_doc[t-1], dt, nsz, Abott, hsz, cf_doc[t-1][n], Qfs[t-1], Qhc[t-1], Qpipe[t-1], Qinfsz[t-1])
            
            concS_doc *= (concS_doc > 0.0)
            concS_no3 *= (concS_no3 > 0.0)
            concS_nh4 *= (concS_nh4 > 0.0)
            concS_o2 *= (concS_o2 > 0.0)
            
            Rs_o2.append(fRf_o2(n, cS_o2[t-1], cS_nh4[t-1], k_o2, k_nit, root_radius,0.0, c_o2_root, Vs_l[t-1])*Vs_l[t-1]*dt) #mg
            Rs_nh4.append(fRf_nh4(n, cS_nh4[t-1], k_nit, Fm_nh4, Km_nh4, 0.0, Vs_l[t-1])*Vs_l[t-1]*dt) #mg
            Rssorb_nh4.append(fsorp(kads_nh4, kdes_nh4, cS_nh4[t-1], skS_nh4[t-1], Vs_l[t-1], Vs_s, ro, 10)*dt) #mg
            Rs_no3.append(fRf_no3(n, cS_nh4[t-1], k_nit, cS_o2[t-1], s[t-1], K_o2, cS_doc[t-1], bDOCd, dt, KbDOC, k_denit, 
                                  cS_no3[t-1], Fm_no3, Km_no3, 0.0, Vs_l[t-1])*Vs_l[t-1]*dt) #mg
            Rs_doc.append(fRf_doc(n, cS_doc[t-1], k_doc)*Vs_l[t-1]*dt) #mg
            Rs_bDOCd.append(fbDOCd(n,bDOCd)*dt*Vs_l[t-1]) #mg
            Rssorb_doc.append(fsorp(kads_doc, kdes_doc, cS_doc[t-1], skS_doc[t-1], Vs_l[t-1], Vs_s, ro,10)*dt) #mg
            
            cS_o2.append(concS_o2+Rs_o2[t]/Vs_l[t-1])
            cS_nh4.append(concS_nh4+Rs_nh4[t]/Vs_l[t-1]+Rssorb_nh4[t]/Vs_l[t-1])
            cS_no3.append(concS_no3+Rs_no3[t]/Vs_l[t-1])
            cS_doc.append(concS_doc+Rs_doc[t]/Vs_l[t-1]+Rssorb_doc[t]/Vs_l[t-1]+Rs_bDOCd[t]/Vs_l[t-1])
            skS_nh4.append(skS_nh4[t-1]-Rssorb_nh4[t]/(Vs_s*ro))
            skS_doc.append(skS_doc[t-1]-Rssorb_doc[t]/(Vs_s*ro))
            
            cS_o2[t], Rs_o2[t] = check_R(cS_o2[t], Rs_o2[t], Vs_l[t-1])
            cS_no3[t], Rs_no3[t] = check_R(cS_no3[t], Rs_no3[t], Vs_l[t-1])
            cS_nh4[t], Rs_nh4[t], Rssorb_nh4[t], skS_nh4[t] = check_sorp(cS_nh4[t], skS_nh4[t], Rs_nh4[t], Rssorb_nh4[t], Vs_l[t-1], Vs_s, ro,t)
            cS_doc[t], Rs_doc[t], Rssorb_doc[t], skS_doc[t] = check_sorp(cS_doc[t], skS_doc[t], Rs_doc[t], Rssorb_doc[t], Vs_l[t-1], Vs_s, ro, t) 
            
            #make sure cS, skS are >= 0:
            cS_o2[t] *= (cS_o2[t] > 0)
            cS_nh4[t] *= (cS_nh4[t] > 0)
            cS_no3[t] *= (cS_no3[t] > 0)
            cS_doc[t] *= (cS_doc[t] > 0)
            skS_nh4[t] *= (skS_nh4[t] > 0) 
            skS_doc[t] *= (skS_doc[t] > 0)
            
        else:
            cS_o2.append(0.0)
            cS_nh4.append(0.0)
            cS_no3.append(0.0)
            cS_doc.append(0.0)
            skS_nh4.append(skS_nh4[t-1])
            skS_doc.append(skS_doc[t-1])
            Rs_o2.append(0.0)
            Rs_nh4.append(0.0)
            Rs_no3.append(0.0)
            Rs_doc.append(0.0)
            Rssorb_nh4.append(0.0)
            Rssorb_doc.append(0.0) 
            Rs_bDOCd.append(0.0)
        
            
    return cp_o2, cp_nh4, cp_no3, cp_doc, cf_o2, cf_nh4, cf_no3, cf_doc, sk_nh4, sk_doc, cS_o2, cS_nh4, cS_no3, cS_doc, skS_nh4, skS_doc,\
        np.array(Rf_o2), np.array(Rs_o2), np.array(Rf_nh4), np.array(Rs_nh4), np.array(Rp_no3), np.array(Rf_no3), np.array(Rs_no3),\
            np.array(Rf_doc), np.array(Rs_doc), np.array(RfbDOCd), np.array(Rs_bDOCd), qList

