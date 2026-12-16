import os, time, json, sys, resource
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
import torch as t, numpy as np
from torch import nn
from scipy.stats import t as student_t
t.set_num_threads(1); t.set_num_interop_threads(1)

class Model(nn.Module):
    def __init__(self, family):
        super().__init__(); self.family=family
        if family == "A":
            self.enc=nn.Linear(3,32); self.pos=nn.Parameter(t.zeros(16,32))
            self.net=nn.TransformerEncoder(nn.TransformerEncoderLayer(32,4,64,0,batch_first=True),2)
            self.head=nn.Linear(32,12)
        elif family == "C":
            self.net=nn.GRU(3,64,2,batch_first=True); self.head=nn.Linear(64,12)
        elif family in ("F","linear"):
            self.net=(nn.Linear(48,12) if family=="linear" else
                      nn.Sequential(nn.Linear(48,128),nn.Tanh(),nn.Linear(128,64),nn.Tanh(),nn.Linear(64,12)))
        else: raise ValueError(family)
    def forward(self,x):
        if self.family=="A":
            z=self.head(self.net(self.enc(x)+self.pos,mask=t.triu(t.ones(16,16,dtype=t.bool),1))[:,-1])
        elif self.family=="C": z=self.head(self.net(x)[0][:,-1])
        else: z=self.net(x.flatten(1))
        m,s=z.reshape(-1,2,2,3).unbind(1); s=s.clamp(-4,3).exp()
        if self.family=="F": s=s*(.1+x.square().mean(1)).sqrt()[:,None,:]*t.tensor([1.,2.])[None,:,None]
        return m,s
    def loss(self,x,y):
        m,s=self(x); return -t.distributions.StudentT(5,m,s).log_prob(y).mean()

def data(seed):
    r=np.random.default_rng(seed); a=np.zeros((1600,3),np.float32); v=np.ones(3)
    for i in range(1,len(a)):
        v=.08+.85*v+.07*a[i-1]**2; rho=.6 if i<800 else -.3
        e=r.standard_t(5,3)*np.sqrt(.6); e[1]=rho*e[0]+np.sqrt(1-rho*rho)*e[1]
        a[i]=.15*np.roll(a[i-1],1)+np.sqrt(v)*e
    def windows(lo,hi):
        ix=range(lo+16,hi-3)
        return t.tensor(np.stack([a[i-16:i] for i in ix])),t.tensor(np.stack([[a[i],a[i:i+4].sum(0)] for i in ix]))
    return windows(0,800),windows(800,1100)

def main(seed,family):
    start=time.perf_counter(); t.manual_seed(seed); (x,y),(v,w)=data(seed)
    model=Model(family); opt=t.optim.Adam(model.parameters(),lr=.003); curve=[]
    for ep in range(3):
        for i in range(0,len(x),64):
            opt.zero_grad(); loss=model.loss(x[i:i+64],y[i:i+64]); loss.backward(); opt.step()
        curve.append(float(model.loss(x,y).detach()))
    model.eval()
    with t.no_grad():
        tick=time.perf_counter(); m,s=model(v); latency=(time.perf_counter()-tick)/len(v)
        nll=float(model.loss(v,w)); coverage=float(((w-m).abs()<=float(student_t.ppf(.95,5))*s).float().mean())
        assert t.isfinite(m).all() and t.isfinite(s).all()
        assert t.allclose(model(v[:1])[0],m[:1],atol=1e-5)
    name=f"{seed}-{family}"; t.save(model.state_dict(),name+".pt.tmp"); os.replace(name+".pt.tmp",name+".pt")
    out={"seed":seed,"model":family,"nll":nll,"coverage":coverage,"params":sum(p.numel() for p in model.parameters()),"curve":curve,"seconds":time.perf_counter()-start,"latency":latency,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"shape":list(m.shape),"steps":3*((len(x)+63)//64)}
    with open(name+".json.tmp","w") as f: json.dump(out,f)
    os.replace(name+".json.tmp",name+".json"); print(out,flush=True)

if __name__=="__main__": main(int(sys.argv[1]),sys.argv[2])
