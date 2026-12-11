"""Crea (o rehace) un Group de KiCad con nombre por bloque funcional segun blocks.json.
make_groups.py <sock>"""
import sys, json, os
from kapi import Api, M, enum
from fpmove import get_fps
HERE = os.path.dirname(os.path.abspath(__file__))
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
Group = M('kiapi.board.types.Group')
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_GROUP'))
r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
old = []
for a in r.items:
    o = Group(); a.Unpack(o); old.append(o)
print('grupos existentes:', [(o.name, len(o.items)) for o in old])
fps = get_fps(api, doc)
blocks = json.load(open(os.path.join(HERE, 'blocks.json')))
NAMES = {'CH1': 'CH1', 'CH2': 'CH2', 'ADC1': 'ADC1', 'ADC2': 'ADC2', 'TRG': 'Trigger', 'GEN': 'Generador', 'MCU': 'MCU', 'EXP': 'Expansor',
         'USB': 'USB-C', 'PWR': 'Alimentacion', 'LA': 'Analizador'}
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
ok = False
try:
    if old:
        d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
        for o in old: d.item_ids.add().CopyFrom(o.id)
        api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    cr = M('kiapi.common.commands.CreateItems')(); cr.header.document.CopyFrom(doc)
    for b, refs in blocks.items():
        grp = Group(); grp.name = NAMES[b]
        for ref in refs:
            if ref in fps: grp.items.add().CopyFrom(fps[ref].id)
        cr.items.add().Pack(grp)
        print(b, len(grp.items))
    res = api.call(cr, 'kiapi.common.commands.CreateItemsResponse')
    bad = [x.status for x in res.created_items if x.status.code != 1]
    print('creados', len(res.created_items), 'errores', bad[:3]); ok = not bad
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = 'Grupos por bloque funcional'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
