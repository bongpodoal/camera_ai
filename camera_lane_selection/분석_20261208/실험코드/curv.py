import csv, statistics as st
C=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(open('cands.csv'))]
ev=lambda d,X: d['a0']+d['a1']*X+d['a2']*X*X+d['a3']*X**3
sl=lambda d,X: d['a1']+2*d['a2']*X+3*d['a3']*X*X
cu=lambda d,X: 2*d['a2']+6*d['a3']*X
S=[d for d in C if d['conf']>=0.25 and d['x1']-d['x0']>=2.5 and d['x0']<=3.5 and d['x1']>=6]
print('n',len(S))
for lo,hi in [(0.5,1.2),(1.2,1.8),(1.8,2.5),(2.5,3.2),(-1.2,-0.5),(-1.8,-1.2),(-2.5,-1.8),(-3.2,-2.5)]:
    g=[d for d in S if lo<=ev(d,3)<hi]
    if len(g)<20: print(lo,hi,len(g)); continue
    print(f'Y3 [{lo},{hi}) n={len(g):5d} slope@3 med {st.median(sl(d,3) for d in g):+.3f} slope@6 med {st.median(sl(d,6) for d in g):+.3f}  curv@4.5 med {st.median(cu(d,4.5) for d in g):+.4f}  Y6-Y3 med {st.median(ev(d,6)-ev(d,3) for d in g):+.3f}')
