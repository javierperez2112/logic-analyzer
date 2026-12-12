"""Disposicion compacta del analizador (2 grupos de 8 bits): buffer con el lado B al norte (hacia el micro), RN serie B encima,
abajo: RN serie A + pull-downs, ESD, tira. Modifica `cur` (dict de rigid) de modo que cada grupo sea un bloque rigido con ancla U506/U507."""
import math
def rotpt(p, k):
    k %= 4; x, y = p
    return [(x, y), (y, -x), (-x, -y), (-y, x)][k]
def rotcb(cb, k):
    x0, y0, x1, y1 = cb; k %= 4
    return [[x0, y0, x1, y1], [y0, -x1, y1, -x0], [-x1, -y1, -x0, -y0], [-y1, x0, -y0, x1]][k]
def reorient(f, rot_new, x, y):
    k = int(round((rot_new - f['rot']) / 90.0)) % 4
    g = dict(f); g['x'], g['y'], g['rot'] = x, y, ((rot_new + 180) % 360) - 180
    g['cb'] = rotcb(f['cb'], k); g['pads'] = {n: [rotpt(p, k) for p in v] for n, v in f['pads'].items()}
    return g
GROUPS = {
 1: dict(buf='U506', rnb=('RN503', 'RN506'), rna=('RN501', 'RN504'), rnp=('RN502', 'RN505'), esd=('U501', 'U502'), strip='J501', cv='C501', c3='C502'),
 2: dict(buf='U507', rnb=('RN509', 'RN512'), rna=('RN507', 'RN510'), rnp=('RN508', 'RN511'), esd=('U503', 'U504'), strip='J502', cv='C503', c3='C504'),
}
def build(cur, bx=(40.0, 56.0), by=80.0):
    """devuelve {ref: (x, y, rot)} con cada ancla en (bx[g], by)."""
    out = {}
    for g, d in GROUPS.items():
        X, Y = bx[g - 1], by
        out[d['buf']] = (X, Y, 90)
        for i, r in enumerate(d['rnb']): out[r] = (X + (-1.9, 2.1)[i], Y - 5.7, -90)
        for i, r in enumerate(d['rna']): out[r] = (X + (-1.9, 2.1)[i], Y + 5.9, -90)
        out[d['rnp'][0]] = (X - 5.8, Y + 5.9, -90); out[d['rnp'][1]] = (X + 6.0, Y + 5.9, -90)
        for i, r in enumerate(d['esd']): out[r] = (X + (-1.9, 2.1)[i], Y + 9.4, -90)
        out[d['strip']] = (X - 6.35, Y + 13.2, 0) if False else (X - 5.08, Y + 16.4, 90)
        out[d['c3']] = (X - 6.0, Y - 3.3, 90); out[d['cv']] = (X - 6.0, Y + 1.6, 90)
    # J503 (+5V/VREF/V+) con JP501, U505 y R505: fila horizontal para el borde inferior (ancla J503 en (0,0))
    X, Y = 0.0, 0.0
    out['J503'] = (X, Y, 90); out['JP501'] = (X + 13.0, Y, 90); out['U505'] = (X + 3.6, Y - 3.4, 0); out['R505'] = (X + 8.0, Y - 3.2, 90)
    res = {}
    for r, (x, y, rot) in out.items(): res[r] = reorient(cur[r], rot, x, y)
    return res
