import sys, time, json; sys.path.insert(0, 'harness'); sys.path.insert(0, '.venv/lib/python3.12/site-packages')
import numpy as np
from vec.io import load_stage, lognorm
from vec.model import Model
from vec.score import raw_metrics, delta_gate
t=time.time()
C8,ct8,_,G=load_stage('E8.5'); C9,ct9,_,_=load_stage('E9.5')
M=Model(C8,ct8,C9,ct9,G); print('prep',time.time()-t)
rng=np.random.default_rng(1); X9=M.X9
idx=rng.permutation(X9.shape[0]); ref=X9[idx[:1706]]; half=X9[idx[1706:1706+1706]]
for name,cfg in [('identity',{}),('comp_m1',{'m':1}),('prior',{'prior_beta':1}),('prog1',{'prog_beta':1}),('mat1',{'mat_beta':1}),('c1',{'c':1}),('k063',{'kappa':0.63})]:
    X,ct,don,sh=M.generate(cfg,n=3000,seed=0)
    r=raw_metrics(X,half,ref); g=delta_gate(X,ref)
    print(name, {k:round(v,5) for k,v in r.items()}, g, 'lib',round(float(np.median(np.expm1(X.toarray()).sum(1))),1))
