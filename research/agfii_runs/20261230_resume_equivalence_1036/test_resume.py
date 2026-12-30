"""AGFII exact mid-epoch TBPTT checkpoint-resume equivalence test.
CPU-only engineering test; deterministic synthetic tensors, not financial data.
"""
import os, random, hashlib, json, time, resource
import torch
from torch import nn

torch.set_num_threads(1)
SEED=93012026; T=128; CHUNK=16
class M(nn.Module):
    def __init__(self):
        super().__init__(); self.r=nn.GRU(4,8,batch_first=True); self.h=nn.Linear(8,2)
    def forward(self,x,h=None):
        z,h=self.r(x,h); return self.h(z),h

def data():
    g=torch.Generator().manual_seed(SEED)
    return torch.randn(1,T,4,generator=g), torch.randn(1,T,1,generator=g)

def init():
    torch.manual_seed(SEED); random.seed(SEED)
    m=M(); o=torch.optim.AdamW(m.parameters(),lr=1e-3); return m,o

def step(m,o,x,y,h,i):
    z,h=m(x[:,i:i+CHUNK],h)
    loss=(z[...,:1]-y[:,i:i+CHUNK]).square().mean()+z[...,1:].square().mean()*.01
    o.zero_grad(set_to_none=True); loss.backward(); o.step()
    return h.detach(),float(loss.detach())

def digest(m):
    b=b''.join(v.detach().cpu().numpy().tobytes() for v in m.state_dict().values())
    return hashlib.sha256(b).hexdigest()

def main():
    x,y=data(); start=time.perf_counter()
    m0,o0=init(); h=None; losses0=[]
    for i in range(0,T,CHUNK):
        h,l=step(m0,o0,x,y,h,i); losses0.append(l)
    reference=digest(m0)
    m1,o1=init(); h=None; losses1=[]
    for i in range(0,4*CHUNK,CHUNK):
        h,l=step(m1,o1,x,y,h,i); losses1.append(l)
    checkpoint={"model":m1.state_dict(),"optimizer":o1.state_dict(),"hidden":h,
      "cursor":4*CHUNK,"losses":losses1,"torch_rng":torch.get_rng_state(),
      "python_rng":random.getstate(),"seed":SEED}
    path=os.path.join(os.path.dirname(__file__),"resume.pt")
    tmp=path+".tmp"; torch.save(checkpoint,tmp); os.replace(tmp,path)
    ck=torch.load(path,map_location="cpu",weights_only=False)
    m2,o2=init(); m2.load_state_dict(ck["model"]); o2.load_state_dict(ck["optimizer"])
    h=ck["hidden"]; losses2=list(ck["losses"])
    torch.set_rng_state(ck["torch_rng"]); random.setstate(ck["python_rng"])
    for i in range(ck["cursor"],T,CHUNK):
        h,l=step(m2,o2,x,y,h,i); losses2.append(l)
    resumed=digest(m2)
    assert reference==resumed
    assert losses0==losses2 and torch.isfinite(torch.tensor(losses2)).all()
    print(json.dumps({"test":"exact_mid_epoch_resume_equivalence","seed":SEED,
      "chunks":T//CHUNK,"resume_after_chunks":4,"reference_sha256":reference,
      "resumed_sha256":resumed,"loss_sequences_equal":losses0==losses2,
      "all_losses_finite":True,"elapsed_seconds":time.perf_counter()-start,
      "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
      "threads":torch.get_num_threads(),"torch":torch.__version__,
      "checkpoint_bytes":os.path.getsize(path)},indent=2))

if __name__=="__main__": main()
