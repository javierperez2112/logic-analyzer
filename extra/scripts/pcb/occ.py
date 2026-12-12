"""Mapa ASCII de ocupacion (courtyards) de una zona. occ.py x0 y0 x1 y1 [paso=0.5]"""
import sys, json, math
d = json.load(open('cur_fps.json'))
x0, y0, x1, y1 = map(float, sys.argv[1:5]); st = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
def rect(f):
    a, b, c, e = f['cb']; r = int(round(f['rot'])) % 360
    if r in (90, 270): a, b, c, e = b, a, e, c
    # el courtyard se guarda en marco absoluto relativo a la posicion
    return f['x'] + a, f['y'] + b, f['x'] + c, f['y'] + e
R = {r: rect(f) for r, f in d.items()}
names = {}
print('    ' + ''.join(str(int(x0 + i * st) % 10) if abs((x0 + i * st) % 1) < 1e-6 else ' ' for i in range(int((x1 - x0) / st))))
y = y0
while y < y1:
    row = ''
    x = x0
    while x < x1:
        cell = [r for r, (a, b, c, e) in R.items() if a < x + st and c > x and b < y + st and e > y]
        row += (cell[0][0] if len(cell) == 1 else '#' if cell else '.')
        x += st
    print('%5.1f %s' % (y, row)); y += st
