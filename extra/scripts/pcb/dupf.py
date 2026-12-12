"""Campos de usuario repetidos en footprints. dupf.py <sock> [--del] : lista; con --del borra copias (por uuid) via DeleteItems.
Se conserva, por nombre, el campo cuyo valor NO figura en BAD (valores viejos) y, de entre ellos, el primero."""
import sys
from kapi import Api, M, enum
BAD = {('Y301', 'MPN', 'ABM8-272-T3'), ('Y301', 'Manufacturer', 'Abracon LLC')}
api = Api(sys.argv[1]); dele = '--del' in sys.argv
doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
FI, Field = M('kiapi.board.types.FootprintInstance'), M('kiapi.board.types.Field')
ids = []
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    f = FI(); a.Unpack(f); ref = f.reference_field.text.text.text
    by = {}
    for it in f.definition.items:
        if it.type_url.endswith('.Field'):
            o = Field(); it.Unpack(o); by.setdefault(o.name, []).append((o.text.id.value if o.text.id.value else o.id.id, o.text.text.text))
    for nm, lst in by.items():
        if len(lst) > 1:
            good = [x for x in lst if (ref, nm, x[1]) not in BAD] or lst
            keep = good[0]
            for x in lst:
                if x is not keep: ids.append(x[0])
            print(ref, nm, [x[1][:22] for x in lst], 'keep', keep[1][:22])
print(len(ids), 'a borrar')
if dele and ids:
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in ids: d.item_ids.add().value = i
    r = api.call(d, 'kiapi.common.commands.DeleteItemsResponse'); print([ (x.id.value[:8], x.status) for x in r.deleted_items][:3])
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT'); ec.message = 'Quitar campos repetidos'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
