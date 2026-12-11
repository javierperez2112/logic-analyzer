"""Vuelca posiciones, rotaciones, courtyard (relativo a la posicion) y pads (relativos) de todos los footprints a cur_fps.json."""
import sys, json, math
from kapi import Api, M, enum
from fpmove import get_fps
NM = 1e6
api = Api(sys.argv[1]); doc = api.board_doc('D:/Desktop/backplane-test/logic-analyzer/boards/instrumento')
fps = get_fps(api, doc)
grp = json.load(open('plan.json'))['group']
Pad, Shape = M('kiapi.board.types.Pad'), M('kiapi.board.types.BoardGraphicShape')
CRT = enum('kiapi.board.types.BoardLayer', 'BL_F_CrtYd')
out = {}
for r, f in fps.items():
    px, py = f.position.x_nm / NM, f.position.y_nm / NM
    pads, crt = {}, []
    for it in f.definition.items:
        if it.type_url.endswith('.Pad'):
            p = Pad(); it.Unpack(p)
            pads.setdefault(p.number, []).append((p.position.x_nm / NM - px, p.position.y_nm / NM - py))
        elif it.type_url.endswith('.BoardGraphicShape'):
            s = Shape(); it.Unpack(s)
            if s.layer != CRT: continue
            g = s.shape
            for fld in ('segment', 'rectangle', 'circle', 'arc', 'polygon'):
                if g.HasField(fld):
                    v = getattr(g, fld)
                    if fld == 'segment': crt += [(v.start.x_nm, v.start.y_nm), (v.end.x_nm, v.end.y_nm)]
                    elif fld == 'rectangle': crt += [(v.top_left.x_nm, v.top_left.y_nm), (v.bottom_right.x_nm, v.bottom_right.y_nm)]
                    elif fld == 'circle':
                        rr = math.hypot(v.radius_point.x_nm - v.center.x_nm, v.radius_point.y_nm - v.center.y_nm)
                        crt += [(v.center.x_nm - rr, v.center.y_nm - rr), (v.center.x_nm + rr, v.center.y_nm + rr)]
                    elif fld == 'arc': crt += [(v.start.x_nm, v.start.y_nm), (v.mid.x_nm, v.mid.y_nm), (v.end.x_nm, v.end.y_nm)]
                    elif fld == 'polygon':
                        for pw in v.polygons: crt += [(n.point.x_nm, n.point.y_nm) for n in pw.outline.nodes]
    if crt:
        cb = [min(c[0] for c in crt) / NM - px, min(c[1] for c in crt) / NM - py, max(c[0] for c in crt) / NM - px, max(c[1] for c in crt) / NM - py]
    else:
        q = [a for v in pads.values() for a in v]
        cb = [min(a[0] for a in q) - .5, min(a[1] for a in q) - .5, max(a[0] for a in q) + .5, max(a[1] for a in q) + .5]
    out[r] = dict(g=grp.get(r, '?'), x=px, y=py, rot=f.orientation.value_degrees, cb=cb, pads=pads, fp=f.definition.id.entry_name)
json.dump(out, open('cur_fps.json', 'w'))
print(len(out))
for r in ('J501', 'J301', 'J302', 'JP501', 'J701', 'J702', 'U301', 'U701', 'SW301'):
    print(r, out[r]['x'], out[r]['y'], out[r]['rot'], [round(v, 1) for v in out[r]['cb']])
import collections
print(collections.Counter(round(v['rot']) for v in out.values()))
