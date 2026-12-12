import sys
sys.argv=['x']
exec(open('rigid.py').read().replace("if __name__ == '__main__':", 'if False:'))
AN={'CH1','CH2','GEN_DAC','GEN_OUT','TRG','ADC1','ADC2'}
for n,ps in net_pads.items():
    if n in POWER or n.startswith(('LA','ADC1_D','ADC2_D','DAC_DB','QSPI')): continue
    bl=collections.Counter(BLK[r] for r,p in ps if r in BLK)
    k=set(bl)&AN
    if len(set(bl))>1 and k: print(n, dict(bl))
