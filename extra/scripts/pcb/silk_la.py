"""Serigrafia del analizador: numero de pin de las tiras J501/J502, titulos, rotulos del conector de alimentacion J503 y OUT de los LED de direccion.
Borra el rotulo viejo "LA 0-15". silk_la.py <sock>"""
import sys
from kapi import Api, M, enum
NM = 1_000_000
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
SILK = enum('kiapi.board.types.BoardLayer', 'BL_F_SilkS')
Text = M('kiapi.board.types.BoardText')
def text(s, x, y, h=1.0, w=None, al='HA_CENTER', rot=0, th=0.15):
    t = Text(); t.layer = SILK; t.text.text = s
    t.text.position.x_nm, t.text.position.y_nm = int(round(x * NM)), int(round(y * NM))
    a = t.text.attributes
    a.size.x_nm, a.size.y_nm = int((w or h) * NM), int(h * NM)
    a.stroke_width.value_nm = int(th * NM)
    a.horizontal_alignment = enum('kiapi.common.types.HorizontalAlignment', al)
    a.vertical_alignment = enum('kiapi.common.types.VerticalAlignment', 'VA_CENTER')
    a.angle.value_degrees = rot
    a.visible = True
    return t
items = []
YL = 83.95                                   # fila de numeros sobre la fila superior de pines
# Cada columna de la tira lleva el numero de LA de su pin de la fila inferior (impar); el de la fila superior es +1.
# Al costado de cada fila va la etiqueta "+0" / "+1" para que se lea sin ambiguedad.
for n0, x0, title, tx in ((0, 11.57, 'LA 0-7', 9.9), (8, 26.27, 'LA 8-15', 37.7)):
    labs = [str(n0), str(n0 + 2), 'GND', str(n0 + 4), str(n0 + 6)]
    for k, s in enumerate(labs):
        items.append(text(s, x0 + 2.54 * k, YL, 1.0, 0.85 if s == 'GND' else 1.0))
    items.append(text(title, tx, YL, 1.0, 0.85 if title == 'LA 0-7' else 0.62, 'HA_RIGHT' if title == 'LA 0-7' else 'HA_LEFT'))
    xt = x0 - 2.35
    items.append(text('+1', xt, 85.64, 1.0, 0.7)); items.append(text('+0', xt, 88.18, 1.0, 0.7))
# conector de alimentacion J503 (1x4 vertical en x = 11,57): rotulo a la izquierda de cada pin
for i, s in enumerate(('VREF', 'V+', '+5V', 'GND')):
    items.append(text(s, 9.45, 73.27 + 2.54 * i, 1.0, 0.85, 'HA_RIGHT'))
items.append(text('ALIM', 9.45, 71.35, 1.0, 0.85, 'HA_RIGHT'))
# LED de direccion: encendido = SALIDA
items.append(text('OUT', 46.9, 71.25, 1.0, 0.85, 'HA_CENTER', 90))
items.append(text('OUT', 46.9, 74.5, 1.0, 0.85, 'HA_CENTER', 90))
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_TEXT'))
old = []
for a in api.call(g, 'kiapi.common.commands.GetItemsResponse').items:
    t = Text(); a.Unpack(t)
    import re
    if t.layer == SILK and (t.text.text in ('LA 0-15', 'LA 0-7', 'LA 8-15', 'OUT', 'ALIM', 'VREF', 'V+', '+5V', 'GND') or re.fullmatch(r'\d+(/\d+)?|\+[01]|LA8-15', t.text.text)):
        old.append(t.id.value)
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
    ec.message = 'Serigrafia del analizador: numeros de pin, titulos, alimentacion y LED OUT'
    api.call(ec, 'kiapi.common.commands.EndCommitResponse')
