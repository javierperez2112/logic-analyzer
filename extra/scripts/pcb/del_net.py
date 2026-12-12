"""Borra pistas y vias de las redes dadas (prefijo con *). del_net.py <sock> <red>... [--dry]"""
import sys, fnmatch
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
pats = [a for a in sys.argv[2:] if not a.startswith('--')]
ids = []
for k, cls in (('KOT_PCB_TRACE', 'Track'), ('KOT_PCB_ARC', 'ArcTrack'), ('KOT_PCB_VIA', 'Via')):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
        o = M('kiapi.board.types.' + cls)(); a.Unpack(o)
        if any(fnmatch.fnmatch(o.net.name, p) for p in pats): ids.append(o.id.value)
print(len(ids), 'items')
if '--dry' not in sys.argv and ids:
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in ids: d.item_ids.add().value = i
    bcr = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    try: r = api.call(d, 'kiapi.common.commands.DeleteItemsResponse'); print('deleted', len(r.deleted_items))
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bcr.id); api.call(ec, 'kiapi.common.commands.EndCommitResponse')
