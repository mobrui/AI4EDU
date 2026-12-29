"""Rebuild frequency predictions, align chronological validation, then audit both confusion matrices."""
from pathlib import Path
import csv,duckdb,json,numpy as np
from sklearn.metrics import confusion_matrix,roc_auc_score
root=Path.cwd()
out=root/'analysis/tables/model_metrics.csv'
rows=[]
for ds in ('junyi','assist09'):
    kt=root/'reproduction/kt'/ds
    path=(root/'data/processed'/ds).as_posix()
    cut=json.loads((kt/'config.json').read_text())['fit_until']
    with np.load(kt/'validation.npz') as z:
        y,p=z['y'],z['p']
    cache=kt/'baseline.npz'
    if Path(path,'events.parquet').exists():
        db=duckdb.connect()
        db.execute("set threads=3; set memory_limit='2GB';set preserve_insertion_order=false")
        r=db.execute(f"""with s as (
           select uid,ts,rid,qid,y,row_number() over(partition by uid order by ts,rid) rn
           from '{path}/events.parquet' where part='kt'),
           freq as (select qid,min(train_targets) cnt,avg((positives+1)/(train_targets+2)) b from
           read_csv_auto('{path}/item_skills.csv') join read_csv_auto('{kt.as_posix()}/coverage.csv') using(kid) group by qid)
           select y,cnt,b from s join freq using(qid) where rn>1 and ts>{cut} order by uid,ts,rid""").fetchnumpy()
        db.close()
        assert np.array_equal(r['y'],y)
        np.savez_compressed(cache,y=y,b=r['b'],cold=r['cnt']==0)
    with np.load(cache) as z:
        assert np.array_equal(z['y'],y)
        b,cold=z['b'],z['cold']
    for group,mask in [('all',y>=0),('warm_all',~cold),('cold_any',cold)]:
        for model,a in [('skill_baseline',b),('DKT',p)]:
            t=y[mask];pred=a[mask]
            tn,fp,fn,tp=map(int,confusion_matrix(t,pred>=0.5,labels=[0,1]).ravel())
            acc=(tn+tp)/len(t)
            auc=roc_auc_score(t,pred)
            ref=next(v for v in csv.DictReader(open(kt/'slices.csv',encoding='utf-8-sig')) if v['group']==group and v['model']==model)
            assert abs(float(ref['accuracy'])-acc)<1e-7 and abs(float(ref['auc'])-auc)<1e-7
            rows.append(dict(dataset=ds,group=group,model=model,n=len(t),TN=tn,FP=fp,FN=fn,TP=tp,accuracy=acc,auc=auc,error_recall=tn/(tn+fp),alert_precision=tn/(tn+fn) if tn+fn else None))
            print(rows[-1])
with out.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

