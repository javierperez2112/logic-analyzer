"""Busca el sitio libre (courtyards) mas cercano para un rectangulo w x h. findfree.py cx cy w h [radio=12] [margen=0.3] [ignorar refs...]
usa cur_fps.json (ginfo.py antes). Imprime hasta 8 candidatos (rejilla de 0.25 mm) ordenados por distancia."""
import sys, json, math
cx, cy, w, h = map(float, sys.argv[1:5]); R = float(sys.argv[5]) if len(sys.argv) > 5 else 12; mg = float(sys.argv[6]) if len(sys.argv) > 6 else 0.3
ign = set(sys.argv[7:])
d = json.load(open('cur_fps.json'))
rects = []
for r, f in d.items():
    if r in ign: continue
    a, b, c, e = f['cb']; rects.append((f['x'] + a - mg, f['y'] + b - mg, f['x'] + c + mg, f['y'] + e + mg))
out = []
st = 0.25
for i in range(int(-R / st), int(R / st) + 1):
    for j in range(int(-R / st), int(R / st) + 1):
        x, y = cx + i * st, cy + j * st
        bx = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        if bx[0] < 1 or bx[1] < 1 or bx[2] > 99 or bx[3] > 99: continue
        if all(bx[2] <= q[0] or q[2] <= bx[0] or bx[3] <= q[1] or q[3] <= bx[1] for q in rects):
            out.append((math.hypot(x - cx, y - cy), round(x, 2), round(y, 2)))
out.sort()
for t in out[:8]: print(t)
