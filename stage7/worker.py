"""One persistent, single-dataset interpreter. Load the audited code without writing to stage6."""
import sys, types, os, json, traceback, ast
from pathlib import Path
reply=sys.stdout
sys.stdout=sys.stderr
src=Path(__file__).resolve().parents[1]/'stage6/model/KnowLP'
sys.path.insert(0,str(src))
os.chdir(src)
def read(file):return (src/file).read_text('utf8')
bridge=types.ModuleType('bridge')
bridge.__file__=str(src/'bridge.py')
sys.modules['bridge']=bridge
base=read('bridge.py')
base='\n'.join(l for l in base.splitlines() if not l.startswith(('run.mkdir','save(run/','log=')))
exec(compile(base,bridge.__file__,'exec'),bridge.__dict__)
s=read('DLELP.py')
# Convert the training entry to an iterator, retaining the original model initialization and action loop.
s=s[:s.index('    best_cal = None')]+'''
    while True:
        request=yield
        args.steps=L_max_steps=request['length']
        env.reset()
        index=0
        init_e=final_e=0
        episode=0
        if True:
            tick=time.perf_counter()
            datalog=request['history']
'''+s[s.index('            init_ques = [row'):s.index('                    count_ep = count_ep')]+'''
                    break
'''+s[s.index('                _, l_reward'):s.index('        cal=(final_e')]+'''
        yield trace
'''+s[s.index("if __name__ == '__main__':"):s.index('    print(rewards)')]
s=s.replace('target = [init_ques[last_zero_index]]',"target = [request['target']]").replace('B.record(trace)','pass')
exec(compile(s,'KnowLP-interactive','exec'))
torch.set_grad_enabled(False)
next(rewards)
def respond(x):print(json.dumps(x,allow_nan=False),file=reply,flush=True)
respond({'ready':True})
for line in sys.stdin:
    try:
        r=json.loads(line)
        if r['mode']=='profile':
            q,a=zip(*r['history'])
            vec=env.KT_model.forward_state(q,a)[0]
            respond(dict(pred=vec[-1].tolist(),curve=vec[:,r['target']].tolist()))
        else:
            seed=r['seed']
            B.random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
            result=rewards.send(r)
            next(rewards)
            respond({k:result[k] for k in ('target','initial','steps','final','gain','path','ms')})
    except Exception:
        traceback.print_exc()
        respond(dict(error=True))
        if rewards.gi_frame is None:break
