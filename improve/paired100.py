"""Paired student bootstrap. Seeds are repeated observations on the same students."""
import csv,json,os,statistics as st
from pathlib import Path
import numpy as np
os.chdir(Path(__file__).resolve().parent)
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def traces(p,L):
    by_uid={};choices=avoidable=0
    for seed in range(2026,2029):
        for line in (p/f'test_{L}_{seed}.jsonl').read_text(encoding='utf8').splitlines():
            t=json.loads(line);path=t['path']
            by_uid.setdefault(t['uid'],[]).append([t['gain'],1-len(set(path))/L])
            for j,s in enumerate(t['steps'][:-1]):
                options=set(s['ac_candidates']);seen=set(path[:j])
                if options-seen and options&seen:
                    choices+=1;avoidable+=s['action'] in seen
    assert len(by_uid)==100 and all(len(x)==3 for x in by_uid.values())
    return list(by_uid),np.mean(list(by_uid.values()),axis=1),avoidable,choices
out=[]
for ds in ['junyi','assist09']:
    for L in [5,10]:
        prev=None
        for stage,name in [('runs/05','扩图10轮'),('long_runs/05','扩图100轮'),('long_runs/06','惩罚100轮')]:
            p=Path(stage)/ds
            if not (p/'done.json').exists():continue
            ids,vals,a,c=traces(p,L)
            e=json.loads((p/'done.json').read_bytes())['epoch']
            tests=[r for r in read(p/'test.csv') if int(r['length'])==L]
            row=dict(dataset=ds,length=L,stage=name,epoch=e)
            for col in ('Mean','Best','calculate','repeat','negative'):
                row[col]=st.mean(float(t[col]) for t in tests)
            np.testing.assert_allclose(vals.mean(axis=0),[row['Mean'],row['repeat']])
            row.update(avoidable=a,choices=c,avoidable_rate=a/c if c else None)
            if prev is not None:
                assert ids==prev_ids
                dif=vals-prev
                boot=dif[np.random.default_rng(2026).integers(0,len(ids),size=(10000,len(ids)))].mean(axis=1)
                for j,k in enumerate(['Mean','repeat']):
                    row[k+'_delta']=dif[:,j].mean()
                    row[k+'_lo'],row[k+'_hi']=np.quantile(boot[:,j],[.025,.975])
                print(ds,L,name,*[round(row[k],5) for k in ('Mean','Mean_delta','Mean_lo','Mean_hi','repeat','repeat_delta','repeat_lo','repeat_hi')],a,c)
            prev=vals;prev_ids=ids;out.append(row)
with open('long_runs/paired100.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(max(out,key=len)));w.writeheader();w.writerows(out)
