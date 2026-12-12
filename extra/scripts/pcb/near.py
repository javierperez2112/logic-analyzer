"""near.py <sock> x y r : pistas, vias y pads (netpads.json) a menos de r mm de (x,y)"""
import sys, json, math, subprocess, os
x, y, r = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
out = subprocess.run([sys.executable, 'lsreg.py', sys.argv[1], str(x - r), str(y - r), str(x + r), str(y + r)], capture_output=True, text=True, env={**os.environ, 'MSYS_NO_PATHCONV': '1'}).stdout
print(out)
d = json.load(open('netpads.json'))
for n, p in d.items():
    for a in p:
        if abs(a[2] - x) <= r and abs(a[3] - y) <= r: print('PAD', n, a[0], a[1], round(a[2], 2), round(a[3], 2))
