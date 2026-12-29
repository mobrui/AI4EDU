"""Build missing inputs from the stage-3 split. Never accesses test events for estimation."""
import json,duckdb,csv
from pathlib import Path
base=Path(__file__).resolve().parent
for ds in ['assist09','junyi']:
    out=base/'inputs'/ds;out.mkdir(exist_ok=True,parents=True)
    raw=(base.parent/'data/processed'/ds).as_posix()
    c=duckdb.connect();q=c.execute
    q("set threads=2;set memory_limit='2GB'")
    q(f"create view e as from '{raw}/events.parquet' where part in ('kt','train')")
    q(f"create table l as from read_csv_auto('{raw}/item_skills.csv')")
    n=q(f"select count(*) from read_csv_auto('{raw}/skills.csv')").fetchone()[0]
    counts=q("select kid,count(*),sum(1-y)::bigint from e join l using(qid) where part='kt' group by kid order by kid").fetchall()
    diff={i:0.5 for i in range(n)}
    for k,m,bad in counts:diff[k]=bad/m
    def dump(name,x):(out/name).write_text(json.dumps(x,indent=1),encoding='utf8')
    dump('concept_difficulty.json',diff)
    pool={i:[] for i in range(n)}
    # exercise bank comes only from the causal prefix
    for k,item,m,bad in q("""select kid,qid,count(*),sum(1-y)::bigint from e join l using(qid)
       where part='kt' group by kid,qid order by kid,qid""").fetchall():
        pool[k].append([item,bad/m,m])
    dump('bank.json',pool)
    # One concept per upstream event, exclude multi-tag rows for the DLELP diagnostic.
    valid={int(x['kid']) for x in csv.DictReader((base/'kt'/ds/'final'/'coverage.csv').open(encoding='utf-8-sig')) if int(x['train_targets'])>=20}
    q("create table supported(kid integer)")
    c.executemany("insert into supported values (?)",[(k,) for k in sorted(valid) if pool[k]])
    q("""create table hist as select uid,kid,ts,rid,qid,y from e join
        (select qid,min(kid) kid from l group by qid having count(*)=1) using(qid)
        join supported using(kid) where part='train' qualify row_number() over(partition by uid order by ts desc,rid desc)<=20""")
    q("create table eligible as select uid from hist group by uid having count(*)>=5 and min(y)=0")
    eligible=q("select count(*) from eligible").fetchone()[0]
    rows=q("""select uid,list([kid,y] order by ts,rid),list(rid order by ts,rid) from hist
        join (select uid from eligible order by hash(uid,2026),uid limit 100) using(uid)
        group by uid order by hash(uid,2026),uid""").fetchall()
    assert len(rows)>=100
    (out/'dataRec').write_text(''.join(str(x[1])+'\n' for x in rows[:100]),encoding='utf8')
    dump('history.json',[{'uid':u,'rids':r} for u,h,r in rows[:100]])
    dump('supported.json',sorted(valid))
    dump('audit.json',dict(dataset=ds,n=n,supported=len(valid),eligible=eligible,sample=100,split='train',difficulty_split='kt'))
    print(ds,n,len(counts),len(rows),rows[0][:2])


