"""del_via_at.py <sock> x,y [x,y...] : borra solo las vias en esas posiciones (tolerancia 0,06 mm)"""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
pts = [tuple(map(float, a.split(','))) for a in sys.argv[2:]]
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_VIA'))
ids = []
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    v = M('kiapi.board.types.Via')(); a.Unpack(v)
    x, y = v.position.x_nm / 1e6, v.position.y_nm / 1e6
    if any(abs(x - p[0]) < 0.06 and abs(y - p[1]) < 0.06 for p in pts): ids.append(v.id)
print(len(ids), 'vias a borrar')
d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
for i in ids: d.item_ids.add().CopyFrom(i)
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT'); ec.message = 'vias colgadas'
api.call(ec, 'kiapi.common.commands.EndCommitResponse')
