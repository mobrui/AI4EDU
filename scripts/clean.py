"""From project root after stage.py. DuckDB 1.3.2."""
from pathlib import Path
import duckdb,json,sys,time,collections
for ds in sys.argv[1:] or ['assist09','junyi']:
    t=time.time()
    a=ds=='assist09'
    out='data/processed/'+ds
    v='verification/'+ds
    Path(v).mkdir(exist_ok=True,parents=True)
    db=duckdb.connect()
    q=db.execute
    def one(sql):return q(sql).fetchone()[0]
    def export(sql,path):
        fmt='parquet' if path.endswith('.parquet') else 'csv,header true'
        q(f"copy ({sql}) to '{path}' (format {fmt})")
    q("set threads=3;set memory_limit='4GB';set preserve_insertion_order=false")
    q(f"create view s as from '{out}/staged.parquet'")
    q("create table dup as select fingerprint,min(rid) keep_rid from s group by fingerprint having count(*)>1")
    if a: assert not one("select count(*) from dup")
    else:
        ids=dict(q("select rid,keep_rid from s join dup using(fingerprint)").fetchall())
        raw=Path('data/raw/junyi/junyi_ProblemLog_original.csv')
        with raw.open('rb') as f:
            next(f)
            samples={i:x for i,x in enumerate(f,1) if i in ids}
        assert all(samples[i]==samples[k] for i,k in ids.items())
        assert not q("select distinct item from s except select name from read_csv_auto('data/raw/junyi/junyi_Exercise_table.csv')").fetchall()
    q("""create view checked as select s.*,keep_rid,case
    when rid!=keep_rid then 'duplicate'
    when usr is null or item is null or ts is null or ts<=0 or y is null or y not in (0,1) then 'invalid'
    when skills is null or skills='NA' then 'missing_skill'
    else 'ok' end as reason from s left join dup using(fingerprint)""")
    export("select rid,keep_rid,usr,item,ts,y,reason from checked where reason!='ok' order by rid",out+'/excluded.csv')
    q("create view valid as from checked where reason='ok'")
    if a:
        assert not one("select count(*) from (select item from valid group by item having count(distinct skills)>1)")
        q("create table links as select distinct item,unnest(string_split(skills,'_')) as kc from valid")
        q("create table kcmap as select row_number() over(order by kc::int)-1 as kid,kc from (select distinct kc from links)")
        export("select distinct skills,label from valid order by skills",out+'/skill_groups.csv')
    else:
        q("create table links as select distinct item,item as kc from valid")
        q("create table kcmap as select row_number() over(order by kc)-1 as kid,kc from (select distinct name kc from read_csv_auto('data/raw/junyi/junyi_Exercise_table.csv'))")
    for name,col,code in [('users','usr','uid'),('items','item','qid')]:
        q(f'create table {name} as select row_number() over(order by {col})-1 as {code},{col} from (select distinct {col} from valid)')
        export(f'from {name} order by {code}',out+'/'+name+'.csv')
    export("from kcmap order by kid",out+'/skills.csv')
    export("select qid,kid from links join items using(item) join kcmap using(kc) order by qid,kid",out+'/item_skills.csv')
    n=one('select count(*) from valid')
    c1,c2=q(f"select quantile_disc(ts,[0.6,0.8]) from valid").fetchone()[0]
    extra='original' if a else 'practice,template'
    export(f"""select rid,uid::integer uid,qid::integer qid,ts,y::tinyint y,
    case when seconds between 0 and 86400 then seconds end as seconds,
    hints,attempts,{extra},case when ts<={c1} then 'kt' when ts<={c2} then 'train' else 'test' end as part
    from valid join users using(usr) join items using(item) order by uid,ts,rid""",out+'/events.parquet')
    q(f"create view e as from '{out}/events.parquet'")
    export("select part,count(*) events,count(distinct uid) students,count(distinct qid) items,min(ts) first_ts,max(ts) last_ts,sum(y) positives,avg(y) positive_rate from e group by part order by first_ts",v+'/split.csv')
    export("select reason,count(*) events,sum(y) positives,avg(y) positive_rate from checked group by reason order by reason",v+'/cleaning.csv')
    export("select rid,usr,item,ts,y,seconds,reason,keep_rid from checked where reason!='ok' or seconds<0 or seconds>86400 qualify row_number() over(partition by reason order by rid)<=10 order by reason,rid",v+'/exceptions.csv')
    export("""with selected as (select uid from e group by uid having count(distinct qid)>=10 order by uid limit 5)
    select rid,uid,usr,qid,item,ts,y,seconds,part from e join selected using(uid) join users using(uid) join items using(qid)
    qualify row_number() over(partition by uid order by ts,rid)<=10 order by uid,ts,rid""",v+'/students.csv')
    export("select rid,uid,usr,qid,item,ts,y,seconds,part from e join users using(uid) join items using(qid) where qid<10 qualify row_number() over(partition by qid order by ts,rid)=1 order by qid",v+'/items.csv')
    total,unique,bad,positives=q("select count(*),count(distinct rid),countif(seconds is null),sum(y) from e").fetchone()
    assert total==unique==n and positives==one("select sum(y) from valid")
    assert one("select count(distinct item) from links join kcmap using(kc)")==one("select count(*) from items")
    assert one("select count(*) from (select min(ts) lo,max(ts) hi from e group by part)") ==3
    assert one("select count(*) from e where part!=case when ts<="+str(c1)+" then 'kt' when ts<="+str(c2)+" then 'train' else 'test' end")==0
    metrics=dict(dataset=ds,raw=one("select count(*) from s"),reasons=dict(q('select reason,count(*) from checked group by reason').fetchall()),unique_rid=unique,students=one('from users select count(*)'),items=one('from items select count(*)'),skills=one('from kcmap select count(*)'),observed_skills=one("select count(distinct kc) from links"),time_null=bad,positives=int(positives),cutoffs=[c1,c2],seconds=time.time()-t)
    print(metrics,flush=True)
    Path(v+'/audit.json').write_text(json.dumps(metrics,indent=2))
    db.close()
