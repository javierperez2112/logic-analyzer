import sys
sys.argv=['x']
exec(open('rigid.py').read().replace("if __name__ == '__main__':", 'if False:'))
ns={}; exec(open('opt2_11s.py').read(), ns); P=place(ns['PLAN']); report(P,'rigid.png')
cr,S=crossings(P); print(through(P,S))
print('---')
for g,(u,rn) in {1:('U506',['RN503','RN506']),2:('U507',['RN509','RN512'])}.items():
    xs=[]
    for i in range(8*(g-1),8*g):
        for r,p,_,_ in npads['LA%d_B'%i] if 'LA%d_B'%i in npads else []:
            pass
    print(g,[ (n, [ (r,p) for r,p,_,_ in v if r==u]) for n,v in npads.items() if n.split('/')[-1] in ['LA%d_B'%i for i in range(8*(g-1),8*g)]][:3])
    for i in range(8*(g-1),8*g):
        nm=[n for n in npads if n.split('/')[-1]=='LA%d_B'%i][0]
        r,p=[(r,p) for r,p,_,_ in npads[nm] if r==u][0]
        print(' LA%d_B %s.%s'%(i,r,p),[round(c,1) for c in pad(P,r,p)[0]], end=';')
    print()
    for i in range(8*(g-1),8*g):
        nm=[n for n in npads if n.split('/')[-1]=='LA%d'%i][0]
        print(' LA%d'%i,[ (r,p) for r,p,_,_ in npads[nm]][:3], [round(c,1) for c in pad(P,*[(r,p) for r,p,_,_ in npads[nm] if r=='U301'][0])[0]], end=';')
    print()
