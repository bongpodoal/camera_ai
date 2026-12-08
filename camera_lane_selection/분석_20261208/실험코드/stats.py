import csv, math, collections
R=list(csv.DictReader(open('state_now.csv')))
f=lambda r,k: float(r[k])
N=len(R)
def cls(r,side):
    s=int(f(r,'src'+side)); a0=f(r,'t'+side.lower()+'0')
    if s==1: return 'meas'
    if s==2: return 'hold'
    return 'virt' if not math.isnan(a0) else 'none'
cL=collections.Counter(cls(r,'L') for r in R); cR=collections.Counter(cls(r,'R') for r in R)
print('N',N); print('L',dict(cL)); print('R',dict(cR))
both=collections.Counter((cls(r,'L'),cls(r,'R')) for r in R); print('pair',both.most_common())
print('nCand',sorted(collections.Counter(int(f(r,'nCand')) for r in R).items()))
print('strong L/R',collections.Counter((int(f(r,'nStrongL'))>0,int(f(r,'nStrongR'))>0) for r in R))
# 강한 후보가 있는데 그쪽이 meas 아님
for side,k in (('L','nStrongL'),('R','nStrongR')):
    m=collections.Counter(cls(r,side) for r in R if f(r,k)>0); print('strong',side,'present ->',dict(m))
# a0 점프
for side in 'LR':
    k='t'+side.lower()+'0'; jumps=[]
    for a,b in zip(R,R[1:]):
        x,y=f(a,k),f(b,k)
        if not(math.isnan(x) or math.isnan(y)) and abs(y-x)>0.3: jumps.append((int(f(b,'frame')),round(x,2),round(y,2),cls(a,side),cls(b,side)))
    print('jump',side,len(jumps)); print(jumps[:60])
# 상태 전환 횟수
for side in 'LR':
    t=sum(1 for a,b in zip(R,R[1:]) if cls(a,side)!=cls(b,side)); print('transitions',side,t)
# W
Ws=[f(r,'W') for r in R]; print('W min/max',min(Ws),max(Ws)); print('W hist',sorted(collections.Counter(round(w,1) for w in Ws).items()))
# none runs
for side in 'LR':
    runs=[];s=None
    for r in R:
        c=cls(r,side)!='meas'
        fr=int(f(r,'frame'))
        if c and s is None: s=fr
        if not c and s is not None: runs.append((s,fr-1)); s=None
    if s is not None: runs.append((s,int(f(R[-1],'frame'))))
    long=[(a,b,b-a+1) for a,b in runs if b-a+1>=10]
    print('non-meas runs',side,len(runs),'>=10:',len(long)); print(long)
