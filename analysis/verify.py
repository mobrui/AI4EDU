import json,duckdb,csv,math,os
from pathlib import Path
os.chdir(Path(__file__).parent)
D=json.loads(Path('stats.json').read_text('utf8'))
db=duckdb.connect()
q=db.execute
q("set threads=3;set memory_limit='4GB';set preserve_insertion_order=false")
for ds,d in D.items():
 folder='../data/processed/'+ds
 q(f"create or replace view e as from '{folder}/events.parquet'")
 q(f"create or replace view l as from read_csv_auto('{folder}/item_skills.csv')")
 for k,rows in d.items():
    with open(f'tables/{ds}_{k}.csv',encoding='utf-8-sig') as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in r.items()} for r in rows]
 checks=[q(f"""with g as (select uid,kid,list(y order by ts,rid) answers from e join l using(qid) where uid%12={b} group by uid,kid)
 select i,countif(len(answers)>=i),sum(answers[i]),sum(answers[i]) filter(len(answers)>=5) from g cross join range(1,6) x(i) group by i order by i""").fetchall() for b in range(12)]
 check=[(i+1,*(sum(part[i][j] for part in checks) for j in range(1,4))) for i in range(5)]
 assert check==[tuple(r[k] for k in ['i','pairs','hits','fixed_hits']) for r in d['practice']]
 m=d['summary'][0]
 assert sum(r['events'] for r in d['activity'])==m['events']
 for a in d['accuracy']:
    assert sum(x['students'] for x in d['density'] if x['a']==a['a'])==a['students']
 for b in d['activity']:
    assert sum(x['students'] for x in d['density'] if x['b']==b['b'])==b['students']
 assert q("select count(*) from e join l using(qid)").fetchone()[0]==q("select count(*) from e").fetchone()[0] if ds=='junyi' else True
 print(ds,'PASS',check,flush=True)
 if ds=='assist09':
    with open('tables/assist09_sensitivity.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['sample','pairs','first','fifth'])
        for label,test in [('all','true'),('single','qid in (select qid from l group by qid having count(*)=1)'),('original','original=1')]:
            row=q(f"""select count(*),avg(ans[1]),avg(ans[5]) from (select uid,kid,list(y order by ts,rid) ans from e join l using(qid) where {test} group by uid,kid having count(*)>=5)""").fetchone()
            w.writerow([label,*row]);print(label,row)
 else:
    for i,r in enumerate(d['prior']):
        assert r['kc'] in [x['dst'] for x in d['network'] if x['src']=='simplifying_fractions']
        assert sum(t['students'] for t in d['prior'] if t['kc']==r['kc'])==next(x['students'] for x in d['skills'] if x['kc']==r['kc'])
    with open('tables/junyi_intervals.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['target','prior','hits','n','rate','lo95','hi95'])
        for r in d['prior']:
            n,p,z=r['students'],r['acc'],1.95996398454
            mid=(p+z*z/(2*n))/(1+z*z/n)
            h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
            w.writerow([r['kc'],r['prior_y'],r['hits'],n,p,mid-h,mid+h])
print('PASS')
