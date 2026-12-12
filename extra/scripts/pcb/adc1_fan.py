import json, sys
from fan import fan
n = json.load(open('netpads.json'))
def pad(net, ref): return [(x, y) for r, p, x, y in n[net] if r == ref][0]
O = []
# U601 (sur): pines D2..D9 de oeste a este, salen hacia abajo (+y)
src = [('ADC1_D%d' % k, pad('ADC1_D%d' % k, 'U601')) for k in range(2, 10)]
o, vs = fan(src, (0, 1), 1.7); O += o; print('U601 vias', {k: [round(v, 2) for v in p] for k, p in vs.items()}, file=sys.stderr)
# MCU lado norte: D2..D4 salen hacia arriba (-y), oeste->este
nn = [('ADC1_D%d' % k, pad('ADC1_D%d' % k, 'U301')) for k in (2, 3, 4)]
o, vn = fan(nn, (0, -1), 1.7, stagger=True); O += o; print('N vias', vn, file=sys.stderr)
ee = [('ADC1_D%d' % k, pad('ADC1_D%d' % k, 'U301')) for k in (5, 6, 7, 8, 9)]
o, ve = fan(ee, (1, 0), 1.9, stagger=True); O += o; print('E vias', ve, file=sys.stderr)
print(json.dumps({'add': O}))
