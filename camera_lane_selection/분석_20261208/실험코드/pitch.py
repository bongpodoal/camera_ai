import csv, math, statistics as st, collections
fx,fy,cx,cy,H=516.9537,516.8018,331.5627,191.5408,1.1
p0=2.4*math.pi/180
def to_img(X,Y,p=p0,h=H):
    sp,cp=math.sin(p),math.cos(p); zc=X*cp+h*sp
    return cx+fx*(-Y/zc), cy+fy*((-X*sp+h*cp)/zc)
def to_gnd(u,v,p,h=H):
    # ray: camera coords x=(u-cx)/fx (right), y=(v-cy)/fy (down), z=1; rotate pitch p down
    xn=(u-cx)/fx; yn=(v-cy)/fy
    sp,cp=math.sin(p),math.cos(p)
    # camera frame: z forward tilted down by p. ground: X fwd, Z up. direction d = z*(cp fwd - sp up) + y*(-sp fwd - cp up)... y down
    dX=cp - yn*sp; dZ=-sp - yn*cp; dY=-xn
    if dZ>=0: return None
    t=h/(-dZ); return t*dX, t*dY
# 검증: 왕복
u,v=to_img(5,1); print(to_gnd(u,v,p0))
C=list(csv.DictReader(open('cands.csv')))
byf=collections.defaultdict(list)
for r in C:
    d={k:float(r[k]) for k in r}
    if d['conf']>=0.25 and d['x1']-d['x0']>=2.5: byf[int(d['frame'])].append(d)
ev=lambda d,X: d['a0']+d['a1']*X+d['a2']*X*X+d['a3']*X**3
pairs=[]
for f,L in byf.items():
    l=[d for d in L if ev(d,3)>0]; r=[d for d in L if ev(d,3)<0]
    if not l or not r: continue
    a=min(l,key=lambda d:ev(d,3)); b=max(r,key=lambda d:ev(d,3))
    x0=max(a['x0'],b['x0'],3.0); x1=min(a['x1'],b['x1'],6.5)
    if x1-x0<2.5: continue
    pairs.append((f,a,b,x0,x1))
print('pairs',len(pairs))
def ratio(p, f_ok=lambda f:True):
    rs=[]
    for f,a,b,x0,x1 in pairs:
        if not f_ok(f): continue
        w=[]
        for X in (x0,x1):
            gL=to_gnd(*to_img(X,ev(a,X)),p); gR=to_gnd(*to_img(X,ev(b,X)),p)
            # width perpendicular approx: evaluate Y diff at same image row -> X approx same
            w.append(gL[1]-gR[1])
        rs.append(w[1]/w[0])
    return st.median(rs), len(rs)
for pd in [-2,-1,0,0.5,1,1.5,2,2.4,3]:
    print(pd, ratio(pd*math.pi/180))
# 구간별 (500프레임) 최적 피치
def best(f_ok):
    lo,hi=-6,8
    for _ in range(40):
        m=(lo+hi)/2; r,n=ratio(m*math.pi/180,f_ok)
        if r<1: hi=m   # converging -> need lower assumed pitch? check sign below
        else: lo=m
    return m,n
print('sign check', ratio(0), ratio(3*math.pi/180))
for s in range(100,7400,400):
    try: print(s, s+399, best(lambda f,s=s: s<=f<s+400))
    except Exception as e: print(s,'-',e)
