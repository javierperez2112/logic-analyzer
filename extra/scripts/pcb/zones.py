"""Crea la zona de +3V3 en In2.Cu (placa entera; las demas alimentaciones van por pista). zones.py <sock>
In1.Cu = GND entero (ya existe, GND_In1)."""
import sys
from kapi import Api, M, enum
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc); g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_ZONE'))
items = api.call(g, 'kiapi.common.commands.GetItemsResponse').items
Zone = M('kiapi.board.types.Zone'); zs = []
for a in items:
    z = Zone(); a.Unpack(z); zs.append(z)
names = [z.name for z in zs]; print('zonas:', names)
if '3V3_In2' in names: sys.exit('ya existe')
base = [z for z in zs if z.name == 'GND_In1'][0]
z = Zone(); z.CopyFrom(base); z.ClearField('id'); z.ClearField('filled_polygons'); z.filled = False
z.name = '3V3_In2'; z.ClearField('layers'); z.layers.append(enum('kiapi.board.types.BoardLayer', 'BL_In2_Cu'))
z.copper_settings.net.name = '+3V3'
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
try:
    cr = M('kiapi.common.commands.CreateItems')(); cr.header.document.CopyFrom(doc); cr.items.add().Pack(z)
    r = api.call(cr, 'kiapi.common.commands.CreateItemsResponse'); print([x.status.code for x in r.created_items]); ok = True
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP'); ec.message = 'Zona +3V3 en In2.Cu'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
