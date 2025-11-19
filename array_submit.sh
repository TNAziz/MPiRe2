#!/bin/bash
#BSUB -J mpire_MC[1-40]  #job name AND job array, sytax is name[start-end]
#BSUB -n 8                #number of cores
#BSUB -q ccee		#specify queue
#BSUB -W 5500            #walltime limit in minutes
#BSUB -R "span[hosts=1]"	#all threads on the same node
#BSUB -o Output_%J_%I.out #output - %J is the job-id %I is the job-array index
#BSUB -e Error_%J_%I.err  #error - %J is the job-id %I is the job-array index 

source MCsubmit.sh $LSB_JOBINDEX
