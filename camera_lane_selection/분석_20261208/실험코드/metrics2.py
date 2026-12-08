import csv, math, sys
def load(p): return [{k:float(v) for k,v in r.items()} for r in csv.DictReader(open(p))]
def cls(r,s):
    v=int(r['src'+s]); a=r['t'+s.lower()+'0']
    return 'm' if v==1 else 'h' if v==2 else ('v' if not math.isnan(a) else 'n')
MARK=[(130,175),(255,285),(700,745),(7265,7295),(7335,7400)]
def M(p):
    R=load(p); n=len(R); o={}
    for s in 'LR': o[s+'실측']=round(100*sum(cls(r,s)=='m' for r in R)/n,1)
    o['양쪽']=round(100*sum(cls(r,'L')=='m' and cls(r,'R')=='m' for r in R)/n,1)
    J=[];P=[]
    for s in 'LR':
        k='t'+s.lower()+'0'
        d=sorted(abs(b[k]-a[k]) for a,b in zip(R,R[1:]) if cls(a,s)=='m' and cls(b,s)=='m')
        P.append(d[int(.9*len(d))]); J.append(sum(x>0.3 for x in d))
    o['p90']='%.3f/%.3f'%tuple(P); o['점프']='%d/%d'%tuple(J)
    o['가상차밑']=sum(1 for r in R for s in 'LR' if cls(r,s)=='v' and abs(r['t'+s.lower()+'0'])<0.9)
    o['실측차밑']=sum(1 for r in R for s in 'LR' if cls(r,s) in 'mh' and abs(r['t'+s.lower()+'0'])<0.9)
    o['부호반대']=sum(1 for r in R for s,sg in (('L',1),('R',-1)) if cls(r,s)!='n' and sg*r['t'+s.lower()+'0']<0)
    o['중앙>0.8']=sum(1 for r in R if not math.isnan(r['tl0']) and not math.isnan(r['tr0']) and abs((r['tl0']+r['tr0'])/2)>0.8)
    o['표시구간R실측']=sum(1 for r in R if any(a<=r['frame']<=b for a,b in MARK) and cls(r,'R')=='m')
    o['전환']=sum(cls(a,s)!=cls(b,s) for a,b in zip(R,R[1:]) for s in 'LR')
    o['없음']=round(100*sum(1 for r in R for s in 'LR' if cls(r,s)=='n')/(2*n),1)
    return o
keys=None
for p in sys.argv[1:]:
    o=M(p)
    if keys is None: keys=list(o); print('판\t'+'\t'.join(keys))
    print(p.replace('state_','').replace('.csv','')+'\t'+'\t'.join(str(o[k]) for k in keys))
