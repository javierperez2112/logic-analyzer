"""Lista pistas y vias (red, capa, ancho, extremos). lstracks.py <sock>"""
import sys, collections
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
T = M('kiapi.board.types.Track'); V = M('kiapi.board.types.Via')
def get(k):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    return api.call(g, 'kiapi.common.commands.GetItemsResponse').items
agg = collections.defaultdict(lambda: [0, 0.0, set()])
for a in get('KOT_PCB_TRACE'):
    t = T(); a.Unpack(t); L = ((t.end.x_nm - t.start.x_nm) ** 2 + (t.end.y_nm - t.start.y_nm) ** 2) ** .5 / 1e6
    k = (t.net.name, t.layer); agg[k][0] += 1; agg[k][1] += L; agg[k][2].add(t.width.value_nm / 1e6)
for k, v in sorted(agg.items()): print(k, v[0], round(v[1], 2), sorted(v[2]))
print('vias', len(get('KOT_PCB_VIA')))
