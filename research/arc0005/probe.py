"""ARC-0005: synthetic, independent sequence windows; no financial data or execution.
Predefined gate: GRU >=5% lower Brier than best non-neural per regime,
for each seed; pooled paired bootstrap lower gain >0 in each regime.
Train-only scaling; test OOD reverses lag dependence, not a claimed market model.
"""
import json, time, resource, numpy as np, torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from torch import nn
torch.set_num_threads(1)

def data(seed,n,shift=False):
    r=np.random.default_rng(seed); x=r.normal(size=(n,12,1)).astype('float32')
    logit=1.4*x[:, -1,0]+(-1 if shift else 1)*1.2*x[:, -4,0]-.9
    p=1/(1+np.exp(-logit)); return x,(r.random(n)<p).astype('float32')

class GRU(nn.Module):
    def __init__(self):
        super().__init__(); self.r=nn.GRU(1,12,batch_first=True); self.h=nn.Linear(12,1)
    def forward(self,x): return self.h(self.r(x)[0][:,-1]).squeeze(-1)

def main():
    t=time.perf_counter(); records=[]; boot={k:[] for k in ['id','shift']}
    for s in [11,23,37]:
        torch.manual_seed(s); x,y=data(s,1800); m=x.mean(); sd=x.std(); x=(x-m)/sd
        lr=LogisticRegression(max_iter=500).fit(x.reshape(-1,12),y)
        net=GRU(); opt=torch.optim.AdamW(net.parameters(),lr=.01); xt=torch.tensor(x); yt=torch.tensor(y)
        ts=time.perf_counter()
        for _ in range(20):
            for idx in torch.randperm(len(y)).split(128):
                opt.zero_grad(); loss=nn.functional.binary_cross_entropy_with_logits(net(xt[idx]),yt[idx]); loss.backward(); opt.step()
        fit=time.perf_counter()-ts
        for k,shift in [('id',False),('shift',True)]:
            z,v=data(s+1000+(100 if shift else 0),600,shift); z=(z-m)/sd
            p=lr.predict_proba(z.reshape(-1,12))[:,1]
            with torch.no_grad(): q=net(torch.tensor(z)).sigmoid().numpy()
            prior=float(y.mean()); old=max(prior,1-prior); b={name:float(brier_score_loss(v,pr)) for name,pr in [('old_prior',np.full(len(v),old)),('correct_prior',np.full(len(v),prior)),('logistic',p),('gru',q)]}
            best=p if b['logistic']<=b['correct_prior'] else np.full(len(v),prior)
            gain=(best-v)**2-(q-v)**2; boot[k].extend(gain.tolist())
            records.append(dict(seed=s,regime=k,brier=b,relative_gain=float(gain.mean()/min(b['logistic'],b['correct_prior'])),fit_seconds=fit,train_positive=prior))
    ci={}; rng=np.random.default_rng(812)
    for k,values in boot.items():
        a=np.array(values); ci[k]=np.quantile(a[rng.integers(0,len(a),(2000,len(a)))].mean(1),[.025,.975]).tolist()
    print(json.dumps(dict(rows=records,ci=ci,gate=all(r['relative_gain']>=.05 for r in records) and all(v[0]>0 for v in ci.values()),parameters=sum(p.numel() for p in net.parameters()),wall_seconds=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2))
if __name__=='__main__': main()
