"""AGFII TBPTT gradient-scope and exact checkpoint-resume smoke; synthetic only."""
import copy, json, platform, resource, time
import torch
torch.set_num_threads(1)
torch.manual_seed(20261226)
class TinyGRU(torch.nn.Module):
    def __init__(self):
        super().__init__(); self.gru=torch.nn.GRU(3,8,batch_first=True); self.head=torch.nn.Linear(8,1)
    def forward(self,x,hidden=None):
        z,hidden=self.gru(x,hidden); return self.head(z),hidden
def train_chunk(model,optimizer,x,y,hidden):
    optimizer.zero_grad(set_to_none=True); pred,h=model(x,hidden); loss=(pred-y).square().mean()
    loss.backward(); finite=all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters())
    optimizer.step(); return float(loss.detach()),h.detach(),bool(finite)
def main():
    start=time.perf_counter(); g=torch.Generator().manual_seed(44)
    x=torch.randn(1,24,3,generator=g); y=.4*x[:,:,0:1]-.2*x[:,:,1:2]
    m=TinyGRU(); x1=x[:,:8].clone().requires_grad_(True); p1,h1=m(x1)
    ((p1-y[:,:8]).square().mean()).backward(); prior_grad=x1.grad.clone()
    x2=x[:,8:16].clone().requires_grad_(True); p2,_=m(x2,h1.detach())
    ((p2-y[:,8:16]).square().mean()).backward()
    gs={"hidden_detached":h1.detach().grad_fn is None,"prior_chunk_input_grad_unchanged":torch.equal(prior_grad,x1.grad),
        "current_chunk_input_gradient_finite":bool(torch.isfinite(x2.grad).all()),
        "model_gradients_finite":all(p.grad is None or torch.isfinite(p.grad).all() for p in m.parameters())}
    base=TinyGRU(); a=copy.deepcopy(base); oa=torch.optim.Adam(a.parameters(),lr=1e-3)
    la,ha,oka=train_chunk(a,oa,x[:,:8],y[:,:8],None); lb,hb,okb=train_chunk(a,oa,x[:,8:16],y[:,8:16],ha)
    c=copy.deepcopy(base); oc=torch.optim.Adam(c.parameters(),lr=1e-3)
    lc,hc,okc=train_chunk(c,oc,x[:,:8],y[:,:8],None)
    ck={"model":copy.deepcopy(c.state_dict()),"optimizer":copy.deepcopy(oc.state_dict()),"hidden":hc.clone()}
    d=TinyGRU(); d.load_state_dict(ck["model"]); od=torch.optim.Adam(d.parameters(),lr=1e-3); od.load_state_dict(ck["optimizer"])
    ld,hd,okd=train_chunk(d,od,x[:,8:16],y[:,8:16],ck["hidden"])
    pd=max((u-v).abs().max().item() for u,v in zip(a.parameters(),d.parameters())); hdif=(hb-hd).abs().max().item()
    passed=all(gs.values()) and pd==0 and hdif==0 and all((oka,okb,okc,okd))
    return {"python":platform.python_version(),"torch":torch.__version__,"threads":torch.get_num_threads(),
      "data":"fixed-seed synthetic [1,24,3], chronological chunks of 8","gradient_scope":gs,
      "resume":{"chunk1_loss_uninterrupted":la,"chunk1_loss_checkpointed":lc,"chunk2_loss_uninterrupted":lb,
        "chunk2_loss_resumed":ld,"max_parameter_abs_difference":pd,"max_hidden_abs_difference":hdif,
        "all_gradients_finite":all((oka,okb,okc,okd))},"runtime_seconds":time.perf_counter()-start,
      "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
      "acceptance":"PASS" if passed else "FAIL",
      "limitations":"Toy synthetic engineering harness; not pinned integration, not financial forecasting or qualification."}
if __name__=="__main__": print(json.dumps(main(),indent=2,sort_keys=True))
