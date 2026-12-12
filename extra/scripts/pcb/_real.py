import sys
sys.argv=['x']
exec(open('rigid.py').read().replace("if __name__ == '__main__':", 'if False:'))
P=place({}); report(P,'real.png')
cr,S=crossings(P); print('through',dict(through(P,S)))
n=collections.Counter(); L=collections.Counter()
for s in S: L[s[0]]+=1
ln=lengths(P)
for b in ['ADC1','ADC2','DAC','QSPI','LA','I2C']:
    print(b, 'segmentos',L[b],'longitud media %.1f mm'%(ln[b]/max(1,L[b])))
