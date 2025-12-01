# -*- coding: utf-8 -*-
"""
Created on Wed Oct  4 12:03:38 2023

@author: lmweaver
"""
import numpy as np
import pandas as pd
from tqdm import tqdm
import sys
from pathlib import Path

# Add original model folder to path for local imports
original_model_dir = Path(__file__).parent
sys.path.insert(0, str(original_model_dir))

import Degradation_v012725 as Deg
import Hydraulics_v042924 as Hydro
import Nutrient_v012525 as Nut

# Use project root directory instead of hardcoded Windows path
project_root = Path(__file__).parent.parent
dir = str(project_root) + "/"
#=============================================================================
#               Defining Input Parameters
#=============================================================================

#values
lifetime = 20 #lifetime of bioretention cell in years
LowBypass = 0.0      #Low bypass flow
HighBypass = 0.0       #High bypass flow

#input files
contamDB_Master = pd.ExcelFile(dir+'MPiRe Contams Input_123124.xlsx') #read in excel file for contaminant parameters where each tab is a media, each column is a contaminant
paramDB_Master = pd.ExcelFile(dir+'MPiRe Parameters Input.xlsx') #read in excel file for model parameters where tabs are design, geom, koef, and koeficijenti
influent_Master = pd.read_csv(dir+'2018 Hydro and Pollutographs Smoothed_updated t100.csv') #read in .csv file for influent values where Runoff is in m3/s and contaminants are in mg/L 
designDF = paramDB_Master.parse(sheet_name='design', header = 0)
design = designDF['Value']
geomDF = paramDB_Master.parse(sheet_name='geom')
geom = geomDF['Value']
koefDB = paramDB_Master.parse(sheet_name='koef')
koeficijentiDB = paramDB_Master.parse(sheet_name='koeficijenti')
nutrientDB = pd.ExcelFile(dir+'Nutrient Model Input.xlsx') #read in excel file for contaminant parameters where each tab is a media


flow = influent_Master['Runoff'] #m3/s

#import daily PET data and convert to data for dt increment
dt = geom[3]

PET = pd.read_csv(dir+'2018 PET.csv')
vPET = []
PETfactor = int(24*60*60/dt) #number of instances of dt in one day
for i in range(0,len(PET)):
    vPET = vPET + [PET.iloc[i,1]/(1000*24*60*60)]*PETfactor #convert to m/s and repeat value for correct number of time points per day

#parameters


#Geometry
HmaxWSUD = design[4]    #WSUD maximum depth in m, pond+extended depth
Ap = design[0]          #bottom pond area m2
As = design[1]          #surface pond area m2

#Filter parameters
Af = design[2]         #bottom filter area m2 
Abott = Af
Df = design[7]          #filter depth m
P = design[10]           #length of unlined perimeter m
Ks = design[14]         #saturated soil permeability coefficient m/s
Cs = design[9]             #side flow coefficient - 
n = int(geom[2])


#Submerged zone
Dsz = design[6]          #depth of submerged zone m
flagLin = 1         #1 - lining, 0 - no lining    
underdrain = 1      #submerged zone YES  1 - yes, 0 - no 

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

minV = 10**(-7)   #minimum water volume in the WSUD pond (m3)

rain = np.array(influent_Master['Precipitation'])*0.0254/3600*Ap #m3/s, input vector is in in/hr

#=============================================================================
#               Loop Over Each Media, Contaminant, & Lifetime
#=============================================================================
media_list = ["Base", "Biochar", "GAC", "Zeolite", "Iron Filings","Wood Chips"]
#media_list = ["Base"]

#contaminant_list = ["Atrazine","Benzo[a]pyrene","Bifenthrin","Cadmium","Caffeine","Carbendazim","Copper","DEHP","Fipronil",	"Fluoranthene",	"Lead",	"Nickel","Pentachlorophenol","Pyrene","SRP","TCPP","Zinc"]
contaminant_list = ["Benzo[a]pyrene", "Nickel", "Zinc"]

RESULT = []   
result_index = 0

result_index3 = 0
RESULT3 = []

#=============================================================================
#               Media
#=============================================================================
totalsteps = len(contaminant_list)*len(media_list)*lifetime
for j in tqdm(range(len(media_list)), position=0):    #cycle through all media
    media = media_list[j]
    koef = koefDB[media]
    parameters = koeficijentiDB[media]
    contamDB = contamDB_Master.parse(sheet_name = media)
    nutrient = nutrientDB.parse(sheet_name = media, header = 0)['Value']
    
    #define media-specific input parameters
    #hydraulics
    nf = parameters[1]       #filter effective porosity -
    Kf = parameters[0]/(1000*3600)#filter permeability coefficient m/s
    sh = koef[8]           #hygroscopic point moisture -
    sw = koef[10]           #wilting point moisture -
    sfc = koef[7]         #field capacity -
    ss = koef[6]         #plant stress point moisture -
    Ew = koef[11] #evaporation at wilting point m/s
    tau = koef[13] #media tortuosity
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
    nsz = koef[5]         #submerged zone effective porosity - 
    s = parameters[2] #starting filter moisture -
    hsz = parameters[3]*hPipe #starting submerged zone water level m
    
    #degradation
    alfa = koef[12]
    ro = koef[0]
    fe = koef[1]
    foc1 = koef[2]
    foc2 = koef[3]
    dz=Df/n

    #Plant parameters
    root_radius = float(nutrient[29]) #m
    root_length_density = float(nutrient[30])*100**2 #m/m3
    A_root = 2*np.pi*root_radius*root_length_density*Af*Df
    
#=============================================================================
#               Contaminant
#=============================================================================    
    for k in tqdm(range(len(contaminant_list)), position = 0, leave = False):  #cycle through each contaminant
        age = 0 #age of bioretention cell
        
        #inputs for Hydraulics
        QinP = 0.0
        QoverP = 0.0
        hp = design[3] #starting pond depth (m)
        s = parameters[2] #starting filter saturation
        hsz = parameters[3]*hPipe #starting submerged zone water level (m)        
        hszP = parameters[3]*hPipe #starting submerged zone water level (m)
        
        #inputs for Degradation
        contaminant = contaminant_list[k]
        contam = contamDB[contaminant]
        
        cin = influent_Master[contaminant]
        max_cin = max(cin)
        
        HalfBio = contam[0]
        Kvol = contam[5]/(24*3600) #1/s
        Kd = contam[1]
        alfak = contam[2]
        cpBack = contam[3] #must be > 0
        cBack = contam[3] #must be > 0
        skBack = contam[4] #must be > 0
        Bio = np.log(2)/(HalfBio*86400) #1/s
        Imax = contam[6] #mg/m^2*s
        Km = contam[7] #mg/L
        CPUmin = contam[8] #mg P/L
        Dm = contam[9] #m2/s
        cftemp = [cBack]
        sktemp = [0]
        setemp = [0]
        for i in range(1,n+1):
            cftemp.append(cBack)
            sktemp.append(skBack)
            setemp.append(0.0)

#=============================================================================
#               Lifetime
#=============================================================================
        print(media+' & '+contaminant)
        for y in range(0, lifetime):
            inC = []
            inW = []
            outC = []
            outW = []
            cp = []
            cS = []
            sKS = []
            
            vecQin, vecQinfl, vecQover, vecQpf, vecQinfp, vecQfs, vecQhc, vecQet, vecQinfsz, vecQpipe, vecHp, vecs, vecHsz = Hydro.run(hp,Ap,flow,rain,QinP,P,QoverP,\
            Cs,kWeir,expWeir,wWeir,hW,Kf,Af,Df,nf,s,hPipe,hsz,hszP,Dsz,nsz,dt,underdrain,ss,sfc,Ks,sh,sw,b,vPET,Ew,flagPIPE,flagLin,pd,np,dir)
                
            cp, cS, sKS, seS, sekS, sekList, skList, seList, cfList, qList, BioDeg, Vol, PlantUptake = Deg.run(contaminant,np,n,dt,dz,Abott,hPipe,Kd,Bio,fe,\
            alfak,Kvol,Imax,Km,CPUmin,nf,s,alfa,ro,nsz,Dsz,cp,cftemp,sktemp,setemp,cS,sKS,cin,max_cin,Ap,A_root,cpBack, cBack, skBack, tau, Dm, dir)            
            
            for t in range(len(flow)):
                inC.append(cin[t]*flow[t]*dt*1000) #mg
                inW.append(flow[t]*dt*1000 + rain[t]*dt*1000)   #L
                outC.append((cS[t]*vecQpipe[t]+cS[t]*vecQinfsz[t]+cp[t]*vecQover[t]+cp[t]*vecQinfp[t])*1000*dt) #mg
                outW.append((vecQpipe[t]+vecQinfsz[t]+vecQover[t]+vecQinfp[t]+vecQet[t])*1000*dt)   #L
            WaterIn = np.sum(inW)   #L
            ContIn = np.sum(inC)    #mg
            WaterOut = np.sum(outW) #L
            ContOut = np.sum(outC)  #mg
            WaterStart = (vecHp[0]*Ap+vecs[0]*Af*nf*Df+vecHsz[0]*Af*nsz)*1000 #L
            WaterEnd = (vecHp[-1]*Ap+vecs[-1]*Af*nf*Df+vecHsz[-1]*Af*nsz)*1000 #L
            ContStart = (vecHp[0]*cpBack*Ap + vecs[0]*Af*nf*dz*sum(cftemp) + ro*Af*dz*(sum(sktemp)+sum(setemp)) + vecHsz[0]*Af*nsz*cBack + ro*Af*Dsz*skBack + fe*Kd*cBack*ro*Af*Dsz)*1000 #mg
            ContEnd = (vecHp[-1]*cp[-1]*Ap + vecs[-1]*Af*nf*dz*sum(cfList[-1][1:11]) + ro*Af*dz*sum(skList[-1][1:11]) + ro*Af*dz*sum(seList[-1][1:11])
                       + vecHsz[-1]*Af*nsz*cS[-1] + ro*Af*Dsz*sKS[-1] + ro*Af*Dsz*seS[-1])*1000 #mg
            ContReact = np.sum(Vol) + np.sum(BioDeg) + np.sum(PlantUptake)
            Sorption = (ro*Af*dz*sum(skList[-1][1:11]) + ro*Af*dz*sum(seList[-1][1:11])+ro*Af*Dsz*sKS[-1] + ro*Af*Dsz*seS[-1])*1000\
                -(ro*Af*dz*sum(sktemp)+ ro*Af*Dsz*skBack + ro*Af*dz*sum(setemp)+ fe*Kd*cBack*ro*Af*Dsz)*1000
            WaterRecovery = (WaterOut+WaterEnd)/(WaterIn+WaterStart)*100
            ContRecovery = (ContOut+ContEnd+ContReact)/(ContIn+ContStart)*100
            MassLoss = np.abs((ContIn+ContStart)-(ContOut+ContEnd+ContReact))
            r = {'Media':media, 'Contaminant':contaminant, 'BRC Age':age, 'Water In':WaterIn, 'Water Out':WaterOut,\
                           'Water Recovery':WaterRecovery, 'Contam In':ContIn, 'Contam Out':ContOut, 'Contam Recovery':ContRecovery,\
                        'Mass Uncertainty': MassLoss, 'Volatilization':np.sum(Vol), 'Biodeg': np.sum(BioDeg), 'Sorption': Sorption, 'Uptake': np.sum(PlantUptake)}           
            RESULT.insert(result_index,r)
            age = age + 1
            result_index = result_index + 1
            
            #set values at end of year to carry on to beginning of next year
            QinP = 0.0
            QoverP = vecQover[-1]
            hszP = vecHsz[-1]
            hsz = vecHsz[-1]
            hp = vecHp[-1]
            s = vecs[-1]
            cpBack = cp[-1]
            cftemp = cfList[-1]
            sktemp = skList[-1]
            setemp = seList[-1]
            cBack = cS[-1]
            skBack = sKS[-1]
            
            #make sure start values are > 0
            cftemp *= (np.array(cftemp) > 0)
            sktemp *= (np.array(sktemp) > 0)
            setemp *= (np.array(setemp) > 0)
            cpBack *= (cpBack > 0)
            cBack *= (cBack > 0)
            skBack *= (skBack > 0)
            
            print(ContRecovery)
    
#=============================================================================
#       Nutrient Model
#=============================================================================  
    #import contaminant parameters
    nutrientDB = pd.ExcelFile(dir+'Nutrient Model Input.xlsx') #read in excel file for contaminant parameters where each tab is a media
    nutrient = nutrientDB.parse(sheet_name = media, header = 0)['Value']
    lamda = float(nutrient[1]) #root wall permeability factor, m/s
    root_radius = float(nutrient[29]) #m
    root_length_density = float(nutrient[30])*100**2 #m/m3
    A_root = 2*np.pi*root_radius*root_length_density*Af*Df #m2
    c_o2_root = float(nutrient[2]) #O2 conc in roots, mg/L
    skBack_nh4 = [float(nutrient[31])]*(n+1)
    skBack_nh4.insert(0,0.0)
    skBack_doc = [float(nutrient[33])]*(n+1)
    skBack_doc.insert(0,0.0)
    cBack_o2 = [float(nutrient[34])]*(n+1)
    cBack_nh4 = [float(nutrient[35])]*(n+1)
    cBack_no3 = [float(nutrient[36])]*(n+1)
    cBack_doc = [float(nutrient[37])]*(n+1)
    cpBack_o2 = float(nutrient[34])
    cpBack_nh4 = float(nutrient[35])
    cpBack_no3 = float(nutrient[36])
    cpBack_doc = float(nutrient[37])
    cSBack_o2 = float(nutrient[34])
    cSBack_nh4 = float(nutrient[35])
    cSBack_no3 = float(nutrient[36])
    cSBack_doc = float(nutrient[37])
    skSBack_nh4 = float(nutrient[31])
    skSBack_doc = float(nutrient[33])

    #NH4 constants
    D_nh4 = float(nutrient[3]) #diffusion coefficient in water, m2/s
    kads_nh4 = float(nutrient[4]) #adsorption rate in filter, 1/s
    kdes_nh4 = float(nutrient[5]) #desoprtion rate in filter, 1/s
    kads2_nh4 = float(nutrient[6]) #adsorption rate in SZ, 1/s
    kdes2_nh4 = float(nutrient[7]) #desorption rate in SZ, 1/s
    Fm_nh4 = float(nutrient[8])*1E6 #max influx into roots, mg/m2/s
    Km_nh4 = float(nutrient[9])/1E-6 #michaelis constant for NH4 uptake, mg/L

    #NO3 constants
    D_no3 = float(nutrient[10]) #diffusion coefficient in water, m2/s
    Fm_no3 = float(nutrient[11])*1E6 #max influx into roots, mg/m2/s
    Km_no3 = float(nutrient[12])*1E6 #michaelis constant for NH4 uptake, mg/L

    #O2 constants
    D_o2 = float(nutrient[13]) #diffusion coefficient in water, m2/s
    K_o2 = float(nutrient[14]) #inhibition coeff for denitrification, mg/L
    k_o2 = float(nutrient[15]) #kinetic constant for O2 consumption in pore water, 1/s

    #DOC constants
    D_doc = float(nutrient[16]) #diffusion coefficient in water, m2/s
    fb_doc = float(nutrient[17]) #fraction of influent biodegradable DOC
    bDOCd = float(nutrient[18]) #dissolution rate, mg/L.s
    bDOCd_pz = 0.0 #dissolution rate in the pond, mg/L.s
    KbDOC = float(nutrient[19]) #biodeg rate half-max conc for denitrification, mg/L
    k_doc = float(nutrient[20]) #kinetic constant for DOC consumption in pore water, 1/s

    kads_doc = float(nutrient[21]) #adsoprtion rate in filter, 1/s
    kdes_doc = float(nutrient[22]) #desorption rate in filter, 1/s
    kads2_doc = float(nutrient[23]) #adsoprtion rate in SZ, 1/s
    kdes2_doc = float(nutrient[24]) #desoprtion rate in SZ, 1/s

    #Nitrification constants
    k_nit = float(nutrient[25]) #max nitrification rate constant, 1/s

    #Denitrification constants
    k_denit_pz = float(nutrient[26]) #max denitrification rate in pond, 1/s
    k_denit = float(nutrient[27]) #max denitrification rate, 1/s


    #import influent concentrations
    cin_nh4 = influent_Master['NH4'].tolist()
    cin_no3 = influent_Master['NO3'].tolist()
    cin_o2 = influent_Master['O2'].tolist()
    cin_doc = influent_Master['DOC'].tolist()
    
    crain_o2 = 8 #mg/L
    
    max_o2 = max(cin_o2)
    max_nh4 = max(cin_nh4)
    max_no3 = max(cin_no3)
    max_doc = max(cin_doc)
    
    #re-initializing hydraulics
    s = parameters[2] #starting filter moisture -
    hsz = parameters[3]*hPipe #starting submerged zone water level m
    hp = design[3] #starting water depth m
    
    #inputs for Hydraulics
    QinP = 0.0
    QoverP = 0.0
    hszP = hsz

    age = 0 #reset BRC age
    for y in range(0, lifetime):
        inNH4 = []
        inNO3 = []
        inO2 = []
        inDOC =[]
        outNH4 = []
        outNO3 = []
        outO2 = []
        outDOC = []
        inW = []
        outW = []
        
        vecQin, vecQinfl, vecQover, vecQpf, vecQinfp, vecQfs, vecQhc, vecQet, vecQinfsz, vecQpipe, vecHp, vecs, vecHsz = Hydro.run(hp,Ap,flow,rain,QinP,P,QoverP,\
        Cs,kWeir,expWeir,wWeir,hW,Kf,Af,Df,nf,s,hPipe,hsz,hszP,Dsz,nsz,dt,underdrain,ss,sfc,Ks,sh,sw,b,vPET,Ew,flagPIPE,flagLin,pd,np,dir)
            
        cp_o2, cp_nh4, cp_no3, cp_doc, cf_o2, cf_nh4, cf_no3, cf_doc, sk_nh4, sk_doc, cS_o2, cS_nh4, cS_no3, cS_doc, skS_nh4, skS_doc,\
        Rf_o2, Rs_o2, Rf_nh4, Rs_nh4, Rp_no3, Rf_no3, Rs_no3, Rf_doc, Rs_doc, Rf_bDOCd, Rs_bDOCd, qList = Nut.run(np,n,dt,dz,Abott,hPipe,fe,nf,s,ro,nsz,Dsz,cin_o2, cin_nh4, cin_no3, cin_doc, crain_o2, \
            max_o2, max_nh4, max_no3, max_doc,Ap,A_root, cBack_o2, cBack_nh4, cBack_no3, cBack_doc, skBack_doc, skBack_nh4, cSBack_o2, cSBack_nh4, cSBack_no3, cSBack_doc, skSBack_nh4, skSBack_doc,\
                D_o2, D_nh4, D_no3, D_doc, k_denit_pz, K_o2, k_o2, bDOCd_pz, bDOCd, KbDOC, Fm_no3, Km_no3, k_nit, k_denit, Fm_nh4, Km_nh4, kads_nh4, kdes_nh4,\
            k_doc,kads_doc, kdes_doc, lamda, c_o2_root, alfa, tau, cpBack_o2, cpBack_nh4, cpBack_no3, cpBack_doc, root_radius, dir)
            
        for t in range(len(flow)):
            inW.append(flow[t]*dt*1000)   #L
            inNH4.append(cin_nh4[t]*flow[t]*dt*1000)
            inNO3.append(cin_no3[t]*flow[t]*dt*1000)
            inO2.append(cin_o2[t]*flow[t]*dt*1000+(vecQinfl[t]-flow[t])*crain_o2*dt*1000)
            inDOC.append(cin_doc[t]*flow[t]*dt*1000)
            outW.append((vecQpipe[t]+vecQinfsz[t]+vecQover[t]+vecQinfp[t]+vecQet[t])*1000*dt)   #L
            outO2.append((cS_o2[t]*(vecQpipe[t]+vecQinfsz[t])+cp_o2[t]*(vecQover[t]+vecQinfp[t]))*1000*dt) #mg
            outNH4.append((cS_nh4[t]*(vecQpipe[t]+vecQinfsz[t])+cp_nh4[t]*(vecQover[t]+vecQinfp[t]))*1000*dt) #mg
            outNO3.append((cS_no3[t]*(vecQpipe[t]+vecQinfsz[t])+cp_no3[t]*(vecQover[t]+vecQinfp[t]))*1000*dt) #mg
            outDOC.append((cS_doc[t]*(vecQpipe[t]+vecQinfsz[t])+cp_doc[t]*(vecQover[t]+vecQinfp[t]))*1000*dt) #mg
        WaterIn = np.sum(inW)   #L
        WaterOut = np.sum(outW) #L
        O2_In = np.sum(inO2) #mg
        O2_Out = np.sum(outO2)  #mg
        NH4_In = np.sum(inNH4)
        NH4_Out = np.sum(outNH4)
        NO3_In = np.sum(inNO3)
        NO3_Out = np.sum(outNO3)
        DOC_In = np.sum(inDOC) + np.sum(Rf_bDOCd) + np.sum(Rs_bDOCd)
        DOC_Out = np.sum(outDOC)
        WaterStart = (vecHp[0]*Ap+vecs[0]*Af*nf*Df+vecHsz[0]*Af*nsz)*1000 #L
        WaterEnd = (vecHp[-1]*Ap+vecs[-1]*Af*nf*Df+vecHsz[-1]*Af*nsz)*1000 #L
        O2_Start = (vecHp[0]*cpBack_o2*Ap + vecs[0]*Af*nf*dz*sum(cBack_o2)  + vecHsz[0]*Af*nsz*cSBack_o2)*1000 #mg
        O2_End = (vecHp[-1]*cp_o2[-1]*Ap + vecs[-1]*Af*nf*dz*sum(cf_o2[-1]) + vecHsz[-1]*Af*nsz*cS_o2[-1])*1000 #mg
        O2_React = (-np.sum(Rf_o2)-np.sum(Rs_o2))
        NH4_Start = (vecHp[0]*cpBack_nh4*Ap + vecs[0]*Af*nf*dz*sum(cBack_nh4) + ro*Af*dz*sum(skBack_nh4) + vecHsz[0]*Af*nsz*cSBack_nh4 + ro*Af*Dsz*skSBack_nh4)*1000 #mg
        NH4_End = (vecHp[-1]*cp_nh4[-1]*Ap + vecs[-1]*Af*nf*dz*sum(cf_nh4[-1]) + ro*Af*dz*sum(sk_nh4[-1]) + vecHsz[-1]*Af*nsz*cS_nh4[-1] + ro*Af*Dsz*skS_nh4[-1])*1000 #mg
        NH4_React = (-np.sum(Rf_nh4)-np.sum(Rs_nh4))
        NO3_Start = (vecHp[0]*cpBack_no3*Ap + vecs[0]*Af*nf*dz*sum(cBack_no3)  + vecHsz[0]*Af*nsz*cSBack_no3)*1000 #mg
        NO3_End = (vecHp[-1]*cp_no3[-1]*Ap + vecs[-1]*Af*nf*dz*sum(cf_no3[-1]) + vecHsz[-1]*Af*nsz*cS_no3[-1])*1000 #mg
        NO3_React = (-np.sum(Rf_no3)-np.sum(Rs_no3))
        DOC_Start = (vecHp[0]*cpBack_doc*Ap + vecs[0]*Af*nf*dz*sum(cBack_doc) + ro*Af*dz*sum(skBack_doc) + vecHsz[0]*Af*nsz*cSBack_doc + ro*Af*Dsz*skSBack_doc)*1000 #mg
        DOC_End = (vecHp[-1]*cp_doc[-1]*Ap + vecs[-1]*Af*nf*dz*sum(cf_doc[-1]) + ro*Af*dz*sum(sk_doc[-1]) + vecHsz[-1]*Af*nsz*cS_doc[-1] + ro*Af*Dsz*skS_doc[-1])*1000 #mg
        DOC_React = (-np.sum(Rf_doc)-np.sum(Rs_doc))
        O2Recovery = (O2_Out+O2_End+O2_React)/(O2_In+O2_Start)*100
        NH4Recovery = (NH4_Out+NH4_End+NH4_React)/(NH4_In+NH4_Start)*100
        NO3Recovery = (NO3_Out+NO3_End+NO3_React)/(NO3_In+NO3_Start)*100
        DOCRecovery = (DOC_Out+DOC_End+DOC_React)/(DOC_In+DOC_Start)*100
        O2Mass = np.abs((O2_In+O2_Start)-(O2_Out+O2_End+O2_React))
        NH4Mass = np.abs((NH4_In+NH4_Start)-(NH4_Out+NH4_End+NH4_React))
        NO3Mass = np.abs((NO3_In+NO3_Start)-(NO3_Out+NO3_End+NO3_React))
        DOCMass = np.abs((DOC_In+DOC_Start)-(DOC_Out+DOC_End+DOC_React))
        rO2 = {'Media':media, 'Contaminant':'O2', 'BRC Age':age, 'Water In':WaterIn, 'Water Out':WaterOut,\
                           'Water Recovery':WaterRecovery, 'Contam In':O2_In, 'Contam Out':O2_Out, 'Contam Recovery':O2Recovery,\
                            'Mass Uncertainty': O2Mass} 
        rNH4 = {'Media':media, 'Contaminant':'NH4', 'BRC Age':age, 'Water In':WaterIn, 'Water Out':WaterOut,\
                           'Water Recovery':WaterRecovery, 'Contam In':NH4_In, 'Contam Out':NH4_Out, 'Contam Recovery':NH4Recovery,\
                               'Mass Uncertainty': NH4Mass}
        rNO3 = {'Media':media, 'Contaminant':'NO3', 'BRC Age':age, 'Water In':WaterIn, 'Water Out':WaterOut,\
                           'Water Recovery':WaterRecovery, 'Contam In':NO3_In, 'Contam Out':NO3_Out, 'Contam Recovery':NO3Recovery,\
                               'Mass Uncertainty': NO3Mass}
        rDOC = {'Media':media, 'Contaminant':'DOC', 'BRC Age':age, 'Water In':WaterIn, 'Water Out':WaterOut,\
                           'Water Recovery':WaterRecovery, 'Contam In':DOC_In, 'Contam Out':DOC_Out, 'Contam Recovery':DOCRecovery,\
                               'Mass Uncertainty': DOCMass}             
        RESULT3.insert(result_index3, rO2)
        RESULT3.insert(result_index3, rNH4)
        RESULT3.insert(result_index3, rNO3)
        RESULT3.insert(result_index3, rDOC)
        age = age + 1
        result_index3 = result_index3 + 1
        
        #set values at end of year to carry on to beginning of next year
        QinP = 0.0
        QoverP = vecQover[-1]
        hszP = vecHsz[-1]
        hsz = vecHsz[-1]
        hp = vecHp[-1]
        s = vecs[-1]
        skBack_nh4 = sk_nh4[-1]
        skBack_doc = sk_doc[-1]
        cBack_o2 = cf_o2[-1]
        cBack_nh4 = cf_nh4[-1]
        cBack_no3 = cf_no3[-1]
        cBack_doc = cf_doc[-1]
        cpBack_o2 = cp_o2[-1]
        cpBack_nh4 = cp_nh4[-1]
        cpBack_no3 = cp_no3[-1]
        cpBack_doc = cp_doc[-1]
        cSBack_o2 = cS_o2[-1]
        cSBack_nh4 = cS_nh4[-1]
        cSBack_no3 = cS_no3[-1]
        cSBack_doc = cS_doc[-1]
        skSBack_nh4 = skS_nh4[-1]
        skSBack_doc = skS_doc[-1]
        
        #make sure start values are > 0
        skBack_nh4 *= (np.array(skBack_nh4) > 0)
        skBack_doc *= (np.array(skBack_doc) > 0)
        cBack_o2 *= (np.array(cBack_o2) > 0)
        cBack_nh4 *= (np.array(cBack_nh4) > 0)
        cBack_no3 *= (np.array(cBack_no3) > 0)
        cBack_doc *= (np.array(cBack_doc) > 0)
        cpBack_o2 *= (cpBack_o2 > 0)
        cpBack_nh4 *= (cpBack_nh4 > 0)
        cpBack_no3 *= (cpBack_no3 > 0)
        cpBack_doc *= (cpBack_doc > 0)
        cSBack_o2 *= (cSBack_o2 > 0)
        cSBack_nh4 *= (cSBack_nh4 > 0)
        cSBack_no3 *= (cSBack_no3 > 0)
        cSBack_doc *= (cSBack_doc > 0)
        skSBack_nh4 *= (skSBack_nh4 > 0)
        skSBack_doc *= (skSBack_doc > 0)
    
        print(media+" Nutrients"+' - O2:',O2Recovery,', NH4:',NH4Recovery,', NO3:',NO3Recovery,', DOC:',DOCRecovery)


    #=============================================================================
    #               Export Data
    #=============================================================================
    print("Exporting Data")
    
    #RESULT = Annual data for each contaminant
    resultDF = pd.DataFrame.from_dict(RESULT)
    result3DF = pd.DataFrame.from_dict(RESULT3)
    resultDF = pd.concat([resultDF,result3DF], axis = 0, join = "outer")
    resultDF.to_csv(dir+'Output - Annual Data - '+media+'.csv')
    
    #RESULT2 = Lifetime data for each contaminant
    contaminant_list2 = []
    contaminant_list2.extend(contaminant_list)
    contaminant_list2.append("NH4")
    contaminant_list2.append("NO3")
    result_index2 = 0
    RESULT2 = []
    for j in range(len(media_list)):
        media2 = media_list[j]
        for k in range(len(contaminant_list2)):
            contaminant = contaminant_list2[k]
            subset1 = resultDF[resultDF['Contaminant']==contaminant]
            subset2 = subset1[subset1['Media']==media2]
            LifeCont = np.sum(subset2['Contam In'])-np.sum(subset2['Contam Out'])
            LifeWater = np.sum(subset2['Water In'])
            LifeMass = np.sum(subset2['Mass Uncertainty'])
            r2 = {'Media':media2, 'Contaminant':contaminant, 'Lifetime Contam Removed':LifeCont, 'Lifetime Water Treated':LifeWater, 'Lifetime Mass Uncertainty':LifeMass}
            RESULT2.insert(result_index2,r2)
            result_index2 = result_index2 + 1
    
    result2DF = pd.DataFrame.from_dict(RESULT2)

    result2DF.to_csv(dir+'Output - Summary Data - '+media+'.csv')
