#! /usr/bin/bash

cd "/mnt/d/code/WASB-SBDT/src"
#pwd
#echo fuck
#exit

/root/anaconda3/bin/conda run -n skateformer python main.py --config-name=eval dataset=badminton model=wasb detector.model_path=../pretrained_weights/wasb_badminton_best.pth.tar

#/root/anaconda3/bin/conda init
#/root/anaconda3/bin/conda activate skateformer
#/root/anaconda3/bin/conda run -n skateformer python main.py --config-name=eval dataset=badminton model=wasb detector.model_path=../pretrained_weights/wasb_badminton_best.pth.tar
