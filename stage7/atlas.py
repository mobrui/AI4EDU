from pathlib import Path
import json,math
out={}
for ds in ['assist09','junyi']:
 p=Path('../improve/expanded/graphs')/ds
 ids=json.loads(Path('../stage6/inputs',ds,'supported.json').read_bytes())
 pre,sim=[json.loads((p/(k+'.json')).read_bytes()) for k in ['prerequisite2','similarity']]
 demos=[[37,8],[81,8]] if ds=='assist09' else []
 obj=out[ds]=dict(pre=pre+demos,sim=sim,views=[],examples=[])
 for mode in range(3):
  edges=[(a,b,t) for t,ls in enumerate([pre,demos,sim]) for a,b in ls if mode==0 or (mode==2)==(t==2)]
  adj={i:[] for i in ids}
  for a,b,t in edges:
   adj[a].append(b);adj[b].append(a)
  views={}
  for k in ids:
   if not adj[k]:continue
   nodes=list(dict.fromkeys([k]+adj[k]))[:10]
   if len(nodes)<5 and k!=8:
    nodes=list(dict.fromkeys(nodes+[j for i in nodes[1:] for j in adj[i]]))[:8]
   def coord(i):
    if i==0:return [0,0]
    a=2*math.pi*(i-1)/(len(nodes)-1) + (0.70 if len(nodes)==2 else 0.70 if len(nodes)==3 else 0)
    return [round(315*math.cos(a)),round(154*math.sin(a))]
   views[k]=dict(points=[[v,*coord(i)] for i,v in enumerate(nodes)],edges=[[a,b,t] for a,b,t in edges if a in nodes and b in nodes])
   assert views[k]['edges']
  obj['views'].append(views)
  obj['examples'].append(sorted(views,key=lambda k:(abs(len(adj[k])-5),-len(views[k]['points'])))[:6])
 print(ds,[len(v) for v in obj['views']],obj['examples'])
Path('atlas.json').write_text(json.dumps(out,separators=(',',':')))


