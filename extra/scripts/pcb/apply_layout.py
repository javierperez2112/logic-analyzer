"""Mueve todos los footprints a layout_ops.json {ref: [x, y, rot]} (solo posicion; el giro ya esta aplicado)."""
import sys, json
from kapi import Api
from fpmove import get_fps, shift, apply
NM = 1_000_000
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
L = json.load(open('layout_ops.json')); fps = get_fps(api, doc); moved = []
for r, (x, y, rot) in L.items():
    f = fps[r]
    if abs(f.orientation.value_degrees - rot) % 360 > 0.01 and abs(abs(f.orientation.value_degrees - rot) - 360) > 0.01:
        print('giro distinto', r, f.orientation.value_degrees, rot)
    dx, dy = int(round(x * NM)) - f.position.x_nm, int(round(y * NM)) - f.position.y_nm
    if dx or dy:
        shift(f, dx, dy); moved.append(r)
print('mover', len(moved))
apply(api, doc, fps, moved, 'Ubicar todos los componentes dentro del contorno')
