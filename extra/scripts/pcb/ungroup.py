"""Quita todos los grupos de KiCad de la placa (los componentes quedan en su sitio). ungroup.py <sock>"""
import sys
from kapi import Api, M, enum
from fpmove import get_fps
api = Api(sys.argv[1]); 
from kipy.client import KiCadClient
import os, time
api.c = KiCadClient('ipc://' + sys.argv[1], 'ungroup-%d' % int(time.time()), os.environ.get('KICAD_API_TOKEN', ''), 20000)
doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
Group = M('kiapi.board.types.Group')
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_GROUP'))
r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
old = []
for a in r.items:
    o = Group(); a.Unpack(o); old.append(o)
print('grupos:', [(o.name, len(o.items)) for o in old])
n0 = len(get_fps(api, doc))
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
ok = False
try:
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for o in old: d.item_ids.add().CopyFrom(o.id)
    res = api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    print('borrados', len(res.deleted_items), [x.status for x in res.deleted_items if x.status != 1][:3]); ok = True
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = 'Quitar grupos de bloque'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
print('footprints antes', n0, 'despues', len(get_fps(api, doc)))
