"""Data, compatibility and diagnostic helpers only. Launch from DLELP.py."""
import argparse,os,time,sys,random,csv,json,hashlib,importlib.util as util
from pathlib import Path
import torch,numpy as np,networkx as nx
root=Path(__file__).resolve().parents[2]
os.chdir(Path(__file__).resolve().parent)
p=argparse.ArgumentParser()
p.add_argument('ds',choices=['assist09','junyi'])

p.add_argument('--tag',required=True)
p.add_argument('--rounds',type=int,default=10)
p.add_argument('--seed',type=int,default=2026)
p.set_defaults(upstream_pop=False,device='cpu',steps=5)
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
original=root.parent/'reproduction'
folder=original/'inputs'/ds
graphs=(root/'expanded' if args.tag in ('05','06') else original)/'graphs'/ds
weights=original/'kt'/ds/'final'/'trained_model.pt'
run=root/'long_runs'/args.tag/ds
assert args.tag in ('05','06') and args.rounds==100
run.mkdir(exist_ok=False,parents=True)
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
files=[weights,graphs/'prerequisite2.json',graphs/'similarity.json',root/(ds+'.json'),folder/'concept_difficulty.json',folder/'bank.json',folder/'supported.json',folder/'history.json']
save(run/'config.json',dict(**vars(args),p_edges=len(P),s_edges=len(S),supported=len(support),torch=torch.__version__,sha256={str(f.relative_to(root.parent)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}))
def params():
    return dict(learning_order=list(range(n)),items={str(k):dict(knowledge=k,attribute={'difficulty':diff[str(k)]}) for k in range(n)},know_item={k:[k] for k in range(n)},configuration=dict(order_ratio=1,review_times=1,initial_steps=0))
def pick(k,mastery):
    # Eq.14: expose traceable qid after the author's concept-space AC choice.
    assert k in support
    return min(bank[str(k)],key=lambda x:(abs(x[1]-mastery),-x[2],x[0]))
