"""Densidad: area de courtyards (rotados) por cuadrante de 25x25 mm. density.py [cur_fps.json]"""
import json, sys, math
cur = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'cur_fps.json'))
def bbox(f):
    x0, y0, x1, y1 = f['cb']; r = int(round(f['rot'])) % 360
    if r == 90: x0, y0, x1, y1 = y0, -x1, y1, -x0      # (x,y)->(y,-x) tras rotar +90 en pantalla (y abajo)
    elif r == 180: x0, y0, x1, y1 = -x1, -y1, -x0, -y0
    elif r == 270: x0, y0, x1, y1 = -y1, x0, -y0, x1
    return f['x'] + x0, f['y'] + y0, f['x'] + x1, f['y'] + y1
N = 4; q = [[0.0] * N for _ in range(N)]; tot = 0
THT = {'J101', 'J201', 'J701', 'J501', 'J502', 'J503', 'JP501', 'J702', 'J302'}
for r, f in cur.items():
    x0, y0, x1, y1 = bbox(f)
    tot += (x1 - x0) * (y1 - y0)
    for i in range(N):
        for j in range(N):
            ox = max(0, min(x1, (i + 1) * 100 / N) - max(x0, i * 100 / N)); oy = max(0, min(y1, (j + 1) * 100 / N) - max(y0, j * 100 / N))
            q[j][i] += ox * oy
print('total courtyards mm2', round(tot), 'de 10000 (%.1f%%)' % (tot / 100))
for j in range(N): print(' '.join('%5.1f%%' % (q[j][i] / (625 / 100)) for i in range(N)))
v = [q[j][i] / 6.25 for i in range(N) for j in range(N)]
print('min %.1f max %.1f media %.1f desv %.1f' % (min(v), max(v), sum(v) / 16, (sum((a - sum(v) / 16) ** 2 for a in v) / 16) ** .5))
