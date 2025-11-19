# -*- coding: utf-8 -*-
"""
Created on Wed Oct  4 12:03:38 2023

@author: lmweaver
"""
import numpy as np
import pandas as pd
import csv
#import joblib
from joblib import Parallel, delayed
import DegradationHPC_v012725 as Deg
import HydraulicsHPC_v042924 as Hydro
import sys
import os

def run(dir,Index,JobName):

    MCIndex = Index
    #=============================================================================
    #               Defining Input Parameters
    #=============================================================================
    
    #values
    lifetime = 20 #lifetime of bioretention cell in years
    LowBypass = 0.0      #Low bypass flow
    HighBypass = 0.0       #High bypass flow
    
    #input files
    contamDB_Master = pd.ExcelFile(dir+'/MPiRe Contams Input.xlsx') #read in excel file for contaminant parameters where each tab is a media, each column is a contaminant
    paramDB_Master = pd.ExcelFile(dir+'/MPiRe Parameters Input.xlsx') #read in excel file for model parameters where tabs are design, geom, koef, and koeficijenti
    influent_Master = pd.read_csv(dir+'/2018 Hydro and Pollutographs Smoothed_updated t100.csv') #read in .csv file for influent values where Runoff is in m3/s and contaminants are in mg/L 
    designDF = paramDB_Master.parse(sheet_name='design', header = 0)
    design = designDF['Value']
    geomDF = paramDB_Master.parse(sheet_name='geom')
    geom = geomDF['Value']
    koefDB = paramDB_Master.parse(sheet_name='koef')
    koeficijentiDB = paramDB_Master.parse(sheet_name='koeficijenti')
    nutrientDB = pd.ExcelFile(dir+'/Nutrient Model Input.xlsx') #read in excel file for contaminant parameters where each tab is a media
    MCInput = pd.read_csv(dir+'/MCStartingConditions2.csv')
    row = MCInput.index[MCInput['MCIndex']==Index]
    
    
    flow = influent_Master['Runoff'] #m3/s
    
    #import daily PET data and convert to data for dt increment
    dt = geom[3]
    
    PET = pd.read_csv(dir+'/2018 PET.csv')
    vPET = []
    PETfactor = int(24*60*60/dt) #number of instances of dt in one day
    for x in range(0,len(PET)):
        vPET = vPET + [PET.iloc[x,1]/(1000*24*60*60)]*PETfactor #convert to m/s and repeat value for correct number of time points per day
    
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
    
    RESULT = []   
    result_index = 0
    
    
    #=============================================================================
    #               Media
    #=============================================================================
    media = MCInput.loc[row,'Media'].iloc[0]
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
    
    #degradation
    alfa = koef[12]
    ro = koef[0]
    fe = koef[1]
    dz=Df/n
    
    #Plant parameters
    root_radius = float(nutrient[29]) #m
    root_length_density = float(nutrient[30])*100**2 #m/m3
    A_root = 2*np.pi*root_radius*root_length_density*Af*Df
        
    #=============================================================================
    #               Contaminant
    #=============================================================================    
    age = 0 #age of bioretention cell
    
    #inputs for Hydraulics
    QinP = 0.0
    QoverP = 0.0
    hp = design[3] #starting pond depth (m)
    s = parameters[2] #starting filter saturation
    hsz = parameters[3]*hPipe #starting submerged zone water level (m)
    hszP = hsz
    
    #inputs for Degradation
    contaminant = MCInput.loc[row,'Contaminant'].iloc[0]
    contam = contamDB[contaminant]
    
    cin = influent_Master[contaminant]
    max_cin = max(cin)
    
    HalfBio = MCInput.loc[row,'halfbio'].iloc[0]
    Kvol = MCInput.loc[row,'Kvol'].iloc[0]/(24*3600) #1/s
    Kd = MCInput.loc[row,'Kd'].iloc[0]
    alfak = MCInput.loc[row,'alfak'].iloc[0]
    cpBack = MCInput.loc[row,'cBack'].iloc[0] #must be > 0
    cBack = MCInput.loc[row,'cBack'].iloc[0] #must be > 0
    skBack = MCInput.loc[row,'skBack'].iloc[0] #must be > 0
    Bio = np.log(2)/(HalfBio*86400) #1/s
    Imax = MCInput.loc[row,'Imax'].iloc[0]*100**2 #mg/m^2*s
    Km = MCInput.loc[row,'Km'].iloc[0] #mg/L
    CPUmin = MCInput.loc[row,'CPUmin'].iloc[0] #mg P/L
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
    for y in range(0, lifetime):
        inC = []
        inW = []
        outC = []
        outW = []
        cp = []
        cS = []
        sKS = []
        
        vecQin, vecQinfl, vecQover, vecQpf, vecQinfp, vecQfs, vecQhc, vecQet, vecQinfsz, vecQpipe, vecHp, vecs, vecHsz = Hydro.run(hp,Ap,flow,rain,QinP,P,QoverP,\
        Cs,kWeir,expWeir,wWeir,hW,Kf,Af,Df,nf,s,hPipe,hsz,hszP,Dsz,nsz,dt,underdrain,ss,sfc,Ks,sh,sw,b,vPET,Ew,flagPIPE,flagLin,pd,np,dir,Index,JobName)
            
        cp, cS, sKS, seS, sekS, sekList, skList, seList, cfList, qList, BioDeg, Vol, PlantUptake = Deg.run(contaminant,np,n,dt,dz,Abott,hPipe,Kd,Bio,fe,\
        alfak,Kvol,Imax,Km,CPUmin,nf,s,alfa,ro,nsz,Dsz,cp,cftemp,sktemp,setemp,cS,sKS,cin,max_cin,Ap,A_root,cpBack, cBack, skBack, tau, Dm, dir,Index,JobName)            
        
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
            -(ro*Af*dz*sum(sktemp)+ ro*Af*Dsz*skBack + ro*Af*dz*sum(setemp) + fe*Kd*cBack*ro*Af*Dsz)*1000
        WaterRecovery = (WaterOut+WaterEnd)/(WaterIn+WaterStart)*100
        ContRecovery = (ContOut+ContEnd+ContReact)/(ContIn+ContStart)*100
        MassLoss = np.abs((ContIn+ContStart)-(ContOut+ContEnd+ContReact))
        r = {'MCIndex':MCIndex,'Media':media, 'Contaminant':contaminant, 'BRC Age':age, 'Water In':WaterIn, 'Water Out':WaterOut,\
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
        
    return r, RESULT, media, contaminant, MCIndex

def write_to_csv(Job, r, RESULT, media, contaminant, MCIndex):
    #RESULT = Annual data for each contaminant
    with open('OutputAnnualData'+Job+'.csv', 'a', newline='') as csvfile:
        Writer = csv.DictWriter(csvfile, delimiter=',',fieldnames=['MCIndex','Media', 'Contaminant', 'BRC Age', 'Water In', 'Water Out',
                       'Water Recovery', 'Contam In', 'Contam Out', 'Contam Recovery',
                    'Mass Uncertainty', 'Volatilization', 'Biodeg', 'Sorption', 'Uptake'])
        Writer.writerows(RESULT)
        
    
    #RESULT2 = Lifetime data for each contaminant
    resultDF = pd.DataFrame.from_dict(RESULT)
    subset1 = resultDF[resultDF['Contaminant']==contaminant]
    subset2 = subset1[subset1['Media']==media]
    LifeCont = np.sum(subset2['Contam In'])-np.sum(subset2['Contam Out'])
    LifeWater = np.sum(subset2['Water In'])
    LifeMass = np.sum(subset2['Mass Uncertainty'])
    r2 = {'MCIndex':MCIndex,'Media':media, 'Contaminant':contaminant, 'Lifetime Contam Removed':LifeCont, 'Lifetime Water Treated':LifeWater, 'Lifetime Mass Uncertainty':LifeMass}
    
    with open('OutputSummaryData'+Job+'.csv', 'a', newline = '') as csvfile2:
        Writer = csv.DictWriter(csvfile2, delimiter = ',',fieldnames = ['MCIndex','Media', 'Contaminant', 'Lifetime Contam Removed', 'Lifetime Water Treated', 'Lifetime Mass Uncertainty'])
        Writer.writerow(r2)
    
    return

def main():

    dir = os.getcwd()
    
    nodes = int(sys.argv[1])
    JobName = sys.argv[2]
    JobIndex = [int(ele) for ele in sys.argv[3:]]
    
    
    with open('OutputAnnualData'+JobName+'.csv', 'w', newline='') as csvfile:
        Writer = csv.writer(csvfile, delimiter=',')
        Writer.writerow(['MCIndex','Media', 'Contaminant', 'BRC Age', 'Water In', 'Water Out',
                       'Water Recovery', 'Contam In', 'Contam Out', 'Contam Recovery',
                    'Mass Uncertainty', 'Volatilization', 'Biodeg', 'Sorption', 'Uptake'])
    
    with open('OutputSummaryData'+JobName+'.csv', 'w', newline = '') as csvfile2:
        Writer = csv.writer(csvfile2, delimiter = ',')
        Writer.writerow(['MCIndex','Media', 'Contaminant', 'Lifetime Contam Removed', 'Lifetime Water Treated', 'Lifetime Mass Uncertainty'])
    
    parallel = Parallel(n_jobs = nodes, return_as = "generator_unordered")
    output_generator = parallel(delayed(run)(dir,y,JobName) for y in JobIndex)
    
    for y in JobIndex:
        write_to_csv(JobName, *next(output_generator))
        

if __name__ == "__main__":
    main()
