"""Ubicacion por bloques funcionales (solo calcula; no toca la placa).

blocklay.py  ->  layout_blocks.json {ref: [x, y, rot]}, blocks.json {bloque: [refs]}, layout_blocks.png
Entradas: cur_fps.json (ginfo.py) y el netlist.

Cada bloque tiene un rectangulo (region) dentro de la placa de 100 x 90 mm con esquinas de 5 mm y cuatro
agujeros M3. Dentro de su region, los circuitos integrados van en posiciones fijas o junto a lo que conectan, y los
pasivos se ubican junto al pad del integrado con el que comparten red, con el giro que deja el pad de esa red del
lado del pin (los desacoples: el pad de masa del lado opuesto). Las regiones de bloques distintos no se tocan
(2 mm de margen), asi que cada bloque se puede mover entero.
"""
import sys, os, json, math, collections, re
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import place_board as pb

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 100.0, 100.0
RES = 0.25
NX, NY = int(W / RES) + 1, int(H / RES) + 1
EDGE = 0.45          # courtyard a borde de placa
GAP = 0.15           # entre courtyards (global; cada bloque lo cambia con GAP_BLOCK)
GAP_BLOCK = {'MCU': 0.45, 'PWR': 0.5, 'LA': 0.8}
CUR_GAP = [GAP]
CORNER = 5.0         # radio de las esquinas
HOLES = [(4.0, 4.0), (96.0, 4.0), (4.0, 96.0), (96.0, 96.0)]
HOLE_R = 4.6         # 1,6 (agujero) + 3 mm libres

cur = json.load(open(os.path.join(HERE, 'cur_fps.json')))
NETLIST = os.environ.get('NETLIST', 'C:/Users/jbplo/AppData/Local/Temp/inst_out/inst.net')
comps, pinnet = pb.load_netlist(NETLIST)
POWER = {'GND', '+3V3', '+3V3A', '+5V', '+5VA', '-5VA', 'DVDD', 'V+', 'VBUS', 'VIO', 'VREF'}
netpins = collections.defaultdict(list)
for (r, p), n in pinnet.items():
    netpins[n].append((r, p))
pn = collections.defaultdict(list)
for (r, p), n in pinnet.items():
    pn[r].append((p, n))

# ------------------------------------------------------------------ geometria
def rotcb(cb, d):
    d %= 360
    x0, y0, x1, y1 = cb
    return {0: [x0, y0, x1, y1], 90: [y0, -x1, y1, -x0], 180: [-x1, -y1, -x0, -y0], 270: [-y1, x0, -y0, x1]}[d]

def rotpt(p, d):
    d %= 360
    x, y = p
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[d]

ROT = {r: v['rot'] for r, v in cur.items()}        # giro final de cada pieza
plan = {}                                           # ref -> (x, y, rot)

def rcb(r, rot=None):
    rot = ROT[r] if rot is None else rot
    return rotcb(cur[r]['cb'], int(round(rot - cur[r]['rot'])))

def rpads(r, num, rot=None):
    rot = ROT[r] if rot is None else rot
    return [rotpt(p, int(round(rot - cur[r]['rot']))) for p in cur[r]['pads'].get(num, [])]

def abspad(r, num):
    x, y, rot = plan[r]
    return [(x + a, y + b) for a, b in rpads(r, num, rot)]

# ------------------------------------------------------------------ mascara
occ = np.zeros((NY, NX), dtype=np.int32)
GX, GY = np.meshgrid(np.arange(0, W + 1e-9, RES), np.arange(0, H + 1e-9, RES))
GXf, GYf = GX.ravel(), GY.ravel()

def idx(v): return int(round(v / RES))

def mark(arr, x0, y0, x1, y1, v=1):
    a, b, c, d = max(idx(x0), 0), max(idx(y0), 0), min(idx(x1), NX), min(idx(y1), NY)
    if c > a and d > b:
        arr[b:d, a:c] += v

# fuera de la placa (esquinas redondeadas) y agujeros
for j in range(NY):
    for i in range(NX):
        x, y = i * RES, j * RES
        out = x < EDGE or x > W - EDGE or y < EDGE or y > H - EDGE
        for cx, cy in ((CORNER, CORNER), (W - CORNER, CORNER), (CORNER, H - CORNER), (W - CORNER, H - CORNER)):
            if ((x < CORNER and cx == CORNER) or (x > W - CORNER and cx == W - CORNER)) and \
               ((y < CORNER and cy == CORNER) or (y > H - CORNER and cy == H - CORNER)):
                if math.hypot(x - cx, y - cy) > CORNER - EDGE: out = True
        for hx, hy in HOLES:
            if math.hypot(x - hx, y - hy) < HOLE_R: out = True
        if out: occ[j, i] = 1

def sat(a):
    s = np.zeros((a.shape[0] + 1, a.shape[1] + 1), dtype=np.int64)
    s[1:, 1:] = a.astype(np.int64).cumsum(0).cumsum(1)
    return s

def boxsum(S, x0, y0, x1, y1, gx, gy, gap=GAP):
    ax = np.clip(np.round((gx + x0 - gap) / RES).astype(int), 0, NX)
    bx = np.clip(np.round((gx + x1 + gap) / RES).astype(int), 0, NX)
    ay = np.clip(np.round((gy + y0 - gap) / RES).astype(int), 0, NY)
    by = np.clip(np.round((gy + y1 + gap) / RES).astype(int), 0, NY)
    return S[by, bx] - S[ay, bx] - S[by, ax] + S[ay, ax]

def put(r, x, y, rot=None):
    if rot is not None: ROT[r] = rot % 360 if rot >= 0 else rot
    plan[r] = (round(x, 3), round(y, 3), ROT[r])
    cb = rcb(r)
    mark(occ, x + cb[0], y + cb[1], x + cb[2], y + cb[3])

# ------------------------------------------------------------------ bloques
REGION = collections.OrderedDict()   # bloque -> (x0, y0, x1, y1)
MEMBERS = collections.OrderedDict()

def build_members():
    g = collections.defaultdict(list)
    for r, v in cur.items():
        if r[0] == 'H' and r[1:].isdigit(): continue
        g[v['g']].append(r)
    m = collections.OrderedDict()
    m['CH1'] = [r for r in g['CH1']] + ['SW101', 'C111', 'R113', 'R114']
    m['CH2'] = [r for r in g['CH2']] + ['SW201', 'C211', 'R213', 'R214']
    # ADC1 / ADC2: los que comparten una red propia con U601 / U602; el resto, por cercania en la placa actual
    adc = [r for r in g['ADC']]
    a1, a2 = [], []
    own = {'U601': a1, 'U602': a2}
    for r in adc:
        if r in own: own[r].append(r); continue
        tag = None
        for (p, n) in pn[r]:
            for (r2, p2) in netpins[n]:
                if r2 in own and n not in POWER and len(netpins[n]) <= 6: tag = r2
        if tag: own[tag].append(r)
    left = [r for r in adc if r not in a1 and r not in a2]
    for r in left:
        d1 = abs(cur[r]['y'] - cur['U601']['y']); d2 = abs(cur[r]['y'] - cur['U602']['y'])
        (a1 if d1 <= d2 else a2).append(r)
    m['ADC1'], m['ADC2'] = a1, a2
    m['TRG'] = g['TRG']
    m['GEN'] = g['GEN']
    m['MCU'] = g['MCU'] + g['SWD']
    m['EXP'] = g['EXP']
    m['USB'] = g['USB'] + ['F401', 'FB401']
    m['PWR'] = [r for r in g['PWR'] if r not in ('F401', 'FB401')]
    m['LA'] = g['LA'] + ['J502', 'J503', 'D501', 'D502', 'R506', 'R507']
    return m

MEMBERS = build_members()
BLOCK_OF = {r: b for b, rs in MEMBERS.items() for r in rs}

# rectangulos (x0, y0, x1, y1). Ver DISENO.md
REGION['CH1'] = (15.5, 6.5, 81.0, 25.5)
REGION['CH2'] = (15.5, 26.0, 81.0, 45.0)
REGION['ADC1'] = (83.0, 9.5, 99.5, 26.0)
REGION['ADC2'] = (83.0, 27.0, 99.5, 43.5)
REGION['TRG'] = (83.0, 46.5, 99.5, 56.0)
REGION['EXP'] = (83.0, 58.0, 99.5, 67.5)
REGION['USB'] = (83.0, 69.5, 100.0, 80.5)
REGION['GEN'] = (15.5, 45.0, 45.0, 62.7)
REGION['MCU'] = (48.0, 48.0, 81.0, 74.0)
REGION['PWR'] = (48.0, 76.5, 81.0, 99.5)
REGION['LA'] = (7.0, 66.5, 46.0, 99.5)

# bloques que se conservan tal cual estan en la placa, solo desplazados (dx, dy) para juntar los BNC (pitch 19,5 mm)
KEEP = {'CH1': (0, 0), 'CH2': (0, 0), 'GEN': (0, 0), 'ADC1': (0, 0), 'ADC2': (0, 0), 'TRG': (0, 0), 'EXP': (0, 0), 'USB': (0, 0), 'MCU': (0, 0), 'PWR': (0, 0)}   # (ya aplicados; MCU y PWR ya reubicados y aflojados: CH2 -2,5; GEN -5; ADC2 -1 mm)
FIXED = {}
for b_, (dx, dy) in KEEP.items():
    for r in MEMBERS[b_]:
        FIXED[r] = (cur[r]['x'] + dx, cur[r]['y'] + dy, cur[r]['rot'])
FIXED['U301'] = (66.0, 60.5, 0)
# conectores del analizador sobre el borde inferior: (giro, x minimo del courtyard); y maximo del courtyard = 89.55
FIXBB = collections.OrderedDict([('J501', (90, 11.0)), ('J502', (90, None))])
STRIP_YMAX = 97.0        # courtyard inferior de las tiras (2,5 mm del borde: aire para enchufar)
STRIP_GAP = 4.0          # entre tiras
LABEL_BAND = 1.5         # franja libre sobre las tiras para los numeros de pin
# piezas que solo se colocan junto a sus vecinos de red ("auto") con rotacion fija opcional
AUTO_ROT = {}

def place_near(r, tx, ty, region, ref_pad=None, rots=None, other_pad=None, ic_c=None, maxr=60.0, outward=0.0):
    """mejor lugar libre para r en region, cerca del punto (tx, ty). ref_pad: pad de r que debe quedar junto al objetivo.
    rots: giros a probar. other_pad: el otro pad (para preferir que quede lejos de ic_c)."""
    S = sat(occ)
    rots = rots or [ROT[r]]
    best = None
    x0, y0, x1, y1 = region
    for rot in rots:
        cb = rcb(r, rot)
        ok = boxsum(S, cb[0], cb[1], cb[2], cb[3], GXf, GYf, gap=CUR_GAP[0]) == 0
        ok &= (GXf + cb[0] >= x0) & (GXf + cb[2] <= x1) & (GYf + cb[1] >= y0) & (GYf + cb[3] <= y1)
        if not ok.any(): continue
        if ref_pad is not None:
            pp = rotpt(ref_pad, int(round(rot - cur[r]['rot'])))
            d = np.hypot(GXf + pp[0] - tx, GYf + pp[1] - ty)
            if outward and ic_c is not None and other_pad is not None:
                op = rotpt(other_pad, int(round(rot - cur[r]['rot'])))
                dm = np.hypot(GXf + pp[0] - ic_c[0], GYf + pp[1] - ic_c[1])
                do = np.hypot(GXf + op[0] - ic_c[0], GYf + op[1] - ic_c[1])
                d = d + outward * np.maximum(0.0, dm - do)
            d = d + 0.05 * np.hypot(GXf - tx, GYf - ty)
        else:
            d = np.hypot(GXf - tx, GYf - ty)
        d = np.where(ok, d, 1e9)
        i = int(np.argmin(d))
        if d[i] < 1e8 and (best is None or d[i] < best[0]):
            best = (d[i], GXf[i], GYf[i], rot)
    if best is None or best[0] > maxr * 3:
        return False
    put(r, best[1], best[2], best[3])
    return True

def cap_value(r):
    v = comps[r]['value']
    m = re.match(r'([\d.,]+)\s*([pnuµmkM]?)', v.replace(',', '.'))
    if not m: return 1e9
    mult = {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'µ': 1e-6, 'm': 1e-3, 'k': 1e3, 'M': 1e6, '': 1}[m.group(2)]
    try: return float(m.group(1)) * mult
    except ValueError: return 1e9

def two_pad(r):
    nums = [p for p in cur[r]['pads'] if p != '']
    return len(nums) == 2 and r[0] in 'CRLDF' and not r.startswith('RN')

def is_decoupler(r):
    return r[0] == 'C' and any(n == 'GND' for p, n in pn[r]) and any(n in POWER and n != 'GND' for p, n in pn[r])

def run():
    # 0) fijos
    for r, (x, y, rot) in FIXED.items():
        put(r, x, y, rot)
    cb = rcb('J503', 0); put('J503', 10.5 - cb[0], 74.0 - cb[1], 0)
    mark(occ, 5.0, 72.0, 10.5, 87.0)                      # rotulos de J503 a su izquierda
    xmin = None; x_first = None
    for r, (rot, x0) in FIXBB.items():
        cb = rcb(r, rot)
        xmin = x0 if x0 is not None else xmin
        x_first = xmin if x_first is None else x_first
        put(r, xmin - cb[0], STRIP_YMAX - cb[3], rot)
        mark(occ, xmin, STRIP_YMAX + cb[1] - LABEL_BAND, xmin + (cb[2] - cb[0]), STRIP_YMAX + cb[1])   # franja de rotulos
        xmin = xmin + (cb[2] - cb[0]) + STRIP_GAP
    # BNC y agujeros ya considerados; el resto, por bloque
    unplaced = []
    for b, members in MEMBERS.items():
        if b in KEEP: continue
        reg = REGION[b]
        CUR_GAP[0] = GAP_BLOCK.get(b, GAP)
        rest = [r for r in members if r not in plan]
        # ICs y conectores "auto": junto a sus vecinos de red ya ubicados o por posicion actual
        ics = [r for r in rest if (r[0] in 'UJYSQL' and r not in plan) or r.startswith('RN')]
        # primero los que tienen vecino ubicado por red de senal; luego los demas por posicion relativa al centro de region
        progress = True
        todo = list(ics)
        while todo and progress:
            progress = False
            for r in list(todo):
                nb = []
                for p, n in pn[r]:
                    if n in POWER or len(netpins[n]) > 8: continue
                    for r2, p2 in netpins[n]:
                        if r2 != r and r2 in plan and BLOCK_OF.get(r2) == b:
                            nb.extend(abspad(r2, p2))
                if nb:
                    tx = sum(a for a, _ in nb) / len(nb); ty = sum(c for _, c in nb) / len(nb)
                elif HINT.get(r):
                    tx, ty = HINT[r]
                else:
                    continue
                rots = [ROT[r]]
                if place_near(r, tx, ty, reg, rots=rots):
                    todo.remove(r); progress = True
        for r in todo:   # sin vecino: centro de region
            cx, cy = (reg[0] + reg[2]) / 2, (reg[1] + reg[3]) / 2
            if not place_near(r, cx, cy, reg): unplaced.append(r)
        # pasivos
        pas = [r for r in members if r not in plan]
        used = collections.Counter()
        guard = 0
        while pas and guard < 5000:
            guard += 1
            cand = []
            for r in pas:
                best = None
                # anclaje por red de senal con vecino ubicado
                for p, n in pn[r]:
                    if n in POWER or len(netpins[n]) > 8: continue
                    for r2, p2 in netpins[n]:
                        if r2 != r and r2 in plan:
                            pri = (0 if r2[0] in 'UJYSQ' else 1)
                            if best is None or pri < best[0]:
                                best = (pri, r2, p2, p, n)
                if best:
                    cand.append((best[0], 0, r, best)); continue
                # decoupler / pasivo de potencia: pin libre de IC del bloque en esa red
                for p, n in pn[r]:
                    if n in POWER and n != 'GND':
                        pins = [(r2, p2) for r2, p2 in netpins[n] if r2 != r and r2 in plan and BLOCK_OF.get(r2) == b and r2[0] in 'UJYSQ' and not r2.startswith('RN')]
                        if pins:
                            pins.sort(key=lambda t: (used[t], math.hypot(cur[t[0]]['x'] - cur[r]['x'], cur[t[0]]['y'] - cur[r]['y'])))
                            r2, p2 = pins[0]
                            cand.append((2, cap_value(r), r, (2, r2, p2, p, n))); break
            if not cand:
                break
            cand.sort(key=lambda t: (t[0], t[1], t[2]))
            _, _, r, (pri, r2, p2, p, n) = cand[0]
            used[(r2, p2)] += 1
            ap = abspad(r2, p2)
            tgt = min(ap, key=lambda q: math.hypot(q[0] - plan[r][0] if r in plan else 0, 0)) if ap else (plan[r2][0], plan[r2][1])
            other = [q for q in cur[r]['pads'] if q != p]
            rots = [0, 90, 180, 270] if two_pad(r) else [ROT[r]]
            ic_c = (plan[r2][0], plan[r2][1])
            ok = place_near(r, tgt[0], tgt[1], reg, ref_pad=cur[r]['pads'][p][0], rots=rots,
                            other_pad=cur[r]['pads'][other[0]][0] if other else None, ic_c=ic_c, outward=0.4)
            pas.remove(r)
            if not ok: unplaced.append(r)
        for r in pas:    # sin ancla: junto al centro de masa de lo ubicado del bloque
            pts = [(plan[q][0], plan[q][1]) for q in members if q in plan]
            cx = sum(a for a, _ in pts) / len(pts); cy = sum(c for _, c in pts) / len(pts)
            rots = [0, 90, 180, 270] if two_pad(r) else [ROT[r]]
            if not place_near(r, cx, cy, reg, rots=rots): unplaced.append(r)
    return unplaced

HINT = {'U506': (20.0, 80.0), 'U507': (36.0, 80.0), 'SW301': (52.0, 55.0), 'JP501': (43.0, 84.0)}   # ref -> (x, y) objetivo para integrados sin vecino de red ubicado

if __name__ == '__main__':
    exec(open(os.path.join(HERE, 'blocklay_hints.py')).read()) if os.path.exists(os.path.join(HERE, 'blocklay_hints.py')) else None
    un = run()
    print('sin lugar:', un)
    # piezas no ubicadas: afuera para que se vean
    px, py = W + 8, 0.0
    for r in un:
        cb = rcb(r)
        if py + cb[3] - cb[1] > H: px += 12; py = 0
        plan[r] = (round(px - cb[0], 3), round(py - cb[1], 3), ROT[r]); py += cb[3] - cb[1] + 1
    json.dump({r: list(v) for r, v in plan.items()}, open(os.path.join(HERE, 'layout_blocks.json'), 'w'))
    json.dump(MEMBERS, open(os.path.join(HERE, 'blocks.json'), 'w'))
    # resumen por bloque
    for b, rs in MEMBERS.items():
        xs = [(plan[r][0] + rcb(r)[0], plan[r][1] + rcb(r)[1], plan[r][0] + rcb(r)[2], plan[r][1] + rcb(r)[3]) for r in rs if r in plan and plan[r][0] < W + 1]
        if not xs: continue
        print(b, len(rs), 'bbox x %.1f-%.1f y %.1f-%.1f' % (min(a for a, _, _, _ in xs), max(c for _, _, c, _ in xs), min(b_ for _, b_, _, _ in xs), max(d for _, _, _, d in xs)), 'region', REGION[b])
    from PIL import Image, ImageDraw
    S_ = 10
    img = Image.new('RGB', (int((W + 30) * S_), int(H * S_ + 20)), 'white')
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, W * S_, H * S_], outline='black')
    for hx, hy in HOLES:
        dr.ellipse([(hx - HOLE_R) * S_, (hy - HOLE_R) * S_, (hx + HOLE_R) * S_, (hy + HOLE_R) * S_], outline=(200, 200, 200))
    cols = {'CH1': (200, 60, 60), 'CH2': (200, 60, 60), 'ADC1': (0, 140, 0), 'ADC2': (0, 140, 0), 'TRG': (0, 170, 100), 'GEN': (200, 120, 0),
            'LA': (0, 90, 200), 'MCU': (90, 90, 200), 'PWR': (160, 40, 160), 'USB': (0, 150, 150), 'EXP': (150, 100, 0)}
    for b, rg in REGION.items():
        dr.rectangle([rg[0] * S_, rg[1] * S_, rg[2] * S_, rg[3] * S_], outline=cols.get(b, (0,0,0)), width=1)
        dr.text((rg[0] * S_ + 3, rg[1] * S_ + 2), b, fill=cols.get(b, (0,0,0)))
    for r, (x, y, rot) in plan.items():
        cb = rcb(r)
        col = cols.get(BLOCK_OF.get(r), (0, 0, 0))
        dr.rectangle([(x + cb[0]) * S_, (y + cb[1]) * S_, (x + cb[2]) * S_, (y + cb[3]) * S_], outline=col)
        if (cb[2] - cb[0]) > 3.4 or r[0] in 'UJYS':
            dr.text(((x + cb[0]) * S_ + 1, (y + cb[1]) * S_ + 1), r, fill=col)
    img.save(os.path.join(HERE, 'layout_blocks.png'))
    print('colocados', len(plan), 'de', len(cur))
