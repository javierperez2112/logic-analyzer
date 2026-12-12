"""Borra SOLO las vias de las redes dadas. del_vias.py <sock> NET..."""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
names = set(sys.argv[2:]); ids = []
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_VIA'))
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    t = M('kiapi.board.types.Via')(); a.Unpack(t)
    if t.net.name in names: ids.append(t.id.value)
print(len(ids), 'vias a borrar')
if ids:
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in ids: d.item_ids.add().value = i
    api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT'); ec.message = 'Borrar vias'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
