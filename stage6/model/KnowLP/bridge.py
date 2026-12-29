"""Data, compatibility and diagnostic helpers only. Launch from DLELP.py."""
import argparse,os,time,sys,random,csv,json,hashlib,importlib.util as util
from pathlib import Path
import torch,numpy as np,networkx as nx
root=Path(__file__).resolve().parents[2]
os.chdir(Path(__file__).resolve().parent)
p=argparse.ArgumentParser()
p.add_argument('ds',choices=['assist09','junyi'])
p.add_argument('--students',type=int,choices=[1,10,100],default=1)
p.add_argument('--steps',type=int,default=5,choices=[5,10,15,20])
p.add_argument('--seed',type=int,default=2026)
p.add_argument('--rounds',type=int,default=1)
p.add_argument('--tag',default='minimal')
p.add_argument('--device',choices=['cpu','cuda:0'],default='cpu')
p.add_argument('--upstream-pop',action='store_true')
p.set_defaults(sync=False)
args=p.parse_args()
device=torch.device(args.device)
torch.set_num_threads(1)
random.seed(args.seed);np.random.seed(args.seed);torch.manual_seed(args.seed)
assert sys.version_info[:2]==(3,9)
s=util.spec_from_file_location('AC','__pycache__/AC.cpython-39.pyc')
ac=util.module_from_spec(s);sys.modules['AC']=ac;s.loader.exec_module(ac)
ac.device=device
floors=0
start=time.perf_counter()
ds=args.ds
folder=root/'inputs'/ds
graphs=root/'../reproduction'/'graphs'/ds
weights=root/'../reproduction'/'kt'/ds/'final'/'trained_model.pt'
ckpt=root/'../reproduction/runs/minimal'/f'{ds}_100_5/agents.pt'
run=root/'runs'/str(args.seed)/f'{ds}_{args.students}_{args.steps}'
run.mkdir(exist_ok=True,parents=True)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
support=set(read(folder/'supported.json'))
bank=read(folder/'bank.json')
hist=read(folder/'history.json')
diff=read(folder/'concept_difficulty.json')
n=len(diff)
def allowed(edges):return [(a,b) for a,b in edges if a in support and b in support and a!=b]
P=allowed(read(graphs/'prerequisite2.json'))
S=allowed(read(graphs/'similarity.json'))
assert P and S and nx.is_directed_acyclic_graph(nx.DiGraph(P))
files=[ckpt,weights,graphs/'prerequisite2.json',graphs/'similarity.json',folder/'dataRec',folder/'concept_difficulty.json',folder/'bank.json',folder/'supported.json',folder/'history.json']
save(run/'config.json',dict(**vars(args),p_edges=len(P),s_edges=len(S),supported=len(support),torch=torch.__version__,sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}))
def params():
    return dict(learning_order=list(range(n)),items={str(k):dict(knowledge=k,attribute={'difficulty':diff[str(k)]}) for k in range(n)},know_item={k:[k] for k in range(n)},configuration=dict(order_ratio=1,review_times=1,initial_steps=0))
log=(run/'paths.jsonl').open('w',encoding='utf8')
def record(row):
    print(json.dumps(row,allow_nan=False),file=log,flush=True)
def pick(k,mastery):
    # Eq.14: expose traceable qid after the author's concept-space AC choice.
    assert k in support
    return min(bank[str(k)],key=lambda x:(abs(x[1]-mastery),-x[2],x[0]))
def checkpoint(pre,sim,ac,hgnn,dimkt):
    obj={}
    for label,agent in zip(['pre','sim','dif'],[pre,sim,ac]):
        for kind in ['actor','critic']:obj[label+'_'+kind]=getattr(agent,kind).state_dict()
    obj.update(hgnn=hgnn.state_dict(),dimkt=dimkt.state_dict())
    bad=[(k,key) for k,state in obj.items() for key,t in state.items() if not torch.isfinite(t).all()]
    assert not bad,bad
    if args.students==100:torch.save(obj,run/'agents.pt')
    def updates(opt):
        return int(next(iter(opt.state.values()))['step']) if opt.state else 0
    save(run/'runtime.json',dict(elapsed=time.perf_counter()-start,ac_floor_calls=floors,updates=[updates(a.actor_optimizer) for a in (pre,sim,ac)],cuda_reserved=torch.cuda.max_memory_reserved(),cuda_peak=torch.cuda.max_memory_allocated()))

