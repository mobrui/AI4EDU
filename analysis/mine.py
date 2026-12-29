from pathlib import Path
import duckdb,csv,json,os
os.chdir(Path(__file__).parent)
D={}
for ds in ['junyi','assist09']:
 c=duckdb.connect()
 q=c.execute
 q("set threads=3;set memory_limit='4GB';set preserve_insertion_order=false")
 folder='../data/processed/'+ds
 D[ds]={}
 def tab(k,sql):
    r=q(sql)
    cols=[x[0] for x in r.description]
    rows=r.fetchall()
    with open(f'tables/{ds}_{k}.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(cols);w.writerows(rows)
    D[ds][k]=[dict(zip(cols,x)) for x in rows]
    print(ds,k,len(rows),rows[:2],flush=True)
 q(f"create view e as from '{folder}/events.parquet'")
 q("create table u as select uid,count(*) n,sum(y)::bigint hits,avg(y) acc from e group by uid")
 tab('summary',"""select count(*) students,sum(n)::bigint events,sum(hits)::bigint hits,sum(hits)/sum(n) event_acc,avg(acc) student_acc,median(n) med,quantile_disc(n,0.9) p90,max(n) maximum,countif(n>=20) eligible,median(n) filter(n>=20) ncut,median(acc) filter(n>=20) acut from u""")
 m=D[ds]['summary'][0]
 audit=json.loads(Path('../verification/'+ds+'/audit.json').read_text())
 assert [m[x] for x in ('students','events','hits')]==[audit[x] for x in ('students','unique_rid','positives')]
 q("""create view bins as select *,case when n=1 then 0 when n<5 then 1 when n<10 then 2 when n<20 then 3 when n<50 then 4 when n<100 then 5 when n<200 then 6 when n<500 then 7 else 8 end b,least(9,floor(acc*10)::int) a from u""")
 tab('activity',"select b,count(*) students,sum(n)::bigint events,avg(acc) acc,sum(hits)/sum(n) weighted from bins group by b order by b")
 tab('accuracy',"select a,count(*) students,countif(n>=20) eligible from bins group by a order by a")
 tab('density',"select b,a,count(*) students from bins group by b,a order by b,a")
 tab('groups',f"""select (n>={m['ncut']})::int active,(acc>={m['acut']})::int high,count(*) students,median(n) med,avg(acc) acc,sum(n-hits)::bigint errors from u where n>=20 group by all order by active desc,high desc""")
 q(f"create table links as from read_csv_auto('{folder}/item_skills.csv')")
 q(f"create table names as select kid,kc from read_csv('{folder}/skills.csv',all_varchar=true)")
 assert q("select count(*)=count(distinct (qid,kid)) from links").fetchone()[0]
 q("""create table seq as select uid,kid,ts,rid,y,row_number() over w as i,count(*) over(partition by uid,kid) as total from e join links using(qid) window w as (partition by uid,kid order by ts,rid) qualify i<=5""")
 tab('practice',"""select i,count(*) pairs,count(distinct uid) students,sum(y)::bigint hits,avg(y) rate,countif(total>=5) fixed,sum(y) filter(total>=5)::bigint fixed_hits,avg(y) filter(total>=5) fixed_rate from seq group by i order by i""")
 tab('skills',"""with t as (select kid,count(*) students,sum(1-y)::bigint errors,avg(1-y) err from seq where i=1 group by kid)
 select t.*,kc from t join names n on t.kid=n.kid::int order by errors desc,t.kid""")
 tab('retention',"""select y,count(*) first_pairs,countif(total>=5) reached5,avg((total>=5)::int) fraction from seq where i=1 group by y order by y""")
 if ds=='junyi':
    q("""create table edges as select distinct trim(unnest(string_split(prerequisites,','))) src,name dst from read_csv_auto('../data/raw/junyi/junyi_Exercise_table.csv')""")
    nodes=['greatest_common_divisor','equivalent_fractions_2','adding_fractions_with_common_denominators','simplifying_fractions','adding_fractions','multiplying_fractions_0.5','multiplying_fractions','dividing_fractions']
    tab('network',f"select src,dst from edges where src in {tuple(nodes)} and dst in {tuple(nodes)} order by src,dst")
    q("""create table f as select uid,kc,ts,y from seq join names n on seq.kid=n.kid::int where i=1 and kc in ('simplifying_fractions','adding_fractions','multiplying_fractions_0.5')""")
    tab('prior',"""select t.kc,case when p.ts<t.ts then p.y else -1 end prior_y,count(*) students,sum(t.y)::bigint hits,avg(t.y) acc from f t left join (from f where kc='simplifying_fractions') p using(uid) where t.kc!='simplifying_fractions' group by all order by 1,2""")
 for key in ['activity','accuracy','density','groups']:
    assert sum(x['students'] for x in D[ds][key])==m['eligible' if key=='groups' else 'students']
 p=D[ds]['practice']
 assert len(set(x['fixed'] for x in p))==1 and p[0]['fixed']==p[-1]['pairs']
 assert sum(x['students'] for x in D[ds]['skills'])==p[0]['pairs']
 assert sum(x['errors'] for x in D[ds]['skills'])==p[0]['pairs']-p[0]['hits']
 c.close()
Path('stats.json').write_text(json.dumps(D,ensure_ascii=False),encoding='utf8')
print('PASS')

