import bridge as B
import torch,random,numpy as np,networkx as nx,functools,copy,time,json,csv,math
from statistics import mean
args=B.args
home=B.root
out=B.run
gpu='cuda:0'
def dag_start(graph,target_nodes,knowledge_states,th):
    # Same traversal order and depth cap as AdaptiveCN, caching shared DAG prefixes.
    vals=knowledge_states[0].tolist()
    @functools.lru_cache(None)
    def dfs(k,left):
        if left==0 or vals[k]>th:return ()
        suffix=max((dfs(p,left-1) for p in graph.predecessors(k)),key=len,default=())
        return (k,)+suffix
    path=max((dfs(t,30) for t in target_nodes),key=len)
    return (path[-1] if path else target_nodes[0]),list(reversed(path))
def choose(agent,knows,state,difficulty,path,target):
    if len(set(knows))==1:
        if len(knows)>1:random.random()
        return knows[0]
    if args.tag!='04' or not path:return agent.take_action(knows,state,difficulty)
    options=list(dict.fromkeys(knows))
    if len(options)==1:return options[0]
    weights=agent.actor(state)[0,options].tolist()
    return random.choices(options,weights=[w*0.3**path.count(k)*(0.35 if path[-1]==k else 1) for k,w in zip(options,weights)])[0]
def metrics(rows):
    gains=[r['gain'] for r in rows]
    pre=sum(r['initial']>.5 for r in rows)
    post=sum(r['final']>.5 for r in rows)
    return dict(n=len(rows),Mean=mean(gains),Best=max(gains),calculate=(post-pre)/(len(rows)-pre) if len(rows)>pre else None,pre=pre,post=post,negative=sum(x<0 for x in gains),repeat=mean(1-len(set(r['path']))/len(r['path']) for r in rows),reward=mean(s['l_reward'] for r in rows for s in r['steps'][:-1]),p_reward=mean(s['p_reward'] for r in rows for s in r['steps'][:-1]))
def run(env,pre,sim,ac,rollout,hgnn,DIMKT):
    ds=B.ds;n=B.n
    split=B.read(home/(ds+'.json'))
    G=nx.DiGraph();G.add_nodes_from(B.support);G.add_edges_from(B.P);G.cached_undirected=G.to_undirected()
    if args.tag in ('05','06'):
        import PPO_Pre
        assert nx.is_directed_acyclic_graph(G)
        PPO_Pre.Find_Longest_Path_With_Threshold=dag_start
    S=nx.DiGraph(B.S)
    hg=hgnn(n,n,n//4,n//4,n//4,n-3*(n//4),12)
    dm=DIMKT(n,n,.01,n,40,95,10)
    agents=[pre,sim,ac]
    # Prevent float32 log(0) and overflow of reciprocal in actor losses.
    # Leave ordinary probabilities unchanged; random.choices normalises weights.
    def safe_probs(module, inputs, outputs):
        return outputs.clamp_min(1e-30)
    for agent in agents:
        agent.actor.register_forward_hook(safe_probs)
    B.save(out/'numerics.json',dict(actor_probability_floor=1e-30))
    models={'hgnn':hg,'dimkt':dm}
    for a,k in zip(agents,['pre','sim','dif']):
        for f in ['actor','critic']:models[k+'_'+f]=getattr(a,f)
    original=home.parent/'reproduction/runs/minimal'/f'{ds}_100_5/agents.pt'
    def load(p):
        d=torch.load(p,map_location='cpu',weights_only=True)
        for k,net in models.items():net.load_state_dict(d[k])
    parent=(home/'runs/01' if args.tag=='05' else home/'long_runs/05')/ds
    chosen=B.read(parent/'best.json')
    original=parent/('epoch%02d.pt'%chosen['epoch'])
    load(original)
    B.save(out/'parent.json',dict(source=str(original.relative_to(home)),sha256=B.hashlib.sha256(original.read_bytes()).hexdigest(),score=chosen['score'],penalty=args.tag=='06'))
    for net in (hg,dm):net.eval().requires_grad_(False).to(gpu)
    def adapt(a):
        get=a.memory.get
        def batch(size,device):
            x,y,r,z,d=get(size,device)
            if a is ac:return x.squeeze(1),y,r.reshape(-1,1),z.squeeze(1),d.reshape(-1,1)
            return x,y,r.reshape(-1,1,1),z,d.reshape(-1,1,1)
        a.memory.get=batch
    for a in agents:adapt(a)
    kt=env.KT_model
    forward=kt.forward_state
    @functools.lru_cache(24000)
    def cached(q,a):return forward(q,a)[:,-1:,:].clone()
    kt.forward_state=lambda q,a:cached(tuple(q),tuple(a))
    cache={}
    dif=torch.tensor([B.diff[str(i)]*10 for i in range(n)],device=gpu).long()
    def encode(inputs):
        keys=[(tuple(q),tuple(a)) for q,a in inputs]
        missing=list(dict.fromkeys(k for k in keys if k not in cache))
        if len(cache)>70000:
            cache.clear()
            missing=list(dict.fromkeys(keys))
        if missing:
            width=max(len(k[0]) for k in missing)
            arr=torch.tensor([[list(v)+[0]*(width-len(v)) for v in k] for k in missing],device=gpu)
            q,a=arr.unbind(1);sd=dif[q]
            dm.lengths=torch.tensor([len(k[0]) for k in missing],device=gpu)
            emb=torch.cat((hg.Edp_emb(sd),hg.Eddp_emb(q),hg.Edl_emb(sd),hg.Eddl_emb(q)),dim=2)
            y=dm(q,q,sd,sd,a,q+1,q+1,sd+1,sd+1,emb).cpu()
            cache.update(zip(missing,y.split(1)))
        return [cache[k] for k in keys]
    def batch_run(rows,L,train):
        jobs=[rollout(copy.copy(env),pre,sim,ac,r,L,G,S,train,choose) for r in rows]
        states=[next(j) for j in jobs]
        for i in range(L):
            states=[j.send(x) for j,x in zip(jobs,encode(states))]
        return states
    def evaluate(rows,L,seed,training=False):
        random.seed(seed)
        results=[];loss=[]
        for i in range(0,len(rows),64):
            with torch.no_grad():results.extend(batch_run(rows[i:i+64],L,training))
            if training:
                for a in agents:
                    a.learn()
                loss.append([*pre.loss,*sim.loss])
        return results,loss
    def savepaths(key,rows):
        with (out/(key+'.jsonl')).open('w',encoding='utf8') as f:
            for r in rows:print(json.dumps(r,allow_nan=False),file=f)
    def log(name,row):
        f=out/(name+'.csv')
        exists=f.exists()
        with f.open('a',newline='') as h:
            w=csv.DictWriter(h,fieldnames=list(row))
            if not exists:w.writeheader()
            w.writerow(row)
    def benchmark():
        for L in [5,10]:
            for seed in range(2026,2029):
                rows,_=evaluate(split['test'],L,seed)
                savepaths(f'test_{L}_{seed}',rows)
                log('test',dict(length=L,seed=seed,**metrics(rows)))
                print('TEST',ds,L,seed,metrics(rows)['Mean'],flush=True)
    if False:
        chosen=B.read(home/'runs/01'/ds/'best.json')
        load(home/'runs/01'/ds/('epoch%02d.pt'%chosen['epoch']))
        benchmark()
        return
    best=-float('inf')
    for e in range(args.rounds+1):
        start=time.time()
        train=[];loss=[]
        if e:
            tr=split['train'].copy()
            random.Random(8800+100*int(args.tag)+e).shuffle(tr)
            train,loss=evaluate(tr,5,5200+100*int(args.tag)+e,True)
            savepaths(f'train{e:02}',train)
        assert all(torch.isfinite(t).all() for net in models.values() for t in net.state_dict().values())
        torch.save({k:m.state_dict() for k,m in models.items()},out/f'epoch{e:02}.pt')
        result=dict(epoch=e)
        for L in [5,10]:
            rows,_=evaluate(split['valid'],L,944)
            savepaths(f'valid{e:02}_{L}',rows)
            result.update({'v'+str(L)+'_'+k:v for k,v in metrics(rows).items()})
        score=(result['v5_Mean']+result['v10_Mean'])/2
        if e and score>best:
            best=score;B.save(out/'best.json',dict(epoch=e,score=score))
        result.update(score=score,best=best if e else "",seconds=time.time()-start,peakMiB=torch.cuda.max_memory_allocated()/1048576)
        result.update({'train_'+k:metrics(train)[k] if train else '' for k in metrics(rows)})
        for j,k in enumerate(['pre_actor_loss','pre_critic_loss','sim_actor_loss','sim_critic_loss']):
            result[k]=mean(t[j] for t in loss) if loss else ''
        for k,a in zip(('pre','sim','ac'),agents):
            result[k+'_updates']=int(next(iter(a.actor_optimizer.state.values()))['step']) if e else 0
        penalties=[s['penalty'] for t in train for s in t['steps'][:-1]]
        result.update(penalized=sum(p>0 for p in penalties),sum_penalty=sum(penalties))
        log('epochs',result)
        print(ds,e,'valid',result['v5_Mean'],result['v10_Mean'],'score',score,'time',result['seconds'],flush=True)
        if e==0:baseline=result
        if any(result[k]<baseline[k]-.03 for k in ['v5_Mean','v10_Mean']):
            print('WARNING: validation loss above 0.03',flush=True)
            log('alerts',dict(epoch=e,v5=result['v5_Mean'],v10=result['v10_Mean'],base5=baseline['v5_Mean'],base10=baseline['v10_Mean']))
        if e==10 and args.tag=='05':
            old=list(csv.DictReader((home/'runs/05'/ds/'epochs.csv').open()))
            new=list(csv.DictReader((out/'epochs.csv').open()))
            delta=max(abs(float(x[k])-float(y[k])) for x,y in zip(old,new) for k in ('v5_Mean','v10_Mean','score','v5_repeat','v10_repeat'))
            print('First ten epochs vs previous run: max absolute change',delta,flush=True)
    chosen=B.read(out/'best.json')
    load(out/('epoch%02d.pt'%chosen['epoch']))
    benchmark()
    B.save(out/'done.json',chosen)

