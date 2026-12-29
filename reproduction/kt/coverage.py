"""Number of optimizer targets versus raw interactions for each skill (KT fit period only)."""
from pathlib import Path
import json,duckdb,csv,sys
here=Path(__file__).resolve().parent
c=duckdb.connect()
q=c.execute
q("set threads=2;set memory_limit='1300MB';set preserve_insertion_order=false")
for ds in ['assist09','junyi']:
    out=here/ds
    if '--full' in sys.argv:out=out/'final'
    meta=json.loads((out/'config.json').read_text())
    path=(here.parents[1]/'data/processed'/ds).as_posix()
    q(f"""create or replace view samples as
    select uid,qid,y,ts,rid,ts<={meta['fit_until']} as fit,row_number() over(partition by uid order by ts,rid) rn
    from '{path}/events.parquet' where part='kt'""")
    q(f"""copy (
      with cnt as (
        select kid,countif(fit) as interactions,countif(fit and rn>1) as train_targets,
        countif(fit and rn>1 and y=1) as positives,countif(not fit and rn>1) as validation_targets
        from samples join read_csv_auto('{path}/item_skills.csv') using(qid)
        group by kid
      )
      select kid,kc,coalesce(interactions,0) as interactions,coalesce(train_targets,0) as train_targets,
      coalesce(positives,0) as positives,coalesce(validation_targets,0) as validation_targets
      from read_csv_auto('{path}/skills.csv') left join cnt using(kid) order by kid
    ) to '{(out/'coverage.csv').as_posix()}' (header,format csv)""")
    rows=list(csv.DictReader((out/'coverage.csv').open()))
    assert meta['unseen_kids']==[int(r['kid']) for r in rows if not int(r['interactions'])]
    print(ds,'zero training targets',sum(not int(r['train_targets']) for r in rows),'fewer than 20 training targets',sum(int(r['train_targets'])<20 for r in rows))
    sample=q(f"""select uid,rid,ts,qid,y,list(kid order by kid) kids
              from samples join read_csv_auto('{path}/item_skills.csv') using(qid) where fit and uid=
              (select min(uid) from (select uid from samples where fit group by uid having count(*)>30))
              group by uid,rid,ts,qid,y order by ts,rid limit 10""").fetchall()
    (out/'example.json').write_text(json.dumps([dict(zip(['uid','rid','ts','qid','y','kids'],r)) for r in sample],indent=2))
