import os, time, json, resource
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, softmax
from scipy.stats import t as student_t

def data(seed):
    r=np.random.default_rng(seed); a=np.zeros((1600,3),np.float64); v=np.ones(3)
    for i in range(1,len(a)):
        v=.08+.85*v+.07*a[i-1]**2; rho=.6 if i<800 else -.3
        e=r.standard_t(5,3)*np.sqrt(.6); e[1]=rho*e[0]+np.sqrt(1-rho*rho)*e[1]
        a[i]=.15*np.roll(a[i-1],1)+np.sqrt(v)*e
    return a

def features(a,lo,hi):
    ix=np.arange(lo+16,hi-3)
    X=np.stack([a[i-16:i].reshape(-1) for i in ix]); Y=np.stack([a[i] for i in ix])
    return ix,X,Y

def fit_var(X,Y):
    Z=np.c_[np.ones(len(X)),X]; penalty=np.eye(Z.shape[1])*1e-3; penalty[0,0]=0
    return np.linalg.solve(Z.T@Z+penalty,Z.T@Y)

def fit_garch(e):
    df=5.; var=max(np.var(e),1e-6)
    def calc(th,ret=False):
        omega=np.exp(np.clip(th[0],-20,10)); p=softmax([th[1],th[2],0]); alpha=.999*p[0]; beta=.999*p[1]
        h=np.empty(len(e)); h[0]=var
        for i in range(1,len(e)): h[i]=omega+alpha*e[i-1]**2+beta*h[i-1]
        sc=np.sqrt(np.maximum(h,1e-10)*(df-2)/df); nll=-student_t.logpdf(e,df,loc=0,scale=sc).mean()
        if ret:return omega,alpha,beta,h,nll
        return nll
    res=minimize(calc,[np.log(var*.05),0.,2.],method='L-BFGS-B',options={'maxiter':150,'ftol':1e-9})
    return (*calc(res.x,True),bool(res.success),int(res.nit))

def fit_ewma(e):
    df=5.; var=max(np.var(e),1e-6)
    def calc(z,ret=False):
        alpha=float(expit(z[0])); h=np.empty(len(e)); h[0]=var
        for i in range(1,len(e)): h[i]=alpha*e[i-1]**2+(1-alpha)*h[i-1]
        sc=np.sqrt(np.maximum(h,1e-10)*(df-2)/df); nll=-student_t.logpdf(e,df,loc=0,scale=sc).mean()
        if ret:return alpha,h,nll
        return nll
    res=minimize(calc,[np.log(.06/.94)],method='L-BFGS-B',options={'maxiter':100,'ftol':1e-9})
    return (*calc(res.x,True),bool(res.success),int(res.nit))

def run(seed):
    start=time.perf_counter(); a=data(seed); ix,X,Y=features(a,0,800); iv,V,W=features(a,800,1100)
    B=fit_var(X,Y); Z=np.c_[np.ones(len(X)),X]; e=Y-Z@B
    g=[fit_garch(e[:,j]) for j in range(3)]; ew=[fit_ewma(e[:,j]) for j in range(3)]
    all_ix=np.arange(16,1100-3); all_X=np.stack([a[i-16:i].reshape(-1) for i in all_ix])
    all_mu=np.c_[np.ones(len(all_X)),all_X]@B; mu_by_i={int(i):m for i,m in zip(all_ix,all_mu)}
    vals={'GARCH':[],'EWMA':[]}; cover={'GARCH':[],'EWMA':[]}
    for i,x in zip(iv,V):
        m1=np.r_[1.,x]@B; m4=np.zeros(3); cur=x.reshape(16,3).copy()
        for _ in range(4):
            mh=np.r_[1.,cur.reshape(-1)]@B; m4+=mh; cur=np.vstack([cur[1:],mh[None,:]])
        target=np.stack([a[i],a[i:i+4].sum(0)])
        for name,models in [('GARCH',g),('EWMA',ew)]:
            scales=[]
            for j,model in enumerate(models):
                if name=='GARCH':
                    omega,alpha,beta,hist,nll,ok,nit=model
                    lastvar=omega+alpha*e[-1,j]**2+beta*hist[-1]
                else:
                    alpha,hist,nll,ok,nit=model
                    lastvar=alpha*e[-1,j]**2+(1-alpha)*hist[-1]
                # Update from the last train target through t-1 only.
                for t in range(797,int(i)):
                    resid=a[t]-mu_by_i[t]
                    if name=='GARCH': lastvar=omega+alpha*resid[j]**2+beta*lastvar
                    else: lastvar=alpha*resid[j]**2+(1-alpha)*lastvar
                if name=='GARCH':
                    hvars=[lastvar]
                    for _ in range(3): hvars.append(omega+(alpha+beta)*hvars[-1])
                else: hvars=[lastvar]*4
                scales.append([np.sqrt(max(hvars[0],1e-10)*3/5),np.sqrt(max(sum(hvars),1e-10)*3/5)])
            sc=np.array(scales).T; predmu=np.stack([m1,m4])
            vals[name].append(float(-student_t.logpdf(target,5,loc=predmu,scale=sc).mean()))
            cover[name].append(float(np.mean(np.abs(target-predmu)<=student_t.ppf(.95,5)*sc)))
    out={'seed':seed,'garch_nll':float(np.mean(vals['GARCH'])),'ewma_nll':float(np.mean(vals['EWMA'])),
         'garch_90pct_coverage':float(np.mean(cover['GARCH'])),'ewma_90pct_coverage':float(np.mean(cover['EWMA'])),
         'garch_fit_success':all(x[5] for x in g),'ewma_fit_success':all(x[3] for x in ew),
         'garch_iterations':[x[6] for x in g],'ewma_iterations':[x[4] for x in ew],
         'seconds':time.perf_counter()-start,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'threads':1}
    tmp=f'stat-{seed}.json.tmp'; open(tmp,'w').write(json.dumps(out,indent=2)); os.replace(tmp,f'stat-{seed}.json')
    print(json.dumps(out),flush=True)

if __name__=='__main__':
    for seed in [136021,136022,136023]: run(seed)
