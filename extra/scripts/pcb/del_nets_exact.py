"""Borra pistas y vias de redes por nombre exacto. del_nets_exact.py <sock> NET..."""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
names = set(sys.argv[2:]); ids = []
for k, cls in (('KOT_PCB_TRACE', 'Track'), ('KOT_PCB_ARC', 'ArcTrack'), ('KOT_PCB_VIA', 'Via')):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
        t = M('kiapi.board.types.' + cls)(); a.Unpack(t)
        if t.net.name in names: ids.append(t.id.value)
print(len(ids), 'a borrar')
if ids:
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in ids: d.item_ids.add().value = i
    api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT'); ec.message = 'Borrar rutas'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
