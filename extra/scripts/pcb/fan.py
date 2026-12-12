"""Abanico de vias para un bus: cada pin -> pista F.Cu corta -> via, con paso 0.8 entre vias.
fan.py genera ops 'add' (pistas F.Cu + vias). Uso desde otros scripts: fan(nets_pins, d, D, pitch, centre=None)
nets_pins: lista [(net, (px,py))] ordenada a lo largo del conector; d: direccion de salida (dx,dy) axial; D: distancia pin->via.
Devuelve (ops, vias {net:(x,y)})"""
import json
def fan(nets_pins, d, D, pitch=0.8, a=0.5, width=0.2, size=0.6, drill=0.3, layer='F.Cu', centre=None, stagger=False):
    n = (-d[1], d[0]) if d[0] == 0 else (0, 1)   # perpendicular (para d=(1,0): (0,1); para d=(0,+-1): (+-1.. ) ver abajo)
    if d[0] == 0: n = (1, 0)
    k = len(nets_pins)
    # coordenada perpendicular de cada pin
    perp = [p[0] * n[0] + p[1] * n[1] for _, p in nets_pins]
    c = centre if centre is not None else sum(perp) / k
    ops, vias = [], {}
    T = [c + (i - (k - 1) / 2) * pitch - perp[i] for i in range(k)]
    for i, (net, p) in enumerate(nets_pins):
        t = T[i]; at = abs(t)
        rank = sum(1 for j in range(k) if (T[j] * t > 0 and abs(T[j]) > at + 1e-6)) if stagger else 0
        a_i = a + 0.5 * rank
        pts = [p]
        P = lambda s, tt: (p[0] + d[0] * s + n[0] * tt, p[1] + d[1] * s + n[1] * tt)
        if at > 1e-6:
            pts += [P(a_i, 0), P(a_i + at, t)]
        pts += [P(D, t)]
        for u, v in zip(pts, pts[1:]):
            if abs(u[0] - v[0]) < 1e-6 and abs(u[1] - v[1]) < 1e-6: continue
            ops.append({'track': {'from': [round(u[0], 4), round(u[1], 4)], 'to': [round(v[0], 4), round(v[1], 4)], 'width': width, 'layer': layer, 'net': net}})
        vp = pts[-1]; vias[net] = vp
        ops.append({'via': {'at': [round(vp[0], 4), round(vp[1], 4)], 'size': size, 'drill': drill, 'net': net}})
    return ops, vias
if __name__ == '__main__':
    pass
