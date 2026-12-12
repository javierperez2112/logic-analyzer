"""Busqueda local sobre (k, x, y) de cada bloque rigido. opt.py <semilla> <iter> [plan_inicial.py]  -> opt_<semilla>.json + log"""
import sys, random, time, json, math, collections, os
seed, iters = int(sys.argv[1]), int(sys.argv[2]); init = sys.argv[3] if len(sys.argv) > 3 else 'opt_3.py'
sys.argv = ['x']
src = open('rigid.py').read().replace("if __name__ == '__main__':", 'if False:')
exec(src)
ns = {}; exec(open(init).read(), ns); PLAN = dict(ns['PLAN'])
REG = {  # k permitidos, x0,x1, y0,y1 (ancla)
 'MCU': ([2], 56, 82, 58, 70), 'ADC2': ([3], 52, 86, 49, 54), 'ADC1': ([1, 3], 84, 94, 22, 34),
 'TRG': ([0, 2], 84, 94, 8, 14), 'GEN_DAC': ([2], 40, 68, 50, 75), 'FLASH': ([0, 1, 2, 3], 55, 90, 70, 95),
 'LA1': ([0], 40, 92, 77, 80.5), 'LA2': ([0], 40, 92, 77, 80.5), 'LAX': ([0], 12, 60, 95, 96.5), 'LAL': ([0, 1, 2, 3], 30, 95, 45, 80),
 'USB': ([0], 96, 98, 40, 56), 'EXP': ([0, 1, 2, 3], 25, 70, 64, 92), 'PWR': ([0, 1, 2, 3], 12, 45, 70, 92),
 'BOOT': ([0, 1, 2, 3], 86, 97, 57, 68), 'RST': ([0, 1, 2, 3], 86, 97, 57, 68), 'SWD': ([0, 1, 2, 3], 30, 90, 45, 95)}
FREE = [b for b in REG]
if os.environ.get('WIDE'):
    REG['MCU'] = ([0, 1, 2, 3], 50, 85, 52, 75); REG['ADC1'] = ([0, 1, 2, 3], 70, 94, 8, 60); REG['ADC2'] = ([0, 1, 2, 3], 60, 94, 44, 75)
    REG['GEN_DAC'] = ([0, 1, 2, 3], 35, 90, 44, 80); REG['TRG'] = ([0, 1, 2, 3], 35, 90, 44, 80)
    random.seed(seed)
    for b in REG:
        if b not in ('LA1', 'LA2', 'USB'): ks, x0, x1, y0, y1 = REG[b]; PLAN[b] = (random.choice(ks), random.uniform(x0, x1), random.uniform(y0, y1))
W = dict(cr=3.0, th=6.0, ov=40.0, out=30.0, den=1.2, ln=0.04)
def score(PLN, full=False):
    P = place(PLN)
    cr, S = crossings(P); th = through(P, S)
    ov = len(overlaps(P)); out = len([r for r, f in P.items() if r not in ('J101', 'J201', 'J701', 'J301') and outside(rect(f))])
    D = density(P); dn = [D[j][i] for j in range(4) for i in range(4) if not (i == 0 and j < 2)]; m = sum(dn) / len(dn); sd = (sum((v - m) ** 2 for v in dn) / len(dn)) ** .5 + 0.8 * max(0, max(dn) - 42)
    ln = lengths(P)
    crw = sum(v * (0.3 if (a in ('ANA', 'CLK') or b in ('ANA', 'CLK')) else 1 if (a[0] == 'I' or b[0] == 'I') else 3) for (a, b), v in cr.items())
    s = W['cr'] * crw + W['th'] * sum(th.values()) + W['ov'] * ov + W['out'] * out + W['den'] * sd + W['ln'] * sum(v * (4 if k == 'ANA' else 3 if k.startswith('ADC') else 1.5 if k == 'CLK' else 1) for k, v in ln.items())
    return (s, dict(cr=sum(v for (a, b), v in cr.items() if a not in ('ANA', 'CLK') and b not in ('ANA', 'CLK')), th=sum(th.values()), ov=ov, out=out, sd=round(sd, 1), ln=round(sum(ln.values())))) if full else s
random.seed(seed)
def clamp(b, k, x, y):
    ks, x0, x1, y0, y1 = REG[b]
    return (k if k in ks else ks[0], min(max(x, x0), x1), min(max(y, y0), y1))
for b in REG:
    if b in PLAN: PLAN[b] = clamp(b, *PLAN[b])
cur_s = score(PLAN); best = (cur_s, dict(PLAN)); T0 = 15.0; t0 = time.time()
for it in range(iters):
    T = T0 * (1 - it / iters) + 0.05
    b = random.choice(FREE); k, x, y = PLAN[b]
    r = random.random()
    if r < 0.12: k = random.choice(REG[b][0])
    elif r < 0.2: x, y = random.uniform(REG[b][1], REG[b][2]), random.uniform(REG[b][3], REG[b][4])
    else:
        st = random.choice([0.5, 1, 2, 4]); x += random.uniform(-st, st); y += random.uniform(-st, st)
    new = clamp(b, k, round(x, 1), round(y, 1))
    if new == PLAN[b]: continue
    old = PLAN[b]; PLAN[b] = new; s = score(PLAN)
    if s < cur_s or random.random() < math.exp((cur_s - s) / T):
        cur_s = s
        if s < best[0]: best = (s, dict(PLAN))
    else: PLAN[b] = old
    if it % 200 == 0: print(it, round(cur_s, 1), round(best[0], 1), round(time.time() - t0), flush=True)
s, d = score(best[1], True)
print('FINAL', round(best[0], 1), d, flush=True)
open('opt11_%d.py' % seed, 'w').write('PLAN = ' + json.dumps({k: list(v) for k, v in best[1].items()}).replace('], ', '],\n ') + '\n')
