"""Agrega el modelo 3D simple (disco de estano de 1,5 mm, instrumento.3dshapes/TestPoint_Pad_D1.5mm.wrl) a los puntos de prueba TP*.
La escala 0,3937 convierte las unidades VRML de KiCad (2,54 mm) a mm... se deja en 1 porque el .wrl ya esta en esas unidades.
add_tp_models.py <sock>"""
import sys
from kapi import Api, M, enum
from fpmove import get_fps, apply
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc); mv = []
for r, f in fps.items():
    if not (r.startswith('TP') and r[2:].isdigit()): continue
    if any(it.type_url.endswith('Footprint3DModel') for it in f.definition.items): continue
    m = M('kiapi.board.types.Footprint3DModel')()
    m.filename = '${KIPRJMOD}/instrumento.3dshapes/TestPoint_Pad_D1.5mm.wrl'
    m.scale.x_nm = m.scale.y_nm = m.scale.z_nm = 1.0
    m.visible = True; m.opacity = 1.0
    f.definition.items.add().Pack(m); mv.append(r)
print('con modelo nuevo:', mv)
apply(api, doc, fps, mv, 'Modelo 3D simple de los puntos de prueba')
