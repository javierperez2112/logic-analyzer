import sys
from kapi import *
api = Api(sys.argv[1])
doc = api.board_doc(r'D:\Desktop\backplane-test\logic-analyzer\boards\instrumento')
g = M('kiapi.common.commands.GetItemsFromLibrary')()
g.type = enum('kiapi.common.types.LibraryType', 'LT_FOOTPRINT'); g.document.CopyFrom(doc)
i = g.item_ids.add(); i.library_nickname = 'Resistor_SMD'; i.entry_name = 'R_0603_1608Metric'
r = api.call(g, 'kiapi.common.commands.GetItemsResponse')
FP = M('kiapi.board.types.Footprint'); fpd = FP(); r.items[0].Unpack(fpd)
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse')
inst = M('kiapi.board.types.FootprintInstance')()
inst.position.x_nm = 50000000; inst.position.y_nm = 50000000; inst.orientation.value_degrees = 90
inst.layer = enum('kiapi.board.types.BoardLayer', 'BL_F_Cu')
inst.definition.CopyFrom(fpd)
Pad = M('kiapi.board.types.Pad')
items = []
for a in inst.definition.items:
    if a.type_url.endswith('kiapi.board.types.Pad'):
        p = Pad(); a.Unpack(p)
        if p.number == '1': p.net.name = 'GND'
        a.Pack(p)
inst.reference_field.CopyFrom(fpd.reference_field); inst.reference_field.text.text.text = 'RTEST'
inst.value_field.CopyFrom(fpd.value_field); inst.value_field.text.text.text = '1k'
ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc); ci.items.add().Pack(inst)
res = api.call(ci, 'kiapi.common.commands.CreateItemsResponse')
print('create', res.status, [ (x.status.code, x.status.error_message) for x in res.created_items])
ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id); ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT')
api.call(ec, 'kiapi.common.commands.EndCommitResponse'); print('committed')
gi = M('kiapi.common.commands.GetItems')(); gi.header.document.CopyFrom(doc); gi.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
rr = api.call(gi, 'kiapi.common.commands.GetItemsResponse')
FI = M('kiapi.board.types.FootprintInstance')
for a in rr.items:
    f = FI(); a.Unpack(f)
    print(f.reference_field.text.text.text, f.position, f.orientation)
    for b in f.definition.items:
        if b.type_url.endswith('Pad'):
            p = Pad(); b.Unpack(p); print(' pad', p.number, p.position.x_nm, p.position.y_nm, p.net.name)

