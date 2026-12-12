import rigid as R, math, sys
def adc_bus(n, rev):
    lst=[]
    for k in range(2,10):
        kk = 11-k if rev else k
        mcu=[p for p in R.net_pads['ADC%d_D%d'%(n,kk)] if p[0]=='U301'][0]
        chip=[p for p in R.net_pads['ADC%d_D%d'%(n,k)] if p[0]!='U301'][0]
        lst.append((mcu,chip))
    return lst
def test(mk, bus, pos_list, blk):
    res=[]
    for (px,py) in pos_list:
        for ck in range(4):
            P=R.place({'MCU':(mk,70,60), blk:(ck,px,py)})
            S=[('x',a,b,R.pad(P,*a)[0],R.pad(P,*b)[0]) for a,b in bus]
            c=sum(1 for i in range(len(S)) for j in range(i+1,len(S)) if R.cross(S[i],S[j]))
            th=sum(R.through(P,S).values())
            L=sum(math.hypot(s[3][0]-s[4][0],s[3][1]-s[4][1]) for s in S)
            res.append((c+th,c,th,round(L),px,py,ck))
    return sorted(res)[0]
if __name__=='__main__':
    dirs={'N':[(70,35)],'E':[(95,60)],'S':[(70,90)],'W':[(40,60)]}
    for mk in range(4):
        print('MCU k=',mk)
        for name,(bus,blk) in {'ADC2 rev':(adc_bus(2,True),'ADC2'),'ADC2 dir':(adc_bus(2,False),'ADC2'),'ADC1 rev':(adc_bus(1,True),'ADC1'),'ADC1 dir':(adc_bus(1,False),'ADC1'),'DAC':(R.BUS['DAC'],'GEN_DAC')}.items():
            print('  %-9s'%name, {d:test(mk,bus,pl,blk) for d,pl in dirs.items()})
