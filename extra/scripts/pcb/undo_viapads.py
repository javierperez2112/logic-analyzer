"""Borra las vias/pistas listadas en viapads_out.json (ultima tanda). undo_viapads.py <sock>"""
import sys, json
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
o = json.load(open('viapads_out.json')); ids = []
def close(a, b): return abs(a - b) < 2e-3
vs = [(x, y, n) for x, y, n in o['vias']]; ts = [(a, b, n) for a, b, n in o['tracks']]
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_VIA'))
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    t = M('kiapi.board.types.Via')(); a.Unpack(t); x, y = t.position.x_nm / 1e6, t.position.y_nm / 1e6
    if any(close(x, v[0]) and close(y, v[1]) and t.net.name == v[2] for v in vs): ids.append(t.id.value)
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_TRACE'))
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    t = M('kiapi.board.types.Track')(); a.Unpack(t); p = (t.start.x_nm / 1e6, t.start.y_nm / 1e6, t.end.x_nm / 1e6, t.end.y_nm / 1e6)
    if any(close(p[0], q[0][0]) and close(p[1], q[0][1]) and close(p[2], q[1][0]) and close(p[3], q[1][1]) and t.net.name == q[2] for q in ts): ids.append(t.id.value)
print(len(ids), 'a borrar (vias', len(vs), 'pistas', len(ts), ')')
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
for i in ids: d.item_ids.add().value = i
api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT'); ec.message = 'Deshacer tanda de vias'
api.call(ec, 'kiapi.common.commands.EndCommitResponse')
