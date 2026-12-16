import os, time, json, resource
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
import numpy as np, torch as t
from torch import nn
from scipy.stats import t as student_t
t.set_num_threads(1); t.set_num_interop_threads(1)
class Net(nn.Module):
 def __init__(self):
  super().__init__(); self.gru=nn.GRU(3,24,batch_first=True); self.head=nn.Linear(24,6)
 def forward(self,x,h=None):
  z,h=self.gru(x,h); a,b=self.head(z).chunk(2,-1); return a,b.clamp(-4,3).exp(),h
def nll(mu,scale,y): return -t.distributions.StudentT(5,mu,scale).log_prob(y).mean()
def data(seed):
 r=np.random.default_rng(seed); a=np.zeros((1100,3),np.float32); v=np.ones(3)
 for i in range(1,len(a)):
  v=.08+.85*v+.07*a[i-1]**2; rho=.6 if i<800 else -.3
  e=r.standard_t(5,3)*np.sqrt(.6); e[1]=rho*e[0]+np.sqrt(1-rho*rho)*e[1]
  a[i]=.15*np.roll(a[i-1],1)+np.sqrt(v)*e
 return t.tensor(a)
def run(seed):
 start=time.perf_counter(); t.manual_seed(seed); a=data(seed); model=Net(); opt=t.optim.AdamW(model.parameters(),lr=.002); records=[]
 for epoch in range(2):
  h=None; losses=[]
  for lo in range(0,768,32):
   x=a[lo:lo+32].unsqueeze(0); y=a[lo+1:lo+33].unsqueeze(0)
   opt.zero_grad(set_to_none=True); mu,s,h=model(x,h); loss=nll(mu,s,y); loss.backward(); opt.step(); h=h.detach(); losses.append(float(loss.detach()))
  p=f'seed-{seed}-epoch-{epoch+1}.pt'; t.save({'model':model.state_dict(),'seed':seed,'epoch':epoch+1},p+'.tmp'); os.replace(p+'.tmp',p)
  records.append({'epoch':epoch+1,'mean_chunk_nll':float(np.mean(losses)),'chunks':len(losses),'seconds':time.perf_counter()-start})
 model.eval(); h=None; preds=[]; scales=[]
 with t.no_grad():
  for lo in range(768,1099,32):
   x=a[lo:min(lo+32,1099)].unsqueeze(0); mu,s,h=model(x,h); preds.append(mu); scales.append(s)
  mu=t.cat(preds,1).squeeze(0); sc=t.cat(scales,1).squeeze(0); y=a[769:1100]
  val=float(nll(mu,sc,y)); cov=float(((y-mu).abs() <= student_t.ppf(.95,5)*sc).float().mean())
 out={'seed':seed,'params':sum(p.numel() for p in model.parameters()),'train':records,'validation_regime_shift_nll':val,'marginal_90pct_coverage':cov,'elapsed_seconds':time.perf_counter()-start,'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'threads':t.get_num_threads(),'chunk_len':32,'hidden_detached':True}
 with open(f'seed-{seed}.json.tmp','w') as f: json.dump(out,f,indent=2)
 os.replace(f'seed-{seed}.json.tmp',f'seed-{seed}.json')
 return out
if __name__=='__main__':
 for s in (136011,136012,136013): print(json.dumps(run(s)),flush=True)
