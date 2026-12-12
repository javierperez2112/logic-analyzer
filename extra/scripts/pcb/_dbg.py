import sys
sys.argv=['x', r"C:\Users\jbplo\AppData\Roaming\Backplane\hub\ke\1700ce01a500e7dd-2\api.sock", 'ZZZ']
exec(open('viapads.py').read().split("targets =")[0])
for q in pads:
    if q['ref']=='U301' and q['num'] in ('81',): print(q)
q0=[q for q in pads if q['ref']=='U301' and q['num']=='81'][0]
for q in near(66.9,66.2):
    if q is not q0 and rect_dist(66.9,66.2,q)<2.5: print(q['num'],q['net'],round(rect_dist(66.9,66.2,q),2),q['hx'],q['hy'],q['cx'],q['cy'])
