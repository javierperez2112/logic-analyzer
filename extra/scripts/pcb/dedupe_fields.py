"""Quita campos repetidos (MPN, Manufacturer, KiLib_Generator...) de los footprints. dedupe_fields.py <sock> [--dry] [REF...]
Conserva, por nombre, el primero con texto no vacio."""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); dry = '--dry' in sys.argv; only = set(a for a in sys.argv[2:] if not a.startswith('--'))
doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
FI, Field = M('kiapi.board.types.FootprintInstance'), M('kiapi.board.types.Field')
upd = M('kiapi.common.commands.UpdateItems')(); upd.header.document.CopyFrom(doc)
n = 0
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    f = FI(); a.Unpack(f); ref = f.reference_field.text.text.text
    if only and ref not in only: continue
    keep = {}; items = list(f.definition.items); drop = []
    for i, it in enumerate(items):
        if it.type_url.endswith('.Field'):
            o = Field(); it.Unpack(o); nm = o.name; txt = o.text.text.text
            if nm in keep:
                j, t0 = keep[nm]
                if not t0 and txt: drop.append(j); keep[nm] = (i, txt)
                else: drop.append(i)
            else: keep[nm] = (i, txt)
    if not drop: continue
    print(ref, 'quita', len(drop)); n += 1
    new = [it for i, it in enumerate(items) if i not in set(drop)]
    del f.definition.items[:]
    for it in new: f.definition.items.add().CopyFrom(it)
    upd.items.add().Pack(f)
print('footprints', n)
if not dry and n:
    bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
    try:
        r = api.call(upd, 'kiapi.common.commands.UpdateItemsResponse')
        bad = [x.status for x in r.updated_items if x.status.code != 1]; print('errores', bad[:3]); ok = not bad
    finally:
        ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
        ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = 'Quitar campos repetidos'
        api.call(ec, 'kiapi.common.commands.EndCommitResponse')
