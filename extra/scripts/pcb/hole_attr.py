"""Marca los agujeros de montaje H1..H4 como "no en esquematico" y fuera de BOM / posiciones (para que la paridad no los cuente).
hole_attr.py <sock>"""
import sys
from kapi import Api
from fpmove import get_fps, apply
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc); mv = []
for r, f in fps.items():
    if r[0] == 'H' and r[1:].isdigit():
        f.attributes.not_in_schematic = True
        f.attributes.exclude_from_bill_of_materials = True
        f.attributes.exclude_from_position_files = True
        mv.append(r)
apply(api, doc, fps, mv, 'Agujeros de montaje: no en esquematico')
