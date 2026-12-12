"""Busqueda local sobre (k, x, y) de cada bloque rigido. opt.py <semilla> <iter> [plan_inicial.py]  -> opt_<semilla>.json + log"""
import sys, random, time, json, math, collections, os
seed, iters = int(sys.argv[1]), int(sys.argv[2]); init = sys.argv[3] if len(sys.argv) > 3 else 'opt_3.py'
sys.argv = ['x']
src = open('rigid.py').read().replace("if __name__ == '__main__':", 'if False:')
exec(src)
ns = {}; exec(open(init).read(), ns); PLAN = dict(ns['PLAN'])
REG = {  # k permitidos, x0,x1, y0,y1 (ancla)
 'MCU': ([2], 56, 82, 58, 70), 'ADC2': ([3], 52, 86, 49, 54), 'ADC1': ([1, 3], 86, 94, 14, 18),
 'TRG': ([0, 1, 2, 3], 40, 72, 44, 62), 'GEN_DAC': ([2], 40, 68, 50, 75), 'FLASH': ([0, 1, 2, 3], 55, 90, 70, 95),
 'LA1': ([0], 40, 92, 79, 83), 'LA2': ([0], 40, 92, 79, 83), 'LAX': ([0, 1, 2, 3], 8, 50, 66, 92),
 'USB': ([1], 96, 98, 50, 90), 'EXP': ([0, 1, 2, 3], 25, 70, 64, 92), 'PWR': ([0, 1, 2, 3], 12, 45, 70, 92),
 'BOOT': ([0, 1, 2, 3], 30, 90, 45, 95), 'RST': ([0, 1, 2, 3], 30, 90, 45, 95), 'SWD': ([0, 1, 2, 3], 30, 90, 45, 95)}
FREE = [b for b in REG]
if os.environ.get('WIDE'):
    REG['MCU'] = ([0, 1, 2, 3], 50, 85, 52, 75); REG['ADC1'] = ([0, 1, 2, 3], 70, 94, 8, 60); REG['ADC2'] = ([0, 1, 2, 3], 60, 94, 44, 75)
    REG['GEN_DAC'] = ([0, 1, 2, 3], 35, 90, 44, 80); REG['TRG'] = ([0, 1, 2, 3], 35, 90, 44, 80)
    random.seed(seed)
    for b in REG:
        if b not in ('LA1', 'LA2', 'USB'): ks, x0, x1, y0, y1 = REG[b]; PLAN[b] = (random.choice(ks), random.uniform(x0, x1), random.uniform(y0, y1))
W = dict(cr=3.0, th=6.0, ov=40.0, out=30.0, den=0.6, ln=0.04)
def score(PLN, full=False):
    P = place(PLN)
    cr, S = crossings(P); th = through(P, S)
    ov = len(overlaps(P)); out = len([r for r, f in P.items() if r not in ('J101', 'J201', 'J701') and outside(rect(f))])
    dn = [v for row in density(P) for v in row]; m = sum(dn) / 16; sd = (sum((v - m) ** 2 for v in dn) / 16) ** .5
    ln = lengths(P)
    crw = sum(v * (1 if (a[0] == 'I' or b[0] == 'I') else 3) for (a, b), v in cr.items())
    s = W['cr'] * crw + W['th'] * sum(th.values()) + W['ov'] * ov + W['out'] * out + W['den'] * sd + W['ln'] * sum(ln.values())
    return (s, dict(cr=sum(cr.values()), th=sum(th.values()), ov=ov, out=out, sd=round(sd, 1), ln=round(sum(ln.values())))) if full else s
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
open('opt3_%d.py' % seed, 'w').write('PLAN = ' + json.dumps({k: list(v) for k, v in best[1].items()}).replace('], ', '],\n ') + '\n')
