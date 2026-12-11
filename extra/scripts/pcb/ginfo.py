import sys, json, collections
from kapi import Api, M, enum
from fpmove import get_fps
NM=1e6
api=Api(sys.argv[1]); doc=api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps=get_fps(api,doc)
grp=json.load(open('plan.json'))['group']
Pad=M('kiapi.board.types.Pad')
out={}
for r,f in fps.items():
    xs=[];ys=[]
    for it in f.definition.items:
        if it.type_url.endswith('.Pad'):
            p=Pad(); it.Unpack(p)
            xs.append(p.position.x_nm/NM); ys.append(p.position.y_nm/NM)
    out[r]=dict(g=grp.get(r,'?'),x=f.position.x_nm/NM,y=f.position.y_nm/NM,rot=f.orientation.value_degrees,
      pb=[min(xs),min(ys),max(xs),max(ys)] if xs else None, fp=f.definition.id.entry_name)
json.dump(out,open('cur_fps.json','w'),indent=0)
G=collections.defaultdict(list)
for r,d in out.items(): G[d['g']].append(r)
for g,rs in G.items():
    bs=[out[r]['pb'] for r in rs if out[r]['pb']]
    x0=min(b[0] for b in bs);y0=min(b[1] for b in bs);x1=max(b[2] for b in bs);y1=max(b[3] for b in bs)
    print(g,len(rs),'bbox %.0f,%.0f -> %.0f,%.0f  size %.0f x %.0f'%(x0,y0,x1,y1,x1-x0,y1-y0))
