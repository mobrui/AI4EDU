"""Independent validation denominator, chronological alignment and support-stratified diagnostics."""
from train_kt import HERE,ROOT,score,csvout
from pathlib import Path
import numpy as np
import json,duckdb
def check(ds):
    path=(ROOT/'data/processed'/ds).as_posix()
    out=HERE/ds
    m=json.loads((out/'config.json').read_text())
    expected=json.loads((out/'best.json').read_text())
    c=duckdb.connect()
    c.execute("set threads=2;set memory_limit='1200MB';set preserve_insertion_order=false")
    # The first chronological observation per user has no previous input.
    values=c.execute(f"""
     with seq as (
        select uid,rid,ts,qid,y,row_number() over(partition by uid order by ts,rid) as rn
        from '{path}/events.parquet' where part='kt'),
     support as (
        select qid,min(train_targets) as support,avg((positives+1)/(train_targets+2)) baseline
        from read_csv_auto('{path}/item_skills.csv') join read_csv_auto('{out.as_posix()}/coverage.csv') using(kid)
        group by qid)
     select y,support,baseline from seq join support using(qid)
     where ts>{m['fit_until']} and rn>1
     order by uid,ts,rid""").fetchnumpy()
    c.close()
    with np.load(out/'validation.npz') as pred:
        y=pred['y'];p=pred['p']
    assert np.array_equal(values['y'],y)
    table=[]
    for group,mask in [('all',values['support']>=0),('cold_any',values['support']==0),('warm_all',values['support']>0),('support20_all',values['support']>=20)]:
        if mask.sum()<2 or np.unique(y[mask]).size<2:continue
        for model,arr in [('DKT',p),('skill_baseline',values['baseline'])]:
            report=score(y[mask],arr[mask])
            if group=='all' and model=='DKT':
                for k in report: assert abs(expected[k]-report[k])<1.e-7
            table.append(dict(group=group,model=model,**report))
    csvout(out/'slices.csv',table)
    print(ds,[(x['model'],x['group'],x['n'],round(x['auc'],4)) for x in table])
for ds in ['assist09','junyi']:check(ds)
print('PASS')
