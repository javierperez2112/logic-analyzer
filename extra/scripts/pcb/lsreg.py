"""Lista pistas/vias en una region: lsreg.py <sock> x0 y0 x1 y1"""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
x0,y0,x1,y1 = map(float, sys.argv[2:6])
def get(k):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    return api.call(g, 'kiapi.common.commands.GetItemsResponse').items
def inr(x,y): return x0<=x<=x1 and y0<=y<=y1
for a in get('KOT_PCB_TRACE'):
    t = M('kiapi.board.types.Track')(); a.Unpack(t)
    p=(t.start.x_nm/1e6,t.start.y_nm/1e6,t.end.x_nm/1e6,t.end.y_nm/1e6)
    if inr(p[0],p[1]) or inr(p[2],p[3]): print('T',t.net.name,'F' if t.layer==3 else 'B',[round(v,2) for v in p],t.width.value_nm/1e6)
for a in get('KOT_PCB_VIA'):
    t = M('kiapi.board.types.Via')(); a.Unpack(t)
    x,y=t.position.x_nm/1e6,t.position.y_nm/1e6
    if inr(x,y): print('V',t.net.name,round(x,2),round(y,2))
