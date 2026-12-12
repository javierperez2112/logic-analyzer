"""Borra pistas/vias de una red con algun extremo en la caja. del_box.py <sock> NET x0 y0 x1 y1"""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
net = sys.argv[2]; x0, y0, x1, y1 = map(float, sys.argv[3:7]); ids = []
def inr(x, y): return x0 <= x <= x1 and y0 <= y <= y1
for k, cls in (('KOT_PCB_TRACE', 'Track'), ('KOT_PCB_VIA', 'Via')):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
        t = M('kiapi.board.types.' + cls)(); a.Unpack(t)
        if t.net.name != net: continue
        if cls == 'Track': pts = [(t.start.x_nm / 1e6, t.start.y_nm / 1e6), (t.end.x_nm / 1e6, t.end.y_nm / 1e6)]
        else: pts = [(t.position.x_nm / 1e6, t.position.y_nm / 1e6)]
        if any(inr(*p) for p in pts): ids.append(t.id.value)
print(len(ids), 'a borrar')
if ids:
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in ids: d.item_ids.add().value = i
    api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT'); ec.message = 'Borrar'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
