"""Run from a fresh copy with Python 3.12. Rebuild all report metrics from saved arrays and paths."""
import os,sys,json,csv,statistics,subprocess
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
def read(path):
 with open(path,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def run(path):
 subprocess.run([sys.executable,'-X','utf8',path],check=True)
run('analysis/metrics.py')
run('improve/paired100.py')
check=read('improve/long_runs/paired100.csv')
assert len(check)==12
for t in read('stage6/summary.csv'):
 d=t['dataset'];L=int(t['length'])
 trials=[]
 for seed in [2026,2027,2028]:
    rs=[json.loads(x) for x in Path(f'stage6/runs/{seed}/{d}_100_{L}/paths.jsonl').read_text().splitlines()]
    assert len(rs)==100 and len(set(r['uid'] for r in rs))==100
    for r in rs:
        assert len(r['path'])==L and r['path'][-1]==r['target']
        assert abs(r['gain']-(r['final']-r['initial'])/(1-r['initial']))<1e-5
    trials.extend(rs)
 mean=statistics.mean(x['gain'] for x in trials)
 assert abs(mean-float(t['mean']))<1e-7
 results=[r for r in check if r['dataset']==d and int(r['length'])==L]
 assert len(results)==3
 print(d,L,round(mean,4),[round(float(r['Mean']),4) for r in results])
 for stage in ['05','06']:
    folder=Path(f'improve/long_runs/{stage}/{d}')
    epochs=read(folder/'epochs.csv')
    assert [int(r['epoch']) for r in epochs]==list(range(101))
    assert int(max(epochs[1:],key=lambda r:float(r['score']))['epoch'])==json.loads((folder/'best.json').read_text())['epoch']
print('PASS: validation metrics, initial and updated policy, 5/10 steps, 3 seeds, epoch selection')
