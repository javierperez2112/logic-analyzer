"""Contorno 100 x H, zona GND_In1 al mismo contorno, y borra marcos/textos de grupo (Dwgs.User / Cmts.User).
apply_outline.py <sock> <H>"""
import sys
from kapi import Api, M, enum
H = float(sys.argv[2]); NM = 1_000_000
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
def items(k):
    g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
    g.types.append(enum('kiapi.common.types.KiCadObjectType', k))
    return api.call(g, 'kiapi.common.commands.GetItemsResponse').items
Shape, Text, Zone = M('kiapi.board.types.BoardGraphicShape'), M('kiapi.board.types.BoardText'), M('kiapi.board.types.Zone')
EDGE, DW, CM = (enum('kiapi.board.types.BoardLayer', n) for n in ('BL_Edge_Cuts', 'BL_Dwgs_User', 'BL_Cmts_User'))
upd = M('kiapi.common.commands.UpdateItems')(); upd.header.document.CopyFrom(doc)
dele = []
for a in items('KOT_PCB_SHAPE'):
    s = Shape(); a.Unpack(s)
    if s.layer == EDGE:
        s.shape.rectangle.bottom_right.y_nm = int(H * NM); upd.items.add().Pack(s); print('edge ok')
    elif s.layer == DW:
        dele.append(s.id.value)
for a in items('KOT_PCB_TEXT'):
    t = Text(); a.Unpack(t)
    if t.layer == CM:
        dele.append(t.id.value)
for a in items('KOT_PCB_ZONE'):
    z = Zone(); a.Unpack(z)
    for poly in z.outline.polygons:
        for n in poly.outline.nodes:
            if n.point.y_nm >= 80_000_000: n.point.y_nm = int(H * NM)
    print('zone', [(n.point.x_nm / NM, n.point.y_nm / NM) for n in z.outline.polygons[0].outline.nodes])
    upd.items.add().Pack(z)
print('delete', len(dele))
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
try:
    r = api.call(upd, 'kiapi.common.commands.UpdateItemsResponse'); print([x.status.code for x in r.updated_items])
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in dele: d.item_ids.add().value = i
    if dele:
        r = api.call(d, 'kiapi.common.commands.DeleteItemsResponse'); print('deleted', len(r.deleted_items))
    ok = True
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
    ec.message = 'Contorno 100 x %g mm, plano GND ajustado, borrar marcos de grupo' % H
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
