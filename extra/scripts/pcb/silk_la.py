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
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
cur = json.load(open(os.path.join(HERE, 'cur_fps.json')))       # ginfo.py: posiciones actuales
items = []
def pos(r): return cur[r]['x'], cur[r]['y']
# tiras J501 / J502 (giradas 90 grados: pin 1 abajo a la izquierda, fila superior = pines pares)
for n0, r, title in ((0, 'J501', 'LA 0-7'), (8, 'J502', 'LA 8-15')):
    x0, y1 = pos(r); ytop = y1 - 2.54
    YL = ytop - 2.05                                     # fila de numeros sobre la fila superior de pines (despeja el contorno de la tira)
    labs = [str(n0), str(n0 + 2), 'GND', str(n0 + 4), str(n0 + 6)]
    for k, s_ in enumerate(labs):
        items.append(text(s_, x0 + 2.54 * k, YL, 1.0, 0.85 if s_ == 'GND' else 1.0))
    items.append(text('+1', x0 - 2.35, ytop, 1.0, 0.7)); items.append(text('+0', x0 - 2.35, y1, 1.0, 0.7))
    items.append(text(title, x0 + 5.08, y1 + 2.8, 1.0, 0.85))       # titulo debajo de la tira
# conector de alimentacion J503 (1x4 vertical): rotulo a la izquierda de cada pin
xj, yj = pos('J503')
for i, s_ in enumerate(('VREF', 'V+', '+5V', 'GND')):
    items.append(text(s_, xj - 2.1, yj + 2.54 * i, 1.0, 0.85, 'HA_RIGHT'))
items.append(text('ALIM', xj - 2.1, yj - 2.0, 1.0, 0.85, 'HA_RIGHT'))
# LED de direccion: "OUT" (encendido = SALIDA) en el primer lugar libre junto a cada LED
boxes = []
for r, v in cur.items():
    x, y = v['x'], v['y']; b_ = v['cb']; boxes.append((r, x + b_[0], y + b_[1], x + b_[2], y + b_[3]))
placed = []
def free(bx, own):
    for r, x0_, y0_, x1_, y1_ in boxes:
        if r != own and not (bx[2] <= x0_ or x1_ <= bx[0] or bx[3] <= y0_ or y1_ <= bx[1]): return False
    return all(bx[2] <= p[0] or p[2] <= bx[0] or bx[3] <= p[1] or p[3] <= bx[1] for p in placed)
for r in ('D501', 'D502'):
    x, y = pos(r); w, h = 2.4, 1.3
    for dx, dy, al in ((-2.6, 0, 'HA_RIGHT'), (2.6, 0, 'HA_LEFT'), (0, -1.8, 'HA_CENTER'), (0, 1.8, 'HA_CENTER')):
        tx, ty = x + dx, y + dy
        bx = (tx - w, ty - h / 2, tx, ty + h / 2) if al == 'HA_RIGHT' else ((tx, ty - h / 2, tx + w, ty + h / 2) if al == 'HA_LEFT' else (tx - w / 2, ty - h / 2, tx + w / 2, ty + h / 2))
        if free(bx, r):
            items.append(text('OUT', tx, ty, 1.0, 0.85, al)); placed.append(bx); break
    else:
        print('OUT sin lugar junto a', r)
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
