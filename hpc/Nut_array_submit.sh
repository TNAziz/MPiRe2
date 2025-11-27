#!/bin/bash
#BSUB -J nutrient_BC[1-10]  #job name AND job array, sytax is name[start-end]
#BSUB -n 8                #number of cores
#BSUB -W 4500          #walltime limit in min
#BSUB -q ccee
#BSUB -R "span[hosts=1]"	#all threads on the same node
#BSUB -o Output_%J_%I.out #output - %J is the job-id %I is the job-array index
#BSUB -e Error_%J_%I.err  #error - %J is the job-id %I is the job-array index 

source Nutsubmit.sh $LSB_JOBINDEX
