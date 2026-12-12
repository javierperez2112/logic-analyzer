import sys
sys.argv=['x']
exec(open('rigid.py').read().replace("if __name__ == '__main__':", 'if False:'))
for r in B['LAX']:
    f=cur[r]; print(r, round(f['x'],1), round(f['y'],1), f['rot'], [round(v,1) for v in f['cb']], [n for n,ps in npads.items() if any(p[0]==r for p in ps) and n.split('/')[-1] not in ('GND',)][:6])
