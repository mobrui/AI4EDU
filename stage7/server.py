import sys,json,os,csv,sqlite3,threading,subprocess,hashlib,re,atexit,time
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parent

from fastapi import FastAPI,HTTPException,Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Literal
from pydantic import BaseModel,Field
import uvicorn,requests,duckdb
os.chdir(H)
app=FastAPI(docs_url=None,redoc_url=None)
def load(p):return json.loads(p.read_text('utf-8-sig'))
def archive(ds,n,seed):
    return [json.loads(l) for l in (R/f'stage6/runs/{seed}/{ds}_100_{n}/paths.jsonl').read_text().splitlines()]
data={}
workers={}
ready=set()
locks={}
def launch(ds):
    if ds not in workers or workers[ds].poll()!=None:
        ready.discard(ds)
        workers[ds]=subprocess.Popen([os.getenv('ZHIJING_MODEL_PY') or str(R/'.venv-know/Scripts/python.exe'),'-B','-u','worker.py',ds],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8',env={**os.environ,'PYTHONHASHSEED':'2026','PYTHONUTF8':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'},creationflags=subprocess.CREATE_NO_WINDOW)
        if not json.loads(workers[ds].stdout.readline())['ready']:raise RuntimeError()
        ready.add(ds)
    return workers[ds]
def model(ds,**payload):
    with locks[ds]:
        p=launch(ds)
        p.stdin.write(json.dumps(payload)+'\n');p.stdin.flush()
        out=json.loads(p.stdout.readline())
        if out.get('error'):raise HTTPException(422,'模型未生成有效轨迹，请切换目标或种子。')
        return out
@atexit.register
def close():
    for p in workers.values():
        if p.poll() is None:p.terminate()
zh={}
for row in (H/'labels.txt').read_text('utf8').splitlines():
    ds,k,n=row.split(' ',2);zh[ds,int(k)]=n
stats=load(R/'analysis/stats.json')
summ=[r for r in load(R/'stage6/results.json')['summary'] if r['length'] in (5,10)]
for ds in ['assist09','junyi']:
    locks[ds]=threading.Lock()
    g=R/'reproduction/graphs'/ds
    ids=set(load(R/f'stage6/inputs/{ds}/supported.json'))
    names={int(x['kid']):zh.get((ds,int(x['kid'])),x['label'] or '技能 '+x['kc']) for x in csv.DictReader(open(g/'nodes.csv',encoding='utf-8-sig')) if int(x['kid']) in ids}
    def edges(f):return [[i,j] for i,j in load(g/f) if i in ids and j in ids and i!=j]
    rows=archive(ds,5,2026)
    items=dict(load(R/f'stage6/inputs/{ds}/items.json'))
    data[ds]=dict(names=names,pre=edges('prerequisite2.json'),sim=edges('similarity.json'),students=[dict(history=r['history'],target=r['target'],items=[items[i] for i in r['rids']]) for r in rows],summary=[x for x in summ if x['dataset']==ds],activity=stats[ds]['activity'],stats=stats[ds]['summary'][0])
if not Path('notes.sqlite').exists():
    import shutil
    shutil.copyfile('demo.sqlite','notes.sqlite')
with sqlite3.connect('notes.sqlite') as db:db.execute('create table if not exists notes(id text primary key,body text)')
@app.middleware('http')
async def local(request:Request,call_next):
    hosts=['127.0.0.1:8731','localhost:8731']
    if request.headers.get('host') not in hosts or request.headers.get('origin') not in [None]+['http://'+h for h in hosts]:
        from fastapi.responses import Response
        return Response(status_code=403)
    return await call_next(request)
@app.get('/api/data/{ds}')
def meta(ds:Literal['assist09','junyi']):return data[ds]
@app.get('/api/status')
def status():return {'app':'zhijing','ready':all(d in ready and workers[d].poll()==None for d in data)}
class Query(BaseModel):
    ds:Literal['assist09','junyi']
    student:int=Field(ge=1,le=100)
    target:int
    length:Literal[5,10]=5
    seed:int=Field(ge=0,le=2147483647,default=2026)
    extra:list[tuple[int,Literal[0,1]]]=Field(default_factory=list,max_length=50)
    mode:Literal['profile','live','archive']
@app.post('/api/run')
def run(q:Query):
    d=data[q.ds]
    if any(k not in d['names'] for k in [q.target]+[x[0] for x in q.extra]):raise HTTPException(422,'该知识点不可用')
    student=d['students'][q.student-1]
    if q.mode=='archive':
        if q.seed not in (2026,2027,2028) or student['target']!=q.target or q.extra:raise HTTPException(422,'回放仅支持原始目标与实验种子')
        a=archive(q.ds,q.length,q.seed)[q.student-1]
        return {k:a[k] for k in ('initial','target','steps','final','gain','path','ms')}
    return model(q.ds,mode=q.mode,seed=q.seed,target=q.target,length=q.length,history=student['history']+q.extra)
@app.post('/api/note')
def note(q:Query,refresh:bool=False):
    if q.mode=='profile':raise HTTPException(422)
    a=run(q)
    names=data[q.ds]['names']
    msg='你是中学数学老师。根据下列匿名模拟路径，给学生两条具体练习建议。说明重复练习的可能用途，不能臆测错误原因，不能把模拟预测当成真实提分，不改变路径。不用标题、Markdown或编号，中文120字以内。'+json.dumps(dict(目标=names[q.target],推荐顺序=[names[k] for k in a['path']],目标初始预测=round(a['initial'],3),模拟结束预测=round(a['final'],3),直接先修=[names[i] for i,j in data[q.ds]['pre'] if j==q.target][:6]),ensure_ascii=False)
    key=hashlib.sha256(msg.encode()).hexdigest()
    with sqlite3.connect('notes.sqlite') as db:
        x=db.execute('select body from notes where id=?',(key,)).fetchone()
        if x and not refresh:return dict(text=x[0],source='DeepSeek · 本地缓存')
        if not refresh:
            return dict(text='这条路径还没有保存过解读。可继续离线模拟，或选择在线生成，使用 DeepSeek API 额度。',source='暂无本地解读',missing=True)
        try:
            token=os.environ['DEEPSEEK_API_KEY']
            r=requests.post('https://api.deepseek.com/chat/completions',headers={'Authorization':'Bearer '+token},json=dict(model='deepseek-flash',temperature=0,thinking={'type':'disabled'},max_tokens=360,messages=[dict(role='user',content=msg)]),timeout=(5,22))
            r.raise_for_status()
            text=r.json()['choices'][0]['message']['content'].strip()
            if not text:raise ValueError()
        except Exception:raise HTTPException(503,'DeepSeek 暂不可用，此路径尚无缓存。仍可离线推荐和模拟。')
        db.execute('insert or replace into notes values(?,?)',(key,text))
        return dict(text=text,source='DeepSeek · 在线生成')
@app.get('/report/{kind}')
def report(kind:Literal['mine','model']):
    return FileResponse(R/('analysis/eda.pdf' if kind=='mine' else 'stage6/evaluation.pdf'),media_type='application/pdf')
app.mount('/',StaticFiles(directory='dist',html=True),name='ui')
if __name__=='__main__':
    for ds in data:
        threading.Thread(target=model,args=(ds,),kwargs=dict(mode='profile',history=data[ds]['students'][0]['history'],target=0),daemon=True).start()
    uvicorn.run(app,host='127.0.0.1',port=8731,access_log=False)
