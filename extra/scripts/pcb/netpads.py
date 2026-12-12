"""Vuelca netpads.json {red: [[ref, pad, x, y, rot_fp]]} con la posicion absoluta de cada pad. netpads.py <sock>"""
import sys, json
from kapi import Api, M
from fpmove import get_fps
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc); Pad = M('kiapi.board.types.Pad'); out = {}
for r, f in fps.items():
    for it in f.definition.items:
        if it.type_url.endswith('.Pad'):
            p = Pad(); it.Unpack(p)
            out.setdefault(p.net.name, []).append([r, p.number, p.position.x_nm / 1e6, p.position.y_nm / 1e6])
json.dump(out, open('netpads.json', 'w'))
print(len(out), 'redes')
