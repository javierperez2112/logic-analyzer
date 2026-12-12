"""Serigrafia de las tiras de pines alineadas en el borde inferior (J503, JP501, J302, J501, J502).
Pin 1 abajo a la izquierda en todas, fila de pin 1 en y=Y1. 2x5: numeros sobre la fila superior; 1xN: rotulos en dos alturas alternadas sobre cada pin.
silk_strips.py <sock>"""
import sys, re
from kapi import Api, M, enum
NM = 1_000_000; Y1 = 96.9; P = 2.54
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
SILK = enum('kiapi.board.types.BoardLayer', 'BL_F_SilkS'); Text = M('kiapi.board.types.BoardText')
def text(s, x, y, h=1.0, w=None, al='HA_CENTER', rot=0):
    t = Text(); t.layer = SILK; t.text.text = s
    t.text.position.x_nm, t.text.position.y_nm = int(round(x * NM)), int(round(y * NM))
    a = t.text.attributes; a.size.x_nm, a.size.y_nm = int((w or h) * NM), int(h * NM)
    a.stroke_width.value_nm = 150000
    a.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', al)
    a.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_CENTER')
    a.angle.value_degrees = rot; a.visible = True
    return t
items = []
for n0, x0 in ((0, 59.0), (8, 79.5)):
    YL = Y1 - P - 2.05
    for k, s in enumerate([str(n0), str(n0 + 2), 'GND', str(n0 + 4), str(n0 + 6)]):
        items.append(text(s, x0 + P * k, YL, 1.0, 0.85 if s == 'GND' else 1.0))
    items.append(text('+1', x0 - 2.35, Y1 - P, 1.0, 0.7)); items.append(text('+0', x0 - 2.35, Y1, 1.0, 0.7))
for x0, labs in ((10.0, ('VREF', 'V+', '+5V', 'GND')), (28.0, ('3V3', 'VIO', 'VREF')), (43.5, ('SWCLK', 'GND', 'SWDIO'))):
    for k, s in enumerate(labs):
        items.append(text(s, x0 + P * k, Y1 - (2.3 if k % 2 == 0 else 3.7), 1.0, 0.85))
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_TEXT'))
old = []
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    t = Text(); a.Unpack(t)
    if t.layer == SILK and t.text.position.y_nm / NM >= 86 and (t.text.text in ('ALIM', 'VREF', 'V+', '+5V', 'GND', '3V3', 'VIO', 'SWCLK', 'SWDIO') or re.fullmatch(r'\d+|\+[01]', t.text.text)):
        old.append(t.id.value)
print('viejos', len(old))
bc = api.call(M('kiapi.common.commands.BeginCommit')(), 'kiapi.common.commands.BeginCommitResponse'); ok = False
try:
    d = M('kiapi.common.commands.DeleteItems')(); d.header.document.CopyFrom(doc)
    for i in old: d.item_ids.add().value = i
    if old: api.call(d, 'kiapi.common.commands.DeleteItemsResponse')
    ci = M('kiapi.common.commands.CreateItems')(); ci.header.document.CopyFrom(doc)
    for it in items: ci.items.add().Pack(it)
    r = api.call(ci, 'kiapi.common.commands.CreateItemsResponse')
    bad = [x.status.error_message for x in r.created_items if x.status.code != 1]
    print('creados', len(r.created_items), bad[:3]); ok = not bad
finally:
    ec = M('kiapi.common.commands.EndCommit')(); ec.id.CopyFrom(bc.id)
    ec.action = enum('kiapi.common.commands.CommitAction', 'CMA_COMMIT' if ok else 'CMA_DROP')
    ec.message = 'Serigrafia de las tiras alineadas'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
