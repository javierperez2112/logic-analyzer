import sys
sys.argv=['x']
exec(open('rigid.py').read().replace("if __name__ == '__main__':", 'if False:'))
ns={}; exec(open(sys.argv[0] and 'plan_final2.py').read(), ns); P=place(ns['PLAN']); report(P,'rigid.png')
S=segs(P)
cnt=collections.Counter()
for i in range(len(S)):
    for j in range(i+1,len(S)):
        s,t=S[i],S[j]
        if s[1]==t[1] or s[2]==t[2]: continue
        if cross(s,t):
            def nn(x): return x[1][0]+'>'+x[2][0]
            cnt[(s[0],nn(s),nn(t))]+=1
for k,v in cnt.most_common(25): print(k,v)
th=collections.Counter()
for s in S:
    for ref in (s[1][0], s[2][0]):
        if ref[0] in 'UJ' and seg_rect(s[3], s[4], padbox(P, ref), 0.3): th[(s[0],ref,s[1][0]+s[1][1],s[2][0]+s[2][1])]+=1
for k,v in th.most_common(30): print(k,v)
print(ns['PLAN'])
