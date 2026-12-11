"""Ubicacion de todos los footprints dentro del contorno (solo calcula; no toca la placa).

pack.py [W H]  ->  layout_ops.json  {ref: [x, y, rot]}, layout_preview.png
Entradas: cur_fps.json (ginfo.py) y el netlist.
- Filas analogicas CH1/CH2/W1 detras de sus BNC, explicitas.
- El resto: mains por posicion objetivo; pasivos junto al pad del vecino con el que comparten red.
- Piezas digitales no entran a la zona analogica.
"""
import sys, os, json, math, collections
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import place_board as pb

W = float(sys.argv[1]) if len(sys.argv) > 1 else 100.0
H = float(sys.argv[2]) if len(sys.argv) > 2 else 90.0
RES = 0.25
NX, NY = int(W / RES) + 1, int(H / RES) + 1
HERE = os.path.dirname(os.path.abspath(__file__))
cur = json.load(open(os.path.join(HERE, 'cur_fps.json')))
comps, pinnet = pb.load_netlist('C:/Users/jbplo/AppData/Local/Temp/inst_out/inst.net')
POWER = {'GND', '+3V3', '+3V3A', '+5V', '+5VA', '-5VA', 'DVDD', 'V+', 'VBUS', 'VIO', 'VREF'}

BY = 22.0                       # paso entre BNC
Y1 = 15.55
BNC = {'J101': (13.05, Y1), 'J201': (13.05, Y1 + BY), 'J701': (13.05, Y1 + 2 * BY)}
DX = 8.2                        # corrimiento de la cadena del canal por el DIP

# ---- giros finales (absolutos); lo no listado conserva el actual
NEWROT = {'J501': 90, 'J702': 90}

def rotcb(cb, d):
    d %= 360
    x0, y0, x1, y1 = cb
    if d == 0: return [x0, y0, x1, y1]
    if d == 90: return [y0, -x1, y1, -x0]
    if d == 180: return [-x1, -y1, -x0, -y0]
    return [-y1, x0, -y0, x1]

def rotpt(p, d):
    d %= 360
    x, y = p
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[d]

def fprot(r):
    return NEWROT.get(r, cur[r]['rot'])

def rcb(r):
    d = int(round(fprot(r) - cur[r]['rot']))
    return rotcb(cur[r]['cb'], d)

def rpads(r, num):
    d = int(round(fprot(r) - cur[r]['rot']))
    return [rotpt(p, d) for p in cur[r]['pads'].get(num, [])]

plan = {}
occ = np.zeros((NY, NX), dtype=np.int32)
keep = np.zeros((NY, NX), dtype=np.int32)   # zona analogica (prohibida a lo digital)
GAP = 0.15

def idx(v): return int(round(v / RES))

def mark(arr, x0, y0, x1, y1):
    a, b = max(idx(x0), 0), max(idx(y0), 0)
    c, d = min(idx(x1), NX), min(idx(y1), NY)
    if c > a and d > b:
        arr[b:d, a:c] += 1

def put(r, x, y, rot=None):
    if rot is not None: NEWROT[r] = rot
    plan[r] = (round(x, 3), round(y, 3), fprot(r))
    cb = rcb(r)
    mark(occ, x + cb[0], y + cb[1], x + cb[2], y + cb[3])

def sat(a):
    s = np.zeros((a.shape[0] + 1, a.shape[1] + 1), dtype=np.int64)
    s[1:, 1:] = a.astype(np.int64).cumsum(0).cumsum(1)
    return s

def boxsum(S, x0, y0, x1, y1, gx, gy):
    """suma de a en el rectangulo [x0,x1]x[y0,y1] desplazado a cada candidato (arrays gx, gy en mm)."""
    ax = np.clip(np.round((gx + x0 - GAP) / RES).astype(int), 0, NX)
    bx = np.clip(np.round((gx + x1 + GAP) / RES).astype(int), 0, NX)
    ay = np.clip(np.round((gy + y0 - GAP) / RES).astype(int), 0, NY)
    by = np.clip(np.round((gy + y1 + GAP) / RES).astype(int), 0, NY)
    return S[by, bx] - S[ay, bx] - S[by, ax] + S[ay, ax]

GX, GY = np.meshgrid(np.arange(0, W + 1e-9, RES), np.arange(0, H + 1e-9, RES))
GXf, GYf = GX.ravel(), GY.ravel()
EDGE = 0.45

def place_near(r, tx, ty, digital=True, ref_pad=None, maxr=200.0):
    cb = rcb(r)
    S = sat(occ)
    ok = boxsum(S, cb[0], cb[1], cb[2], cb[3], GXf, GYf) == 0
    ok &= (GXf + cb[0] >= EDGE) & (GXf + cb[2] <= W - EDGE) & (GYf + cb[1] >= EDGE) & (GYf + cb[3] <= H - EDGE)
    if digital:
        ok &= boxsum(sat(keep), cb[0], cb[1], cb[2], cb[3], GXf, GYf) == 0
    if not ok.any():
        return False
    if ref_pad is not None:
        px, py = ref_pad
        d = np.hypot(GXf + px - tx, GYf + py - ty)
    else:
        d = np.hypot(GXf - tx, GYf - ty)
    d = np.where(ok, d, 1e9)
    i = int(np.argmin(d))
    if d[i] > maxr:
        return False
    put(r, GXf[i], GYf[i])
    return True

# ============================================================ filas analogicas
def isch1(r):
    if len(r) != 4 or not r[1:].isdigit(): return False
    n = int(r[1:])
    return (r[0] in 'CR' and 101 <= n <= 114) or (r[0] == 'U' and 101 <= n <= 103) or r == 'D101'
CH1 = [r for r in cur if isch1(r)]
SWX = 28.0
for r in CH1:
    if r == 'C101':
        x, y = SWX, 12.7
    else:
        x, y = cur[r]['x'] + DX, cur[r]['y']
    put(r, x, y)
put('SW101', SWX, 16.185)
put('J101', *BNC['J101'])
# CH2 = CH1 desplazado BY (misma ref + 100)
for r in CH1 + ['SW101']:
    r2 = 'SW201' if r == 'SW101' else r[0] + str(int(r[1:]) + 100)
    x, y, rot = plan[r]
    NEWROT[r2] = NEWROT.get(r, cur[r]['rot'])
    put(r2, x, y + BY, NEWROT[r2])
put('J201', *BNC['J201'])
put('J701', *BNC['J701'])

# zona analogica: filas y fila W1 (solo hasta x=56)
mark(keep, 0, 0, 80.5, 2 * BY + Y1 - 11 + 0.0)      # CH1 y CH2 (y < 48.5)
mark(keep, 0, 2 * BY + Y1 - 11, 57.0, 2 * BY + Y1 + 11)  # W1

# ============================================================ mains por objetivo
MAIN_T = collections.OrderedDict([
    # (ref: (x, y, digital?))
    ('U601', (90.5, 12.5, False)), ('U602', (90.5, 37.5, False)), ('U603', (85.0, 25.0, False)),
    ('U604', (90.5, 52.0, False)), ('U605', (90.5, 59.5, False)),
    ('U702', (37.0, 59.5, False)), ('D701', (21.0, 57.5, False)), ('R709', (26.0, 59.5, False)),
    ('J702', (27.5, 48.5, False)),
    ('J501', (3.8, 86.6, True)),
    ('U501', (7.0, 79.6, True)), ('U502', (14.5, 79.6, True)), ('U503', (22.0, 79.6, True)), ('U504', (29.5, 79.6, True)),
    ('U505', (37.0, 85.0, True)),
    ('U506', (12.0, 73.0, True)), ('U507', (28.0, 73.0, True)), ('JP501', (45.0, 82.5, True)),
    ('U301', (75.0, 68.0, True)),
    ('U701', (63.0, 58.5, True)), ('U305', (62.0, 70.0, True)),
    ('J301', (95.4, 80.0, True)),
    ('SW301', (95.0, 62.0, True)), ('SW302', (95.0, 68.5, True)), ('J302', (88.0, 62.0, True)),
    ('U401', (60.0, 83.0, True)), ('U402', (70.0, 83.0, True)), ('U403', (80.0, 83.0, True)), ('U404', (50.0, 83.0, True)),
    ('U405', (88.0, 84.0, True)),
])
NEWROT.update({'J301': 90})

mains = list(MAIN_T)
for r in mains:
    tx, ty, dig = MAIN_T[r]
    if r in plan and plan[r] is not None: continue
    if not place_near(r, tx, ty, digital=dig):
        print('SIN LUGAR (main)', r)

# ---- grafo de conexion (sin potencias ni redes grandes)
netpins = collections.defaultdict(list)
for (r, p), n in pinnet.items():
    netpins[n].append((r, p))
def sig(n): return n not in POWER and len(netpins[n]) <= 8

pn = collections.defaultdict(list)
for (r, p), n in pinnet.items():
    pn[r].append((p, n))

placed = set(k for k, v in plan.items() if v is not None)
rest = [r for r in cur if r not in placed]
unplaced_fail = []
DIGITAL_G = {'LA', 'MCU', 'SWD', 'USB', 'EXP', 'PWR'}
def is_dig(r):
    g = cur[r]['g']
    if r in ('R601', 'R602', 'R603', 'C625', 'C626'): return False
    if r in ('C701', 'C702', 'R702', 'R703', 'R704'): return True
    return g in DIGITAL_G or g in ('GEN',) and r not in ('R705', 'R706', 'R707', 'R708', 'C707', 'C708', 'C709', 'C710')

def abspad(r, p):
    x, y, rot = plan[r]
    return [(x + a, y + b) for a, b in rpads(r, p)]

progress = True
while rest and progress:
    progress = False
    # pasivos con vecino por red de senal ya ubicado, o por potencia
    cand = []
    for r in rest:
        best = None
        for (p, n) in pn[r]:
            if sig(n):
                for (r2, p2) in netpins[n]:
                    if r2 in plan and plan[r2] is not None and r2 != r:
                        pri = 0 if r2 in mains else 1
                        best = best or (pri, r2, p2, p)
                        if best[0] > pri: best = (pri, r2, p2, p)
        if best:
            cand.append((best[0], r, best))
    if not cand:
        # solo potencia: anclar al main/vecino del mismo grupo con pad en esa red, el mas cercano en el esquematico original
        for r in rest:
            g = cur[r]['g']
            best = None
            for (p, n) in pn[r]:
                if n in POWER and n != 'GND':
                    for (r2, p2) in netpins[n]:
                        if r2 in plan and plan[r2] is not None and cur[r2]['g'] == g and r2[0] in 'UJ':
                            dd = math.hypot(cur[r2]['x'] - cur[r]['x'], cur[r2]['y'] - cur[r]['y'])
                            if best is None or dd < best[0]:
                                best = (dd, r2, p2, p)
            if best:
                cand.append((2, r, (2, best[1], best[2], best[3])))
        if not cand:
            # sin vecino: anclar a la pieza ya ubicada mas cercana (posicion original) del mismo grupo
            for r in rest:
                g = cur[r]['g']
                best = None
                for r2, v in plan.items():
                    if v is None or r2 == r or cur[r2]['g'] != g: continue
                    dd = math.hypot(cur[r2]['x'] - cur[r]['x'], cur[r2]['y'] - cur[r]['y'])
                    if best is None or dd < best[0]: best = (dd, r2)
                if best:
                    cand.append((3, r, (3, best[1], None, None)))
        if not cand:
            break
    cand.sort(key=lambda t: (t[0], t[1]))
    pri, r, (_, r2, p2, p) = cand[0]
    tpos = abspad(r2, p2)[0] if p2 and abspad(r2, p2) else (plan[r2][0], plan[r2][1])
    mp = rpads(r, p) if p else []
    rp = mp[0] if mp else None
    if place_near(r, tpos[0], tpos[1], digital=is_dig(r), ref_pad=rp):
        rest.remove(r); progress = True
    else:
        rest.remove(r); unplaced_fail.append(r); progress = True

for r in rest:
    unplaced_fail.append(r)

print('sin lugar:', unplaced_fail)
# estacionar lo que no entro, fuera del contorno, a la derecha
px, py = W + 8, 0.0
for r in unplaced_fail:
    cb = rcb(r)
    if py + cb[3] - cb[1] > 90:
        px += 12; py = 0
    plan[r] = (round(px - cb[0], 3), round(py - cb[1], 3), fprot(r))
    py += cb[3] - cb[1] + 1
json.dump({r: list(v) for r, v in plan.items()}, open(os.path.join(HERE, 'layout_ops.json'), 'w'))

# ---- vista previa
from PIL import Image, ImageDraw
S_ = 9
img = Image.new('RGB', (int((W + 30) * S_), int(H * S_ + 20)), 'white')
dr = ImageDraw.Draw(img)
dr.rectangle([0, 0, W * S_, H * S_], outline='black')
colors = {'CH1': (200, 60, 60), 'CH2': (200, 60, 60), 'ADC': (0, 140, 0), 'TRG': (0, 140, 0), 'GEN': (200, 120, 0), 'LA': (0, 90, 200),
          'MCU': (90, 90, 200), 'PWR': (160, 40, 160), 'USB': (0, 150, 150), 'SWD': (120, 120, 120), 'EXP': (150, 100, 0), '?': (200, 60, 60)}
for r, (x, y, rot) in plan.items():
    cb = rcb(r)
    col = colors.get(cur[r]['g'], (0, 0, 0))
    dr.rectangle([(x + cb[0]) * S_, (y + cb[1]) * S_, (x + cb[2]) * S_, (y + cb[3]) * S_], outline=col)
    if (cb[2] - cb[0]) > 3 or r[0] in 'UJY':
        dr.text(((x + cb[0]) * S_ + 1, (y + cb[1]) * S_ + 1), r, fill=col)
img.save(os.path.join(HERE, 'layout_preview.png'))
print('placed', len(plan), 'of', len(cur))
