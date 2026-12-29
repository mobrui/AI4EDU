import hashlib,json,duckdb,time
from pathlib import Path
start=time.time()
src=json.loads(Path('data/sources.json').read_text('utf-8-sig'))
db=duckdb.connect()
q=db.execute
q("set threads=3;set memory_limit='4GB';set preserve_insertion_order=true")
for ds in ['assist09','junyi']:
    out=Path('data/processed')/ds
    out.mkdir(exist_ok=True,parents=True)
    raw=Path('data/raw')/ds
    for name,m in src[ds]['files'].items():
        with (raw/name).open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
        assert h==m['sha256'] and (raw/name).stat().st_size==m['bytes']
        print(name,h,'OK',flush=True)
    if ds=='assist09':
        # 5 occurrences of Windows-1252 euro sign in the free-text field
        t=out/'input.utf8'
        t.write_bytes((raw/'skill_builder_data_corrected_collapsed.csv').read_bytes().decode('cp1252').encode())
        query=f"""select row_number() over() as rid, user_id::bigint as usr, problem_id as item, skill_id as skills, skill_name as label, order_id::bigint as ts,try_cast(correct as int) as y, ms_first_response::double/1000 as seconds, hint_count::int as hints,attempt_count::int as attempts,original::int as original,order_id::ubigint as fingerprint
        from read_csv('{t.as_posix()}',all_varchar=true,parallel=false,header=true)"""
    else:
        query=f"""select row_number() over() as rid, user_id::bigint as usr, exercise as item,exercise as skills,problem_type as template,problem_number::int as practice,time_done::bigint as ts,case correct when 'true' then 1 when 'false' then 0 end as y,time_taken::double as seconds,count_hints::int as hints,count_attempts::int as attempts,hash(r) as fingerprint
        from read_csv('{raw.as_posix()}/junyi_ProblemLog_original.csv',all_varchar=true,parallel=false,header=true) r"""
    dest=out.as_posix()+'/staged.parquet'
    q(f"copy ({query}) to '{dest}' (format parquet)")
    if ds=='assist09': t.unlink()
    q(f"create or replace view s as from '{dest}'")
    info=q("select count(*),count(distinct usr),count(distinct item),count(distinct skills),avg(y),count(*)-count(distinct fingerprint),min(ts),max(ts),min(seconds),max(seconds),countif(seconds<0),countif(seconds is null) from s").fetchone()
    print(ds,info,'elapsed',time.time()-start,flush=True)
    assert info[:2]==(src[ds]['records'],src[ds]['distinct_users'])
    print(q("select y,count(*) from s group by y").fetchall(),flush=True)
