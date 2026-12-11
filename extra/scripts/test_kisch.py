import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import kilib, kisch
from sexp import dump

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
sh = kisch.Sheet('t.kicad_sch', 'test')
sh.refbase_pwr = ''
R = kilib.flatten('Device', 'R_Small_US')
GND = kilib.flatten('power', 'GND')
VDD = kilib.flatten('power', '+3V3')
U = kilib.flatten('Regulator_Linear', 'TLV75801PDBV')
r1 = sh.place('Device:R_Small_US', R, 'R1', '1k', 50.8, 50.8, rot=0)
r2 = sh.place('Device:R_Small_US', R, 'R2', '2k', 76.2, 50.8, rot=90)
r3 = sh.place('Device:R_Small_US', R, 'R3', '3k', 101.6, 50.8, rot=270)
u = sh.place('Regulator_Linear:TLV75801PDBV', U, 'U1', 'TLV', 127, 76.2, rot=0)
print('r1', r1['1'], r1['2'], r1.out(1), r1.out(2))
print('r2', r2['1'], r2['2'], r2.out(1), r2.out(2))
print('r3', r3['1'], r3['2'])
print('u', {k: v[0:2] for k, v in u.pinmap.items()})
sh.wire(r1['2'], (50.8, 60.96))
sh.pwr('power:GND', GND, 'GND', (50.8, 60.96))
sh.wire(r1['1'], (50.8, 40.64), (76.2 - 5.08, 40.64))
sh.label('A', (76.2 - 5.08, 40.64), 'R')
sh.label('A', r2['1'], 'L')
sh.wire(r2['2'], r3['2'])
sh.wire(r3['1'], (110, 50.8))
sh.pwr('power:+3V3', VDD, '+3V3', (110, 45.72))
sh.wire((110, 50.8), (110, 45.72))
for n in ('1', '2', '3', '4', '5'):
    o = u.out(n)
    p = u[n]
    q = (p[0] + o[0] * 5.08, p[1] + o[1] * 5.08)
    sh.wire(p, q)
    sh.label('U' + n, q, {(1, 0): 'R', (-1, 0): 'L', (0, 1): 'D', (0, -1): 'U'}[o])
s = sh.to_sexp([('/' + kisch.U('root'), lambda r: r)], kisch.U('root'), is_root=True)
open(os.path.join(out, 't.kicad_sch'), 'w', encoding='utf-8').write(dump(s) + '\n')
