"""Chronological next-response fit within the preassigned KT partition."""
import os
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import sys, json, csv, difflib, time, random, copy, hashlib
from pathlib import Path
import duckdb, numpy as np, torch, psutil
from sklearn.metrics import roc_auc_score
from torch.nn import functional as F
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MODEL=HERE.parent/'work/KnowLP'
sys.path.insert(0,str(MODEL))
from dkt import DKT
SEED=20261214
T=100
B=128
def dump(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def csvout(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
def score(y,p):
    y=y.astype('float64');p=p.astype('float64')
    eps=np.finfo('float32').eps; pp=np.clip(p,eps,1-eps)
    return {'n':len(y),'auc':float(roc_auc_score(y,p)),'accuracy':float(np.mean(y==(p>=.5))),'logloss':float(-np.mean(y*np.log(pp)+(1-y)*np.log1p(-pp))),'brier':float(np.mean((y-p)**2)),'mean_p':float(p.mean()),'observed':float(y.mean())}
def train(ds,epochs,full=False):
    t=time.time()
    device='cuda:0'
    print(ds,epochs,flush=True)
    torch.manual_seed(SEED);random.seed(SEED);np.random.seed(SEED)
    torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats()
    path=ROOT/'data/processed'/ds
    out=HERE/ds;out.mkdir(exist_ok=True)
    c=duckdb.connect()
    c.execute("set memory_limit='1200MB';set threads=2;set preserve_insertion_order=false")
    path=path.as_posix()
    q=c.execute
    q(f"create view kt as from '{path}/events.parquet' where part='kt'")
    cut,upper,ntot,nstu,ntrain=q("""select quantile_disc(ts,.9),max(ts),count(*),count(distinct uid),countif(ts<=(select quantile_disc(ts,.9) from kt)) from kt""").fetchone()
    if full:
        epochs=json.loads((out/'best.json').read_text())['epoch']
        cut=upper
        ntrain=ntot
        out=out/'final';out.mkdir(exist_ok=True)
        print('refit on full KT',epochs,flush=True)
    NC=q(f"select count(*) from read_csv_auto('{path}/skills.csv')").fetchone()[0]
    links=q(f"select qid,kid from read_csv_auto('{path}/item_skills.csv') order by qid,kid").fetchall()
    qs,ks=zip(*links); width=max(np.bincount(qs))
    m=np.full((max(qs)+1,width),-1,dtype='int64')
    for qid,kid in links:m[qid,np.argmax(m[qid]<0)]=kid
    assert (m[:,0]>=0).all() and NC==max(ks)+1
    data=q(f"select uid,qid,y::tinyint as y,(ts>{cut}) as holdout from kt order by uid,ts,rid").fetchnumpy()
    c.close()
    u=data['uid'];is_hold=data['holdout']
    assert not ((is_hold[:-1]>is_hold[1:]) & (u[:-1]==u[1:])).any()
    # A segment of T predictions needs T+1 events; consecutive segments share
    # one input only. Short final segments are masked, never padded across users.
    ix=np.r_[0,np.flatnonzero(u[1:]!=u[:-1])+1,ntot]
    chunks=np.diff(ix)-1
    start=ix[:-1][chunks>0]; chunks=chunks[chunks>0]
    repeats=(chunks+T-1)//T
    offset=T*(np.arange(repeats.sum())-np.repeat(np.cumsum(repeats)-repeats,repeats))
    start=np.repeat(start,repeats)+offset
    lens=np.minimum(np.repeat(chunks,repeats)-offset,T)
    assert lens.sum()==ntot-nstu
    train_ix=~is_hold[start+1];val_ix=is_hold[start+lens]
    def gpu(x): return torch.as_tensor(x,device=device)
    def seg(mask):return gpu(np.stack([start[mask],lens[mask]],axis=1))
    S,V=seg(train_ix),seg(val_ix)
    maps=gpu(m);qids=gpu(data['qid']); labels=gpu(data['y']); hold=gpu(is_hold)
    cols=gpu(np.arange(T+1))
    nfit=int(ntrain-(~is_hold[ix[:-1]]).sum());nval=ntot-nstu-nfit
    train_kids=np.unique(m[np.unique(data['qid'][~is_hold])])
    meta=dict(dataset=ds,torch=str(torch.__version__),gpu=torch.cuda.get_device_name(),seed=SEED,optimizer='Adam',lr=.002,clip_norm=1,batch_size=B,sequence_length=T,hidden=256,dropout=.1,epochs_planned=epochs,skills=NC,train_skills=int((train_kids>=0).sum()),unseen_kids=sorted(set(range(NC))-set(train_kids.tolist())),kt_events=ntot,kt_students=nstu,fit_events=ntrain,fit_targets=nfit,validation_targets=nval,fit_until=cut,kt_until=upper,fit_rate=float(data['y'][~is_hold].mean()),dtype='bfloat16 autocast, fp32 parameters')
    dump(out/'config.json',meta)
    print('targets:',nfit,nval,'setup',time.time()-t,flush=True)
    del data,u,is_hold
    model=DKT(NC,256).to(device)
    opt=torch.optim.Adam(model.parameters(),lr=.002,fused=True)
    def run(seg,training):
        model.train(training)
        if training: seg=seg[torch.randperm(len(seg),device=device)]
        ytrue=[];yhat=[];err=gpu(0.0);denom=gpu(0)
        for ib,s in enumerate(seg.split(B)):
            ind=s[:,0,None]+torch.minimum(s[:,1,None],cols)
            ids=maps[qids[ind].long()]; r=labels[ind]
            mask=(cols[1:]<=s[:,1,None]) & (hold[ind[:,1:]]!=training)
            inp=ids[:,:-1] if width>1 else ids[:,:-1,0]
            with torch.autocast('cuda',dtype=torch.bfloat16):
                pred=model(inp,r[:,:-1])
            tar=ids[:,1:]
            v=pred.gather(2,tar.clamp_min(0)).float()
            pos=(v*(tar>=0)).sum(-1)/(tar>=0).sum(-1)
            y=r[:,1:].float()
            if training:
                loss=(F.binary_cross_entropy(pos,y,reduction='none')*mask).sum()
                count=mask.sum()
                opt.zero_grad(set_to_none=True)
                (loss/count).backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),1)
                opt.step()
                err+=loss.detach()
                denom+=count
                if (ib+1)%500==0:print('batch',ib+1,'mean loss',round(float(err/denom),5),'elapsed',round(time.time()-t,2),flush=True)
            else:
                ytrue.append(y[mask]);yhat.append(pos[mask])
        if training:
            assert int(denom)==nfit
            return float(err/denom)
        y=torch.cat(ytrue).cpu().numpy();p=torch.cat(yhat).cpu().numpy()
        assert len(y)==nval and np.isfinite(p).all()
        return y,p
    logs=[];best=-1
    for ep in range(1,epochs+1):
        loss=run(S,True)
        if full:
            metrics=dict(epoch=ep,train_loss=loss,elapsed_s=round(time.time()-t,2),reserved_mib=torch.cuda.max_memory_reserved()/2**20,allocated_mib=torch.cuda.max_memory_allocated()/2**20,peak_rss_mib=psutil.Process().memory_info().peak_wset/2**20)
            print(ds,metrics,flush=True)
            logs.append(metrics);csvout(out/'epochs.csv',logs)
            if ep==epochs:
                net=copy.deepcopy(model).cpu().eval()
                for name,obj in [('state_dict.pt',net.state_dict()),('trained_model.pt',net)]:
                    torch.save(obj,out/'tmp.pt'); (out/'tmp.pt').replace(out/name)
            continue
        with torch.inference_mode(): y,p=run(V,False)
        metrics=score(y,p)
        metrics.update(epoch=ep,train_loss=loss,elapsed_s=round(time.time()-t,2),reserved_mib=torch.cuda.max_memory_reserved()/2**20,allocated_mib=torch.cuda.max_memory_allocated()/2**20,peak_rss_mib=psutil.Process().memory_info().peak_wset/2**20)
        print(ds,metrics,flush=True)
        logs.append(metrics)
        csvout(out/'epochs.csv',logs)
        if metrics['auc']>best:
            best=metrics['auc']
            bins=np.minimum((p*10).astype(int),9)
            cal=[]
            for k in range(10):
                v=bins==k
                if v.any():cal.append(dict(bin=k,n=int(v.sum()),prediction=float(p[v].mean()),observed=float(y[v].mean())))
            csvout(out/'calibration.csv',cal)
            report=dict(metrics,ece10=sum(r['n']*abs(r['prediction']-r['observed']) for r in cal)/len(y))
            dump(out/'best.json',report)
            net=copy.deepcopy(model).cpu().eval()
            for name,obj in [('state_dict.pt',net.state_dict()),('trained_model.pt',net)]:
                torch.save(obj,out/'tmp.pt'); (out/'tmp.pt').replace(out/name)
            np.savez_compressed(out/'validation.npz',y=y.astype(np.uint8),p=p)
    (out/'ready.txt').write_text(hashlib.sha256((out/'trained_model.pt').read_bytes()).hexdigest()+'\n')
if __name__=='__main__':
    torch.set_num_threads(2)
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    src=ROOT/'third_party/KnowLP/KnowLP/dkt.py'
    (HERE/'dkt.diff').write_text(''.join(difflib.unified_diff(src.read_text().splitlines(True),(MODEL/'dkt.py').read_text().splitlines(True),'a/KnowLP/dkt.py','b/KnowLP/dkt.py')),encoding='utf8')
    for ds in [s for s in sys.argv[1:] if s!='--full'] or ['assist09','junyi']:
        train(ds,8 if ds=='assist09' else 3,'--full' in sys.argv)

