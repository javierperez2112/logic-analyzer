"""Cambia el offset (mm) del modelo 3D de una huella. model_off.py <sock> <ref> <ox> <oy> <oz>"""
import sys
from kapi import Api, M, enum
from fpmove import get_fps, apply
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc); r = sys.argv[2]; f = fps[r]
for it in f.definition.items:
    if it.type_url.endswith('Footprint3DModel'):
        m = M('kiapi.board.types.Footprint3DModel')(); it.Unpack(m)
        m.offset.x_nm, m.offset.y_nm, m.offset.z_nm = (float(v) for v in sys.argv[3:6]); it.Pack(m); print(m.filename, m.offset)
apply(api, doc, fps, [r], 'Modelo 3D de %s alineado con los pads' % r)
