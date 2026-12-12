"""Genera pistas con esquinas a 45 grados para un haz anidado. bz.py <json> -> imprime la lista 'add' para kicad_edit
json: {"layer":"F.Cu","width":0.2,"c":0.4,"nets":{"ADC2_D2":[[x,y],[x,y],...],...}}   (polilinea ortogonal; las esquinas se cortan a 45)"""
import sys, json
def chamfer(pts, c):
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, d = pts[i - 1], pts[i], pts[i + 1]
        l1 = ((b[0]-a[0])**2 + (b[1]-a[1])**2) ** .5; l2 = ((d[0]-b[0])**2 + (d[1]-b[1])**2) ** .5
        cc = min(c, l1 / 2 - 0.01, l2 / 2 - 0.01)
        if cc <= 0.05: out.append(b); continue
        p1 = (b[0] + (a[0]-b[0]) / l1 * cc, b[1] + (a[1]-b[1]) / l1 * cc); p2 = (b[0] + (d[0]-b[0]) / l2 * cc, b[1] + (d[1]-b[1]) / l2 * cc)
        out += [p1, p2]
    out.append(pts[-1]); return out
def gen(spec):
    ops = []
    for net, pts in spec['nets'].items():
        c = spec.get('c_' + net, spec.get('c', 0.4))
        P = chamfer([tuple(p) for p in pts], c)
        for a, b in zip(P, P[1:]):
            if abs(a[0]-b[0]) < 1e-6 and abs(a[1]-b[1]) < 1e-6: continue
            ops.append({'track': {'from': [round(a[0], 4), round(a[1], 4)], 'to': [round(b[0], 4), round(b[1], 4)], 'width': spec.get('width', 0.2), 'layer': spec.get('layer', 'F.Cu'), 'net': net}})
    return ops
if __name__ == '__main__':
    print(json.dumps({'add': gen(json.load(open(sys.argv[1])))}))
