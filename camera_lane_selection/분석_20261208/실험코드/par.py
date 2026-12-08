import csv, math, statistics as st, collections, sys
fx,fy,cx,cy,H=516.9537,516.8018,331.5627,191.5408,1.1
def to_img(X,Y,p):
    sp,cp=math.sin(p),math.cos(p); zc=X*cp+H*sp; return cx+fx*(-Y/zc), cy+fy*((-X*sp+H*cp)/zc)
def to_gnd(u,v,p):
    xn=(u-cx)/fx; yn=(v-cy)/fy; sp,cp=math.sin(p),math.cos(p); dX=cp-yn*sp; dZ=-sp-yn*cp; t=H/(-dZ); return t*dX, -xn*t
ev=lambda d,X: d['a0']+d['a1']*X+d['a2']*X*X+d['a3']*X**3
def run(fn, pdeg, xhi):
    byf=collections.defaultdict(list)
    for r in csv.DictReader(open(fn)):
        d={k:float(v) for k,v in r.items()}
        if d['conf']>=0.25 and d['x1']-d['x0']>=2.5: byf[int(d['frame'])].append(d)
    rs=[]
    for f,L in byf.items():
        l=[d for d in L if ev(d,3)>0]; r=[d for d in L if ev(d,3)<0]
        if not l or not r: continue
        a=min(l,key=lambda d:ev(d,3)); b=max(r,key=lambda d:ev(d,3))
        x0=max(a['x0'],b['x0'],3.0); x1=min(a['x1'],b['x1'],xhi)
        if x1-x0<2.5: continue
        rs.append((ev(a,x1)-ev(b,x1))/(ev(a,x0)-ev(b,x0)))
    return st.median(rs), len(rs)
for fn,p,x in [('cands_V0.csv',2.4,6.5),('cands_V1.csv',0.6,6.5),('cands_V2.csv',0.6,6.5),('cands_V2.csv',0.6,8.5),('cands_V3.csv',0.6,8.5)]:
    print(fn,p,x,run(fn,p,x))
