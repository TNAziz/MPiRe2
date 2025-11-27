#!/bin/bash

source ~/.bashrc
conda activate /usr/local/usrapps/mpire/lmweaver/env_mpire2 
JobName="MCNutrient2_$1"
Start="$((540*($1-1)+1))"
End="$((540*$1))"
JobIndex="$(seq $Start 1 $End)" #syntax is seq FIRST STEP LAST
python "MPiRe BRC MC Nutrient_051824.py" $LSB_DJOB_NUMPROC $JobName $JobIndex
conda deactivate
