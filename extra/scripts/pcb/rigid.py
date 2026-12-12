"""Ubicacion por bloques RIGIDOS (giro 90k + traslado) con medicion de cruces de bus, solapes, limites y densidad.
rigid.py <plan.py>  -> imprime metricas y escribe rigid_plan.json {ref:[x,y,rot]} + rigid.png
plan.py define PLAN = {bloque: (k, ax, ay)}  (k = giros de 90 grados antihorarios en pantalla; (ax,ay) = nueva posicion del ancla)."""
import sys, json, math, collections, itertools, os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
cur = {r: v for r, v in json.load(open(os.path.join(HERE, 'cur_fps.json'))).items() if not r.startswith('H')}
npads = json.load(open(os.path.join(HERE, 'netpads.json')))
blocks0 = json.load(open(os.path.join(HERE, 'blocks.json')))
def rotpt(p, k):
    k %= 4
    x, y = p
    return [(x, y), (y, -x), (-x, -y), (-y, x)][k]
def rotcb(cb, k):
    x0, y0, x1, y1 = cb; k %= 4
    return [[x0, y0, x1, y1], [y0, -x1, y1, -x0], [-x1, -y1, -x0, -y0], [-y1, x0, -y0, x1]][k]
import la_gen
_la = {} if os.environ.get('NOLA') == '1' else la_gen.build(cur)
for _r, _f in _la.items(): cur[_r] = _f
# ---------------------------------------------------------------- bloques
B = {k: list(v) for k, v in blocks0.items()}
if 'LA' not in B:
    B['LA'] = [r for k in ('LAB', 'LAA', 'LAX') for r in B.pop(k, [])]
def mv(refs, a, b):
    for r in refs:
        for k in B:
            if r in B[k]: B[k].remove(r)
        B[b].append(r)
for n in ['GEN_DAC', 'GEN_OUT', 'FLASH', 'BOOT', 'RST', 'SWD', 'LA1', 'LA2', 'LAX']: B[n] = []
mv(['U701', 'C701', 'C702', 'C703', 'C704', 'C705', 'C706', 'C709', 'C710', 'R701', 'R702', 'R703', 'R704', 'R705', 'R707'], 'GEN', 'GEN_DAC')
B['GEN_OUT'] = B.pop('GEN')
mv(['U303', 'U304', 'C314', 'C303', 'R306'], 'MCU', 'FLASH')
mv(['SW301', 'R307'], 'MCU', 'BOOT'); mv(['SW302', 'R308'], 'MCU', 'RST'); mv(['J302'], 'MCU', 'SWD')
# R601 queda en TRG por ahora
mv(['U506', 'RN503', 'RN506', 'RN502', 'RN505', 'RN501', 'RN504', 'U501', 'U502', 'J501', 'C501', 'C502'], 'LA', 'LA1')
mv(['U507', 'RN509', 'RN512', 'RN508', 'RN511', 'RN507', 'RN510', 'U503', 'U504', 'J502', 'C503', 'C504'], 'LA', 'LA2')
B['LAX'] = B.pop('LA')
B['LAL'] = ['D501', 'D502', 'R501', 'R502', 'R503', 'R504', 'R506', 'R507']
for r in B['LAL']: B['LAX'].remove(r)
ANCHOR = {'CH1': 'J101', 'CH2': 'J201', 'ADC1': 'U601', 'ADC2': 'U602', 'TRG': 'U604', 'GEN_OUT': 'J701', 'GEN_DAC': 'U701', 'MCU': 'U301', 'FLASH': 'U303', 'BOOT': 'SW301',
          'RST': 'SW302', 'SWD': 'J302', 'EXP': 'U305', 'USB': 'J301', 'PWR': 'U403', 'LA1': 'U506', 'LA2': 'U507', 'LAX': 'J503', 'LAL': 'D501'}
for k, v in B.items(): assert k in ANCHOR and ANCHOR[k] in v, k
BLK = {r: k for k, v in B.items() for r in v}
assert len(BLK) == len(cur), (len(BLK), len(cur), set(cur) - set(BLK))
FIXED = {'CH1', 'CH2', 'GEN_OUT'}
# ---------------------------------------------------------------- transformacion
def place(PLAN):
    out = {}
    for r, f in cur.items():
        b = BLK[r]; k, ax, ay = PLAN.get(b, (0, cur[ANCHOR[b]]['x'], cur[ANCHOR[b]]['y']))
        a = cur[ANCHOR[b]]
        dx, dy = rotpt((f['x'] - a['x'], f['y'] - a['y']), k)
        out[r] = dict(x=ax + dx, y=ay + dy, rot=(f['rot'] + 90 * k + 180) % 360 - 180, k=k, cb=rotcb(f['cb'], k), pads={n: [rotpt(p, k) for p in v] for n, v in f['pads'].items()}, g=b)
    return out
def pad(P, r, n):
    f = P[r]; return [(f['x'] + a, f['y'] + b) for a, b in f['pads'][n]]
def rect(f):
    x0, y0, x1, y1 = f['cb']; return (f['x'] + x0, f['y'] + y0, f['x'] + x1, f['y'] + y1)
# ---------------------------------------------------------------- buses
net_pads = {}
for net, pads in npads.items(): net_pads[net.split('/')[-1]] = [(r, p) for r, p, _, _ in pads]
POWER = {'GND', '+3V3', '+3V3A', '+5V', '+5VA', '-5VA', 'DVDD', 'V+', 'VBUS', 'VIO', 'VREF'}
def seg_net(net, root=None):
    ps = net_pads.get(net, [])
    if root is None:
        root = [p for p in ps if p[0] == 'U301']
        root = root[0] if root else ps[0]
    return [(root, q) for q in ps if q != root and q[0] != root[0]]
BUS = collections.OrderedDict()
def adc_bus(n, rev=True):
    lst = []
    m = 3 - n if os.environ.get('ADCSWAP') == '1' else n
    for k in range(2, 10):
        kk = 11 - k if rev else k
        mcu = [p for p in net_pads['ADC%d_D%d' % (m, kk)] if p[0] == 'U301'][0]
        chip = [p for p in net_pads['ADC%d_D%d' % (n, k)] if p[0] != 'U301'][0]
        lst.append((mcu, chip))
    return lst
BUS['ADC1'] = adc_bus(1)
BUS['ADC2'] = adc_bus(2)
BUS['DAC'] = sum([seg_net('DAC_DB%d' % i) for i in range(8)], [])
def qspi_chain(n):
    ps = {p[0]: p for p in net_pads[n]}
    out = [(ps['U301'], ps['U303'])] if 'U303' in ps else []
    if 'U304' in ps and 'U303' in ps: out.append((ps['U303'], ps['U304']))
    return out
BUS['QSPI'] = sum([qspi_chain(n) for n in ['QSPI_SCLK', 'QSPI_SD0', 'QSPI_SD1', 'QSPI_SD2', 'QSPI_SD3']], []) + [(('U301', '75'), ('U303', '1'))]
BUS['LA'] = sum([seg_net('LA%d' % i) for i in range(16)], []) + sum([seg_net('LA%d_B' % i, None) for i in range(16)], []) + sum([seg_net('LA%d_A' % i, None) for i in range(16)], []) + sum([seg_net('LA%d_J' % i, None) for i in range(16)], [])
BUS['I2C'] = []   # cadena dinamica (ver segs)
def ana(n):
    ps = net_pads.get(n, [])
    for pr in ('CH1', 'CH2', 'GEN_OUT', 'GEN_DAC', 'TRG'):
        root = [p for p in ps if BLK.get(p[0]) == pr]
        if root: break
    return [(root[0], q) for q in ps if q != root[0] and BLK.get(q[0]) != BLK.get(root[0])]
BUS['ANA'] = sum([ana(n) for n in ['CH1_OUT', 'CH2_OUT', 'Net-(U601-AIN)', 'Net-(U702A-+)', 'Net-(U702A--)', 'OFFS1', 'OFFS2']], [])
BUS['CLK'] = sum([seg_net(n) for n in ['ADC1_CLK', 'ADC2_CLK', 'DAC_CLK', 'TRIG1', 'TRIG2']], [])
BUS['USB'] = seg_net('USB_DP') + seg_net('USB_DM') + [(('R305', '1'), ('U302', '1'))] if False else []
OTHER = ['CH1_OUT', 'CH2_OUT', 'TRIG1', 'TRIG2', 'ADC1_CLK', 'ADC2_CLK', 'DAC_CLK', 'SWCLK', 'SWDIO', 'XIN', 'XOUT', 'USB_DP', 'USB_DM']
def i2c_chain(P):
    """cadena vecino-mas-cercano desde el micro sobre la red SDA; la misma cadena para SDA y SCL"""
    ps = {}
    for n in ('I2C_SDA', 'I2C_SCL'):
        for r, p in net_pads[n]:
            if r[0] in 'UJ' or r == 'R313': ps.setdefault(r, {})[n] = p
    order = ['U301']; left = set(ps) - {'U301'}
    while left:
        a = P['U301'] if not order else P[order[-1]]
        nxt = min(left, key=lambda r: math.hypot(P[r]['x'] - a['x'], P[r]['y'] - a['y'])); order.append(nxt); left.remove(nxt)
    S = []
    for n in ('I2C_SDA', 'I2C_SCL'):
        for a, b in zip(order, order[1:]):
            if n in ps[a] and n in ps[b]:
                pa, pb = pad(P, a, ps[a][n]), pad(P, b, ps[b][n])
                if pa and pb: S.append(('I2C', (a, ps[a][n]), (b, ps[b][n]), pa[0], pb[0]))
    return S
def segs(P, names=None):
    S = i2c_chain(P) if (not names or 'I2C' in names) else []
    for bn, lst in BUS.items():
        if names and bn not in names: continue
        for a, b in lst:
            pa, pb = pad(P, *a), pad(P, *b)
            if pa and pb and BLK[a[0]] != BLK[b[0]]: S.append((bn, a, b, pa[0], pb[0]))   # lo interno de un bloque rigido no cambia al ubicarlo
    return S
def ccw(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def cross(s, t):
    a, b, c, d = s[3], s[4], t[3], t[4]
    if a == c or a == d or b == c or b == d: return False
    return ccw(a, b, c) * ccw(a, b, d) < 0 and ccw(c, d, a) * ccw(c, d, b) < 0
def crossings(P):
    S = segs(P); res = collections.Counter(); pairs = collections.Counter()
    for i in range(len(S)):
        for j in range(i + 1, len(S)):
            s, t = S[i], S[j]
            if s[1] == t[1] or s[2] == t[2]: continue
            # misma red (p.ej. estrella): no cuenta
            if cross(s, t): res[(s[0], t[0])] += 1
    return res, S
def lengths(P):
    L = collections.Counter()
    for s in segs(P): L[s[0]] += math.hypot(s[3][0] - s[4][0], s[3][1] - s[4][1])
    return L
# ---------------------------------------------------------------- geometria de placa
HOLES = [(4, 4), (96, 4), (4, 96), (96, 96)]
def outside(r):
    x0, y0, x1, y1 = r
    if x0 < 0.45 or y0 < 0.45 or x1 > 99.55 or y1 > 99.55: return True
    for cx, cy in [(5, 5), (95, 5), (5, 95), (95, 95)]:       # esquinas redondeadas R5
        px = min(max(cx, x0), x1) if False else None
    # esquina: la esquina del rectangulo mas cercana a la esquina de la placa
    for (qx, qy, sx, sy) in [(0, 0, 1, 1), (100, 0, -1, 1), (0, 100, 1, -1), (100, 100, -1, -1)]:
        cx, cy = qx + 5 * sx, qy + 5 * sy
        px = x0 if sx > 0 else x1; py = y0 if sy > 0 else y1
        if (px - qx) * sx < 5 and (py - qy) * sy < 5 and math.hypot(px - cx, py - cy) > 5 - 0.45: return True
    for hx, hy in HOLES:
        nx, ny = min(max(hx, x0), x1), min(max(hy, y0), y1)
        if math.hypot(nx - hx, ny - hy) < 4.6: return True
    return False
def overlaps(P, gap=0.15):
    L = []
    rs = {r: rect(f) for r, f in P.items()}
    names = list(P)
    for i in range(len(names)):
        a = rs[names[i]]
        for j in range(i + 1, len(names)):
            if P[names[i]]['g'] == P[names[j]]['g']: continue
            b = rs[names[j]]
            if a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap:
                L.append((names[i], names[j], P[names[i]]['g'], P[names[j]]['g']))
    return L
def density(P, N=4):
    q = [[0.0] * N for _ in range(N)]
    for r, f in P.items():
        if r in ('J101', 'J201', 'J701'): continue
        x0, y0, x1, y1 = rect(f)
        for i in range(N):
            for j in range(N):
                ox = max(0, min(x1, (i + 1) * 100 / N) - max(x0, i * 100 / N)); oy = max(0, min(y1, (j + 1) * 100 / N) - max(y0, j * 100 / N)); q[j][i] += ox * oy
    return [[v / (100 / N) ** 2 * 100 for v in row] for row in q]
COL = ['#e6194b', '#3cb44b', '#4363d8', '#f58231', '#911eb4', '#46f0f0', '#f032e6', '#bcf60c', '#008080', '#9a6324', '#800000', '#808000', '#000075', '#aaffc3', '#ffd8b1', '#808080', '#fabebe', '#e6beff', '#fffac8']
def draw(P, path, S=None, sc=9):
    im = Image.new('RGB', (100 * sc, 100 * sc), 'white'); d = ImageDraw.Draw(im)
    names = sorted(B)
    for r, f in P.items():
        x0, y0, x1, y1 = rect(f); c = COL[names.index(f['g']) % len(COL)]
        d.rectangle([x0 * sc, y0 * sc, x1 * sc, y1 * sc], outline=c, fill=c + '55' if False else None)
    for hx, hy in HOLES: d.ellipse([(hx - 1.6) * sc, (hy - 1.6) * sc, (hx + 1.6) * sc, (hy + 1.6) * sc], outline='black')
    BC = {'ADC1': '#d00', 'ADC2': '#0a0', 'DAC': '#00d', 'QSPI': '#a0a', 'LA': '#f80', 'I2C': '#088', 'USB': '#000'}
    for s in (S or []):
        d.line([s[3][0] * sc, s[3][1] * sc, s[4][0] * sc, s[4][1] * sc], fill=BC.get(s[0], '#888'), width=1)
    for b in B:
        xs = [rect(P[r]) for r in B[b]]
        x0, y0 = min(a[0] for a in xs), min(a[1] for a in xs); d.text((x0 * sc + 2, y0 * sc + 2), b, fill='black')
    d.rectangle([0, 0, 100 * sc - 1, 100 * sc - 1], outline='black')
    im.save(path)
def report(P, path=None):
    cr, S = crossings(P); ln = lengths(P)
    print('cruces:', dict(cr) or 0, '| longitud (mm) por bus:', {k: round(v) for k, v in ln.items()})
    ov = overlaps(P); print('solapes entre bloques:', len(ov), collections.Counter((a, b) for _, _, a, b in ov).most_common(12))
    out = [r for r, f in P.items() if outside(rect(f))]; print('fuera de limites:', len(out), out[:14])
    dn = density(P); print('densidad %/cuadrante (25x25):')
    for row in dn: print('  ' + ' '.join('%5.1f' % v for v in row))
    flat = [v for row in dn for v in row]; print('  min %.1f max %.1f desv %.1f' % (min(flat), max(flat), (sum((v - sum(flat) / 16) ** 2 for v in flat) / 16) ** .5))
    if path: draw(P, path, S)
if __name__ == '__main__':
    ns = {}; exec(open(sys.argv[1]).read(), ns); PLAN = ns['PLAN']
    P = place(PLAN); report(P, os.path.join(HERE, 'rigid.png'))
    json.dump({r: [round(f['x'], 3), round(f['y'], 3), f['rot']] for r, f in P.items()}, open(os.path.join(HERE, 'rigid_plan.json'), 'w'))

def seg_rect(a, b, r, m=0.45):
    """el segmento a-b atraviesa el rectangulo r (achicado m)?  Liang-Barsky"""
    x0, y0, x1, y1 = r[0] + m, r[1] + m, r[2] - m, r[3] - m
    if x1 <= x0 or y1 <= y0: return False
    dx, dy = b[0] - a[0], b[1] - a[1]; t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(p) < 1e-12:
            if q < 0: return False
        else:
            t = q / p
            if p < 0: t0 = max(t0, t)
            else: t1 = min(t1, t)
            if t0 > t1: return False
    return t1 - t0 > 1e-6
def through(P, S):
    """cuenta segmentos que atraviesan el cuerpo del integrado de cualquiera de sus extremos"""
    n = collections.Counter()
    for s in S:
        for ref in (s[1][0], s[2][0]):
            if ref[0] in 'UJ' and seg_rect(s[3], s[4], padbox(P, ref), 0.3): n[s[0]] += 1
    return n

def padbox(P, r):
    f = P[r]; pts = [(f['x'] + a, f['y'] + b) for v in f['pads'].values() for a, b in v]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
