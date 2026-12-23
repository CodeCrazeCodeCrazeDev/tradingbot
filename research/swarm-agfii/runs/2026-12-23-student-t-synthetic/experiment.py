"""AGFII synthetic one-step Student-t screening; research-only, no execution APIs."""
import json, math, time, resource
import numpy as np
import torch
from scipy import optimize, special
from scipy.stats import t as student_t

torch.set_num_threads(1)

def generate(seed, n=1900):
    rng=np.random.default_rng(seed)
    z=rng.standard_t(6,size=n)/np.sqrt(6/4)
    r=np.zeros(n,dtype=np.float64); h=np.zeros(n); h[0]=1e-4
    for i in range(1,n):
        omega,alpha,beta=(1e-4,.07,.90) if i<1300 else (3e-4,.12,.84)
        h[i]=omega+alpha*r[i-1]**2+beta*h[i-1]
        r[i]=np.sqrt(h[i])*z[i]
    return r

def fit_garch_qmle(y):
    v0=max(np.var(y),1e-8)
    def objective(p):
        om,a,b=p; h=v0; loss=0.
        for i in range(1,len(y)):
            loss += np.log(h)+y[i]**2/h
            h=om+a*y[i]**2+b*h
        return loss/(len(y)-1)
    res=optimize.minimize(objective,[v0*.05,.08,.88],method="SLSQP",
        bounds=[(1e-10,None),(.001,.35),(.1,.98)],
        constraints=[{"type":"ineq","fun":lambda p:.995-p[1]-p[2]}],
        options={"maxiter":120,"ftol":1e-9})
    return res.x, bool(res.success)

def ewma_path(y, alpha, initial):
    out=np.empty(len(y)); v=initial
    for i,x in enumerate(y):
        out[i]=v; v=alpha*x*x+(1-alpha)*v
    return out

def student_t_nll(y,mu,scale,df=6.):
    z=(y-mu)/scale
    return -(special.gammaln((df+1)/2)-special.gammaln(df/2)
      -.5*np.log(df*np.pi)-np.log(scale)-((df+1)/2)*np.log1p(z*z/df))

def run(seed):
    started=time.perf_counter(); r=generate(seed)
    train_end,test_start=1000,1300
    train,test=r[:train_end],r[test_start:]
    params,ok=fit_garch_qmle(train); om,a,b=params
    gv=np.empty(len(r)); gv[0]=np.var(train)
    for i in range(1,len(r)): gv[i]=om+a*r[i-1]**2+b*gv[i-1]
    gscale=np.sqrt(np.maximum(gv[test_start:]*(4/6),1e-12))
    alphas=np.array([.03,.05,.08,.12,.18,.25])
    scores=[]
    for alpha in alphas:
        v=ewma_path(train[1:],alpha,np.var(train))
        scores.append(np.mean(np.log(v)+train[1:]**2/v))
    alpha=float(alphas[np.argmin(scores)])
    ev=ewma_path(r[1:test_start],alpha,np.var(train))[-1]; evs=[]
    for i in range(test_start,len(r)):
        evs.append(ev); ev=alpha*r[i]**2+(1-alpha)*ev
    escale=np.sqrt(np.maximum(np.asarray(evs)*(4/6),1e-12))
    X=np.stack([r[i-16:i] for i in range(16,train_end)]); Y=r[16:train_end]
    xm=X.mean(0); xs=X.std(0)+1e-6
    torch.manual_seed(seed)
    model=torch.nn.Sequential(torch.nn.Linear(16,24),torch.nn.Tanh(),torch.nn.Linear(24,2))
    optimizer=torch.optim.Adam(model.parameters(),lr=.006)
    xt=torch.tensor((X-xm)/xs,dtype=torch.float32); yt=torch.tensor(Y,dtype=torch.float32)
    for _ in range(8):
        for ids in torch.arange(len(yt)).split(128):
            out=model(xt[ids]); mu=out[:,0]
            scale=torch.nn.functional.softplus(out[:,1])+1e-3; z=(yt[ids]-mu)/scale
            loss=-(torch.lgamma(torch.tensor(3.5))-torch.lgamma(torch.tensor(3.))
                -.5*torch.log(torch.tensor(6*math.pi))-torch.log(scale)
                -3.5*torch.log1p(z*z/6)).mean()
            optimizer.zero_grad(); loss.backward(); optimizer.step()
    XX=np.stack([r[i-16:i] for i in range(test_start,len(r))])
    with torch.no_grad():
        out=model(torch.tensor((XX-xm)/xs,dtype=torch.float32))
        mm=out[:,0].numpy(); ms=(torch.nn.functional.softplus(out[:,1])+1e-3).numpy()
    forecasts={"garch_student_t":(np.zeros_like(test),gscale),
      "ewma_student_t":(np.zeros_like(test),escale),"mlp_student_t":(mm,ms)}
    nll={k:float(student_t_nll(test,*v).mean()) for k,v in forecasts.items()}
    q=student_t.ppf(.95,df=6)
    coverage={k:float(np.mean(np.abs(test-v[0])<=q*v[1])) for k,v in forecasts.items()}
    return {"seed":seed,"garch_qmle_success":ok,"garch_parameters":params.tolist(),
      "ewma_alpha":alpha,"test_observations":len(test),"test_nll":nll,
      "coverage90":coverage,"seconds":time.perf_counter()-started}

if __name__=="__main__":
    results=[run(s) for s in (3101,3102,3103)]
    keys=list(results[0]["test_nll"])
    means={k:float(np.mean([r["test_nll"][k] for r in results])) for k in keys}
    diff=np.array([r["test_nll"]["mlp_student_t"]-r["test_nll"]["garch_student_t"] for r in results])
    half=4.302653*diff.std(ddof=1)/np.sqrt(len(diff))
    print(json.dumps({"results":results,"mean_test_nll":means,
      "mlp_minus_garch_seed_mean":float(diff.mean()),
      "paired_seed_t95_ci":[float(diff.mean()-half),float(diff.mean()+half)],
      "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
      "torch_threads":torch.get_num_threads()},indent=2))
