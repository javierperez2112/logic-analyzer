"""Borra todas las pistas, arcos y vias de la placa (no toca zonas). del_routing.py <sock> [--dry]"""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
ids = {}
for k in ('KOT_PCB_TRACE', 'KOT_PCB_ARC', 'KOT_PCB_VIA'):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
    cls = {'KOT_PCB_TRACE': 'Track', 'KOT_PCB_ARC': 'ArcTrack', 'KOT_PCB_VIA': 'Via'}[k]
    for a in r.items:
        o = M('kiapi.board.types.' + cls)(); a.Unpack(o); ids[o.id.value] = k
print({k: sum(1 for v in ids.values() if v == k) for k in set(ids.values())})
if '--dry' in sys.argv:
    sys.exit()
d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
for i in ids:
    d.item_ids.add().value = i
bcr = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
ok = False
try:
    r = api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    print('deleted', len(r.deleted_items)); ok = True
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
    ec.message = 'Deshacer el ruteo: borrar todas las pistas y vias'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
