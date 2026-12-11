"""Spread each group about its centre by a factor (keeps relative placement). Writes spread_ops.json for kicad_edit.
Usage: spread.py <sock> <factor>"""
import sys, os, json
from kapi import Api, M, enum
HERE = os.path.dirname(os.path.abspath(__file__)); NM = 1e6
api = Api(sys.argv[1]); k = float(sys.argv[2])
doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
grp = json.load(open(os.path.join(HERE, 'plan.json')))['group']
g = M('kiapi.common.commands.GetItems')(); g.header.document.CopyFrom(doc)
g.types.append(enum('kiapi.common.types.KiCadObjectType', 'KOT_PCB_FOOTPRINT'))
r = api.call(g, 'kiapi.common.commands.GetItemsResponse'); FI = M('kiapi.board.types.FootprintInstance')
pos = {}
for a in r.items:
    f = FI(); a.Unpack(f); pos[f.reference_field.text.text.text] = (f.position.x_nm / NM, f.position.y_nm / NM)
cen = {}
for ref, gn in grp.items():
    cen.setdefault(gn, []).append(pos[ref])
cen = {gn: (sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v)) for gn, v in cen.items()}
ops = []
for ref, (x, y) in pos.items():
    cx, cy = cen[grp[ref]]
    ops.append({'move': ref, 'to': [round(cx + k * (x - cx), 3), round(cy + k * (y - cy), 3)]})
json.dump(ops, open(os.path.join(HERE, 'spread_ops.json'), 'w'))
print(len(ops))
