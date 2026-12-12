"""Recocido simulado sobre bloques rigidos: sa_layout.py <semilla.py> [iter] [seed] -> sa_plan.py + sa.png"""
import sys, os, json, math, random, collections, time
import numpy as np
import rigid as R
cur = R.cur
refs = list(cur); ridx = {r: i for i, r in enumerate(refs)}
blocks = sorted(R.B); FREE = [b for b in blocks if b not in R.FIXED]
bparts = {b: [ridx[r] for r in R.B[b]] for b in blocks}
# --- arrays por pieza en el marco del ancla (rot 0 del bloque)
anc = {b: cur[R.ANCHOR[b]] for b in blocks}
REL = np.zeros((len(refs), 2)); CB = np.zeros((len(refs), 4)); GB = np.zeros(len(refs), dtype=int)
for r in refs:
    i = ridx[r]; b = R.BLK[r]; a = anc[b]
    REL[i] = (cur[r]['x'] - a['x'], cur[r]['y'] - a['y']); CB[i] = cur[r]['cb']; GB[i] = blocks.index(b)
def rotarr(v, k):   # v (n,2)
    k %= 4
    x, y = v[:, 0], v[:, 1]
    return [np.c_[x, y], np.c_[y, -x], np.c_[-x, -y], np.c_[-y, x]][k]
def rotcbarr(cb, k):
    k %= 4; x0, y0, x1, y1 = cb[:, 0], cb[:, 1], cb[:, 2], cb[:, 3]
    return [np.c_[x0, y0, x1, y1], np.c_[y0, -x1, y1, -x0], np.c_[-x1, -y1, -x0, -y0], np.c_[-y1, x0, -y0, x1]][k]
# --- segmentos de bus (pares de pads); cada pad: (ref, pad) -> offset relativo al ancla del bloque
def pad_rel(ref, num):
    f = cur[ref]; a = anc[R.BLK[ref]]
    p = f['pads'][num][0]; return np.array([f['x'] - a['x'] + p[0], f['y'] - a['y'] + p[1]])
SEGS = []   # (bus, refA, padA, refB, padB)
for bn, lst in R.BUS.items():
    for a, b in lst:
        if R.BLK[a[0]] == R.BLK[b[0]]: continue
        SEGS.append((bn, a, b))
SA_ = np.array([ridx[s[1][0]] for s in SEGS]); SB_ = np.array([ridx[s[2][0]] for s in SEGS])
RA = np.array([pad_rel(*s[1]) for s in SEGS]); RB = np.array([pad_rel(*s[2]) for s in SEGS])
BUSN = [s[0] for s in SEGS]; BUSI = np.array([list(R.BUS).index(n) for n in BUSN])
# cuerpos de integrados (caja de centros de pad) por pieza
PADBOX = np.zeros((len(refs), 4)); ISIC = np.zeros(len(refs), dtype=bool)
for r in refs:
    i = ridx[r]; f = cur[r]; pts = np.array([p for v in f['pads'].values() for p in v])
    PADBOX[i] = (pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()); ISIC[i] = r[0] in 'UJ' and len(pts) > 3
def state_arrays(PL):
    pos = np.zeros((len(refs), 2)); cb = np.zeros((len(refs), 4)); k_of = np.zeros(len(refs), dtype=int)
    for bi, b in enumerate(blocks):
        idx = bparts[b]; k, ax, ay = PL[b]
        pos[idx] = rotarr(REL[idx], k) + (ax, ay); cb[idx] = rotcbarr(CB[idx], k) + np.tile(pos[idx], 2); k_of[idx] = k
    return pos, cb, k_of
def segpoints(PL, pos, k_of):
    A = np.zeros((len(SEGS), 2)); Bp = np.zeros((len(SEGS), 2))
    for kk in range(4):
        m = k_of[SA_] == kk
        if m.any(): A[m] = pos[SA_[m]] + rotarr(RA[m] - REL[SA_[m]], kk)
        m = k_of[SB_] == kk
        if m.any(): Bp[m] = pos[SB_[m]] + rotarr(RB[m] - REL[SB_[m]], kk)
    return A, Bp
def ccw(a, b, c): return (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])
def cross_count(A, Bp, keep):
    n = len(A)
    a = A[:, None, :]; b = Bp[:, None, :]; c = A[None, :, :]; d = Bp[None, :, :]
    x = (ccw(a, b, c) * ccw(a, b, d) < -1e-9) & (ccw(c, d, a) * ccw(c, d, b) < -1e-9)
    x &= keep
    return int(x.sum() // 2)
# pares de segmentos que cuentan: distinto par de pads (sin compartir extremo) y de buses en que importa
CNT = np.array([[1 if (BUSN[i] in ('ADC1', 'ADC2', 'DAC', 'QSPI', 'LA') and BUSN[j] in ('ADC1', 'ADC2', 'DAC', 'QSPI', 'LA')) else 0 for j in range(len(SEGS))] for i in range(len(SEGS))], dtype=bool)
SH = np.array([[SEGS[i][1] == SEGS[j][1] or SEGS[i][2] == SEGS[j][2] or SEGS[i][1] == SEGS[j][2] or SEGS[i][2] == SEGS[j][1] for j in range(len(SEGS))] for i in range(len(SEGS))])
KEEP = CNT & ~SH
def through_count(A, Bp, pos, k_of):
    n = 0
    for e, P in ((SA_, A), (SB_, Bp)):
        m = ISIC[e]
        if not m.any(): continue
        idx = e[m]; pb = np.zeros((len(idx), 4))
        for kk in range(4):
            q = k_of[idx] == kk
            if q.any():
                lo = rotarr(PADBOX[idx[q]][:, :2], kk); hi = rotarr(PADBOX[idx[q]][:, 2:], kk)
                pb[q] = np.c_[np.minimum(lo[:, 0], hi[:, 0]), np.minimum(lo[:, 1], hi[:, 1]), np.maximum(lo[:, 0], hi[:, 0]), np.maximum(lo[:, 1], hi[:, 1])] + np.tile(pos[idx[q]], 2)
        x0, y0, x1, y1 = pb[:, 0] + .3, pb[:, 1] + .3, pb[:, 2] - .3, pb[:, 3] - .3
        a = P[m]; o = (Bp if P is A else A)[m]
        dx, dy = o[:, 0] - a[:, 0], o[:, 1] - a[:, 1]; t0 = np.zeros(len(a)); t1 = np.ones(len(a)); ok = (x1 > x0) & (y1 > y0)
        for p, q in ((-dx, a[:, 0] - x0), (dx, x1 - a[:, 0]), (-dy, a[:, 1] - y0), (dy, y1 - a[:, 1])):
            small = np.abs(p) < 1e-12
            ok &= ~(small & (q < 0))
            with np.errstate(divide='ignore', invalid='ignore'):
                t = np.where(small, 0, q / np.where(small, 1, p))
            t0 = np.where(~small & (p < 0), np.maximum(t0, t), t0); t1 = np.where(~small & (p > 0), np.minimum(t1, t), t1)
        n += int((ok & (t1 - t0 > 1e-6)).sum())
    return n
# --- solapes: penetracion minima entre cajas de bloques distintos
GAP = 0.15
def overlap_cost(cb, only=None):
    tot = 0.0
    sets = [only] if only is not None else range(len(blocks))
    for bi in sets:
        idx = np.array(bparts[blocks[bi]]); o = GB != bi
        a = cb[idx][:, None, :]; b = cb[o][None, :, :]
        dx = np.minimum(a[..., 2], b[..., 2]) - np.maximum(a[..., 0], b[..., 0]) + GAP
        dy = np.minimum(a[..., 3], b[..., 3]) - np.maximum(a[..., 1], b[..., 1]) + GAP
        pen = np.where((dx > 0) & (dy > 0), np.minimum(dx, dy), 0.0)
        tot += pen.sum()
    return tot if only is not None else tot / 2
THT = {'J101', 'J201', 'J701', 'J301'}
def bounds_cost(cb):
    c = 0.0; 
    for r in refs:
        if r in ('J101', 'J201', 'J701'): continue
        x0, y0, x1, y1 = cb[ridx[r]]
        c += max(0, .45 - x0) + max(0, .45 - y0) + max(0, x1 - 99.55) + max(0, y1 - 99.55)
    return c
def corner_hole_cost(cb):
    c = 0.0
    for r in refs:
        if r in ('J101', 'J201', 'J701'): continue
        x0, y0, x1, y1 = cb[ridx[r]]
        for hx, hy in R.HOLES:
            nx, ny = min(max(hx, x0), x1), min(max(hy, y0), y1); d = math.hypot(nx - hx, ny - hy); c += max(0, 4.6 - d)
        for (qx, qy, sx, sy) in [(0, 0, 1, 1), (100, 0, -1, 1), (0, 100, 1, -1), (100, 100, -1, -1)]:
            px = x0 if sx > 0 else x1; py = y0 if sy > 0 else y1
            if (px - qx) * sx < 5 and (py - qy) * sy < 5:
                d = math.hypot(px - (qx + 5 * sx), py - (qy + 5 * sy)); c += max(0, d - 4.55)
    return c
def density_std(cb):
    N = 4; q = np.zeros((N, N)); m = np.array([r not in ('J101', 'J201', 'J701') for r in refs])
    x0, y0, x1, y1 = cb[m, 0], cb[m, 1], cb[m, 2], cb[m, 3]
    for i in range(N):
        for j in range(N):
            ox = np.clip(np.minimum(x1, (i + 1) * 25) - np.maximum(x0, i * 25), 0, None); oy = np.clip(np.minimum(y1, (j + 1) * 25) - np.maximum(y0, j * 25), 0, None); q[j, i] = (ox * oy).sum() / 6.25
    sel = np.array([q[j, i] for i in range(N) for j in range(N) if not (i == 0 and j <= 2)])
    return float(sel.std()), q
# --- otras redes (longitud ponderada)
NETW = {}
import json as _j
for net, pads in R.npads.items():
    nm = net.split('/')[-1]
    if nm in R.POWER or nm == '': continue
    bl = {R.BLK[r] for r, p, _, _ in pads if r in R.BLK}
    if len(bl) < 2: continue
    NETW[nm] = [(r, p) for r, p, _, _ in pads if r in R.BLK]
WSPEC = {'CH1_OUT': 6, 'CH2_OUT': 6, 'IOUTA': 3, 'IOUTB': 3, 'USB_DP': 4, 'USB_DM': 4, 'TRIG1': 2, 'TRIG2': 2, 'ADC1_CLK': 1.5, 'ADC2_CLK': 1.5, 'DAC_CLK': 1.5, 'XIN': 8, 'XOUT': 8}
BUSNETS = set()
for lst in R.BUS.values():
    for a, b in lst:
        for q in (a, b):
            pass
def other_len(PL, pos, k_of, cb):
    tot = 0.0
    for nm, pl in NETW.items():
        pts = []
        for r, p in pl:
            i = ridx[r]; pp = cur[r]['pads'][p][0]; a = anc[R.BLK[r]]
            off = np.array([cur[r]['x'] - a['x'] + pp[0], cur[r]['y'] - a['y'] + pp[1]])
            pts.append(pos[i] + rotarr(off[None, :], k_of[i])[0] - rotarr(REL[i][None, :], k_of[i])[0] + 0)
        pts = np.array(pts); w = WSPEC.get(nm, 0.25)
        # media longitud: caja envolvente (HPWL)
        tot += w * ((pts[:, 0].max() - pts[:, 0].min()) + (pts[:, 1].max() - pts[:, 1].min()))
    return tot
def edge_cost(PL, cb):
    c = 0.0
    # USB-C: abertura (este en el estado inicial) hacia un borde
    i = ridx['J301']; k = PL['USB'][0]; vx, vy = [(1, 0), (0, -1), (-1, 0), (0, 1)][k % 4]
    x0, y0, x1, y1 = cb[i]
    d = (100 - x1) if (vx, vy) == (1, 0) else (x0 if (vx, vy) == (-1, 0) else (y0 if (vx, vy) == (0, -1) else 100 - y1))
    c += 25 * max(0, d - 1.5)
    for r in ('J501', 'J502'):
        x0, y0, x1, y1 = cb[ridx[r]]; d = min(x0, y0, 100 - x1, 100 - y1); c += 3 * max(0, d - 2.5)
    x0, y0, x1, y1 = cb[ridx['J503']]; d = min(x0, y0, 100 - x1, 100 - y1); c += 2 * max(0, d - 4)
    for r in ('SW301', 'SW302'):
        x0, y0, x1, y1 = cb[ridx[r]]; d = min(x0, y0, 100 - x1, 100 - y1); c += 1.0 * max(0, d - 8)
    return c
def si_cost(PL, cb):
    def cen(b):
        idx = bparts[b]; a = cb[idx]; return np.array([(a[:, 0].min() + a[:, 2].max()) / 2, (a[:, 1].min() + a[:, 3].max()) / 2])
    c = 0.0; p = cen('PWR')
    for b in ('ADC1', 'ADC2', 'GEN_DAC', 'GEN_OUT'):
        d = float(np.hypot(*(p - cen(b)))); c += 4 * max(0, 30 - d)
    # PWR por debajo de las filas de canal (analogico arriba, potencia abajo)
    return c
W = dict(cross=300, thr=40, blen=0.35, ov=60, bnd=60, ch=60, dens=2.0)
def cost(PL, full=True):
    pos, cb, k_of = state_arrays(PL)
    A, Bp = segpoints(PL, pos, k_of)
    cr = cross_count(A, Bp, KEEP); th = through_count(A, Bp, pos, k_of)
    ln = np.hypot(*(A - Bp).T); blen = float(ln.sum())
    ov = overlap_cost(cb); bd = bounds_cost(cb); ch = corner_hole_cost(cb)
    ds, q = density_std(cb)
    oth = other_len(PL, pos, k_of, cb); ed = edge_cost(PL, cb); si = si_cost(PL, cb)
    parts = dict(cross=cr, thr=th, blen=blen, ov=ov, bnd=bd, ch=ch, dens=ds, oth=oth, edge=ed, si=si)
    tot = W['cross'] * cr + W['thr'] * th + W['blen'] * blen + W['ov'] * ov + W['bnd'] * bd + W['ch'] * ch + W['dens'] * ds + oth + ed + si
    return tot, parts
def run(PL, iters, seed, T0=60.0, T1=0.4):
    random.seed(seed); best = dict(PL); cur_c, _ = cost(PL); best_c = cur_c; t0 = time.time()
    for it in range(iters):
        T = T0 * (T1 / T0) ** (it / iters)
        b = random.choice(FREE); k, x, y = PL[b]; old = (k, x, y); u = random.random()
        if u < 0.15: k = (k + random.choice((1, 2, 3))) % 4
        elif u < 0.2: x, y = random.uniform(8, 92), random.uniform(8, 92)
        else:
            s = random.choice((0.5, 1.5, 4, 9)); x += random.gauss(0, s); y += random.gauss(0, s)
        x = min(max(x, 3), 97); y = min(max(y, 3), 97)
        PL[b] = (k, x, y); c, _ = cost(PL)
        if c < cur_c or random.random() < math.exp((cur_c - c) / T):
            cur_c = c
            if c < best_c: best_c = c; best = dict(PL)
        else: PL[b] = old
        if it % 2000 == 0: print(it, round(cur_c), round(best_c), round(time.time() - t0), flush=True)
    return best, best_c
if __name__ == '__main__':
    ns = {}; exec(open(sys.argv[1]).read(), ns); PL0 = ns['PLAN']
    PL = {b: (0, cur[R.ANCHOR[b]]['x'], cur[R.ANCHOR[b]]['y']) for b in blocks}
    PL.update({k: tuple(v) for k, v in PL0.items()})
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 20000; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    c0, p0 = cost(PL); print('inicial', round(c0), {k: round(v, 1) for k, v in p0.items()})
    best, bc = run(dict(PL), iters, seed)
    c1, p1 = cost(best); print('final', round(c1), {k: round(v, 1) for k, v in p1.items()})
    open(os.environ.get('SAOUT','sa_plan.py'), 'w').write('PLAN = {\n' + ''.join(" %r: (%d, %.2f, %.2f),\n" % (b, v[0], v[1], v[2]) for b, v in best.items() if b not in R.FIXED) + '}\n')
