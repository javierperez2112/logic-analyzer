import json, sys
from fan import fan
from bz import chamfer
n = json.load(open('netpads.json'))
def pad(net, ref): return [(x, y) for r, p, x, y in n[net] if r == ref][0]
ops = []
src = [('ADC1_D%d' % k, pad('ADC1_D%d' % k, 'U601')) for k in range(2, 10)]
o, vs = fan(src, (0, 1), 2.3, a=1.35); ops += o
nn = [('ADC1_D%d' % k, pad('ADC1_D%d' % k, 'U301')) for k in (2, 3, 4)]
o, vn = fan(nn, (0, -1), 2.1, centre=71.0, stagger=True); ops += o
ee = [('ADC1_D%d' % k, pad('ADC1_D%d' % k, 'U301')) for k in (5, 6, 7, 8, 9)]
o, ve = fan(ee, (1, 0), 2.0, stagger=True); ops += o
def bcu(net, pts, c=0.4):
    P = chamfer([tuple(p) for p in pts], c)
    for a, b in zip(P, P[1:]):
        if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6: continue
        ops.append({'track': {'from': [round(a[0], 4), round(a[1], 4)], 'to': [round(b[0], 4), round(b[1], 4)], 'width': 0.2, 'layer': 'B.Cu', 'net': net}})
for i, k in enumerate((2, 3, 4)):
    net = 'ADC1_D%d' % k; s = vs[net]; v = vn[net]
    yh = 40.9 + 0.5 * i
    bcu(net, [s, (s[0], yh), (v[0], yh), v])
for i, k in enumerate((5, 6, 7, 8, 9)):
    net = 'ADC1_D%d' % k; s = vs[net]; v = ve[net]
    yh = 43.0 + 0.6 * i; xt = 75.4 + 0.7 * i
    bcu(net, [s, (s[0], yh), (xt, yh), (xt, v[1]), v])
print(json.dumps({'add': ops}))
print(len(ops), 'ops', file=sys.stderr)
