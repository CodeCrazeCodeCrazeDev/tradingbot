"""Reproducible synthetic-only volatility-shift control experiment.
One thread; no network/data access. Not a market benchmark.
"""
import os
os.environ["OMP_NUM_THREADS"]="1"
os.environ["MKL_NUM_THREADS"]="1"
os.environ["OPENBLAS_NUM_THREADS"]="1"
import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln

SEED=20261219
N=1800
TRAIN=1200
VALID=1500
NU=7.0
def simulate():
    rng=np.random.default_rng(SEED)
    z=rng.standard_t(NU,size=N)/np.sqrt(NU/(NU-2))
    v=np.empty(N); r=np.empty(N); v[0]=1.
    for i in range(N):
        if i:
            omega,alpha,beta=(.04,.08,.88) if i<TRAIN else (.16,.12,.72)
            v[i]=omega+alpha*r[i-1]**2+beta*v[i-1]
        r[i]=np.sqrt(v[i])*z[i]
    return r
def garch_nll(p,x):
    om,a,b=p; h=np.empty(len(x)); h[0]=np.var(x)
    for i in range(1,len(x)): h[i]=om+a*x[i-1]**2+b*h[i-1]
    return .5*np.sum(np.log(h)+x*x/h)
def ewma(x,start,end,lam=.94):
    h=np.mean(x[:start]**2); out=[]
    for i in range(start,end):
        out.append(h); h=lam*h+(1-lam)*x[i]**2
    return np.asarray(out)
def garch(x,start,end,p):
    om,a,b=p; h=np.var(x[:start]); out=[]
    for i in range(start,end):
        out.append(h); h=om+a*x[i]**2+b*h
    return np.asarray(out)
def nlls(x,h):
    h=np.maximum(h,1e-12); gaussian=.5*np.log(2*np.pi*h)+x*x/(2*h)
    scale=np.sqrt(h*(NU-2)/NU)
    student=-(gammaln((NU+1)/2)-gammaln(NU/2)-.5*np.log(NU*np.pi)
              -np.log(scale)-(NU+1)/2*np.log1p((x/scale)**2/NU))
    return gaussian,student
def main():
    r=simulate()
    fit=minimize(lambda p:garch_nll(p,r[:TRAIN]),[.05,.08,.85],
        method="SLSQP",bounds=[(1e-6,None),(1e-5,.4),(1e-5,.98)],
        constraints=[{"type":"ineq","fun":lambda p:.999-p[1]-p[2]}],
        options={"maxiter":300})
    assert fit.success and fit.x[1]+fit.x[2]<.999
    output={"seed":SEED,"n":N,"train":TRAIN,"validation":[TRAIN,VALID],
            "heldout_shift":[VALID,N],"nu_fixed":NU,"garch_parameters":fit.x.tolist(),
            "scores":{}}
    for label,start,end in [("validation",TRAIN,VALID),("heldout",VALID,N)]:
        x=r[start:end]; output["scores"][label]={}
        for name,h in [("EWMA",ewma(r,start,end)),("GARCH",garch(r,start,end,fit.x))]:
            g,t=nlls(x,h)
            output["scores"][label][name]={"gaussian_nll":float(g.mean()),
                "student_t7_nll":float(t.mean()),"mean_variance":float(h.mean())}
    x=r[VALID:]; d=nlls(x,garch(r,VALID,N,fit.x))[1]-nlls(x,ewma(r,VALID,N))[1]
    rng=np.random.default_rng(991); means=[]
    for _ in range(500):
        idx=[]
        while len(idx)<len(d):
            st=int(rng.integers(0,len(d))); idx.extend([(st+k)%len(d) for k in range(10)])
        means.append(np.mean(d[np.asarray(idx[:len(d)])]))
    output["paired_student_t_nll_difference_garch_minus_ewma"]=float(d.mean())
    output["circular_block_bootstrap_95ci_block10"]=np.quantile(means,[.025,.975]).tolist()
    print(output)
if __name__=="__main__": main()
