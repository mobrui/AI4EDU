import json,duckdb,ast
from pathlib import Path
root=Path(__file__).resolve().parent
base=root.parent
for ds in ('assist09','junyi'):
    old=base/'reproduction/inputs'/ds
    test=base/'stage6/inputs'/ds
    def read(p):return json.loads(p.read_text('utf8'))
    exclude=[x['uid'] for x in read(test/'history.json')]
    original=[x['uid'] for x in read(old/'history.json')]
    support=read(old/'supported.json')
    src=(base/'data/processed'/ds).as_posix()
    db=duckdb.connect()
    db.execute("set threads=1;set preserve_insertion_order=false;set memory_limit='4GB'")
    db.execute(f"""create table pool as select distinct uid from '{src}/events.parquet' where part='train' and uid not in {tuple(exclude)} order by hash(uid,2026),uid limit 6000""")
    rows=db.execute(f"""with hist as (select uid,kid,ts,rid,y from '{src}/events.parquet' join
    (select qid,min(kid) kid from '{src}/item_skills.csv' group by qid having count(*)=1) using(qid)
    join pool using(uid) where part='train' and kid in {tuple(support)} and uid not in {tuple(exclude)}
    qualify row_number() over(partition by uid order by ts desc,rid desc)<=20)
    select uid,list([kid,y] order by ts,rid),list(rid order by ts,rid) from hist
    group by uid having count(*)>=5 and min(y)=0 order by hash(uid,2026),uid limit 1100""").fetchall()
    assert [x[0] for x in rows[:100]]==original
    assert len(rows)==1100
    info=[dict(uid=u,history=h,rids=r) for u,h,r in rows]
    split={'train':info[:1000],'valid':info[1000:],'test':[dict(**x,history=ast.literal_eval(l)) for x,l in zip(read(test/'history.json'),(test/'dataRec').read_text().splitlines())]}
    assert len({x['uid'] for part in split.values() for x in part})==1200
    (root/(ds+'.json')).write_text(json.dumps(split),encoding='utf8')
    print(ds,len(rows),len(exclude),flush=True)
    db.close()


