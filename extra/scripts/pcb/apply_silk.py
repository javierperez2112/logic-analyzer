"""Serigrafia de los interruptores (recuadro + leyendas), rotulos de BNC y del header LA. Borra los textos sueltos viejos de F.SilkS.
apply_silk.py <sock>"""
import sys
from kapi import Api, M, enum
NM = 1_000_000
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
SILK = enum('kiapi.board.types.BoardLayer', 'BL_F_SilkS')
Text, Shape = M('kiapi.board.types.BoardText'), M('kiapi.board.types.BoardGraphicShape')
def text(s, x, y, h=1.0, w=None, al='HA_LEFT', th=0.15):
    t = Text(); t.layer = SILK; t.text.text = s
    t.text.position.x_nm, t.text.position.y_nm = int(x * NM), int(y * NM)
    a = t.text.attributes
    a.size.x_nm, a.size.y_nm = int((w or h) * NM), int(h * NM)
    a.stroke_width.value_nm = int(th * NM)
    a.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', al)
    a.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_CENTER')
    a.visible = True
    return t
def rect(x0, y0, x1, y1):
    s = Shape(); s.layer = SILK
    s.shape.attributes.stroke.width.value_nm = 150000
    s.shape.rectangle.top_left.x_nm, s.shape.rectangle.top_left.y_nm = int(x0 * NM), int(y0 * NM)
    s.shape.rectangle.bottom_right.x_nm, s.shape.rectangle.bottom_right.y_nm = int(x1 * NM), int(y1 * NM)
    return s
items = []
for ch, dy in (('CH1', 0), ('CH2', 19.5)):
    items += [rect(16.0, 9.6 + dy, 33.0, 22.9 + dy), text(ch, 16.6, 10.7 + dy),
              text('1: AC/DC (ON=DC)', 16.6, 19.9 + dy, 1.0, 0.85),
              text('2: \u00f720/\u00f72 (ON=\u00f720)', 16.6, 21.4 + dy, 1.0, 0.85)]
# rotulos sobre cada BNC (BNC a 19,5 mm: J101 y = 15,55, J201 35,05, J701 54,55; entre cuerpos hay 3,7 mm)
items += [text('CH1', 14.0, 5.2, 1.5, 1.5, 'HA_CENTER', 0.2), text('CH2', 8.0, 25.3, 1.5, 1.5, 'HA_CENTER', 0.2),
          text('W1 OUT', 8.0, 44.8, 1.5, 1.5, 'HA_CENTER', 0.2)]
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_TEXT'))
old = []
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    t = Text(); a.Unpack(t)
    if t.layer == SILK: old.append(t.id.value)
gs = M('kiapi.common.commands.GetItems')(); gs.header.document.CopyFrom(doc)
gs.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_SHAPE'))
for a in api.call(gs, 'kiapi.common.commands.GetItemsResponse').items:       # recuadros de interruptores viejos
    sh = Shape(); a.Unpack(sh)
    if sh.layer == SILK: old.append(sh.id.value)
print('viejos', len(old))
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
try:
    if old:
        d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
        for i in old: d.item_ids.add().value = i
        api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc)
    for it in items: ci.items.add().Pack(it)
    r = api.call(ci, 'kiapi.common.commands.CreateItemsResponse')
    bad = [x.status.error_message for x in r.created_items if x.status.code != 1]
    print('creados', len(r.created_items), bad[:3]); ok = not bad
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
    ec.message = 'Serigrafia de interruptores y rotulos'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
