import csv, math, sys
def load(p): return [{k:float(v) for k,v in r.items()} for r in csv.DictReader(open(p))]
def cls(r,s):
    v=int(r['src'+s]); a=r['t'+s.lower()+'0']
    return 'm' if v==1 else 'h' if v==2 else ('v' if not math.isnan(a) else 'n')
def M(p):
    R=load(p); n=len(R); o={}
    for s in 'LR':
        c=[cls(r,s) for r in R]
        o[s+'실측']=sum(x=='m' for x in c)/n; o[s+'없음']=sum(x=='n' for x in c)/n
        k='t'+s.lower()+'0'
        d=sorted(abs(b[k]-a[k]) for a,b,ca,cb in zip(R,R[1:],c,c[1:]) if ca=='m' and cb=='m')
        o[s+'흔들림p90']=d[int(.9*len(d))]; o[s+'점프>0.3']=sum(x>0.3 for x in d)
    o['양쪽실측']=sum(cls(r,'L')=='m' and cls(r,'R')=='m' for r in R)/n
    o['반대편']=sum((not math.isnan(r['tl0']) and r['tl0']<0.3) or (not math.isnan(r['tr0']) and r['tr0']>-0.3) for r in R)
    o['차밑<0.8']=sum((not math.isnan(r['tl0']) and abs(r['tl0'])<0.8) or (not math.isnan(r['tr0']) and abs(r['tr0'])<0.8) for r in R)
    # 상태 전환 수
    o['전환']=sum(cls(a,s)!=cls(b,s) for a,b in zip(R,R[1:]) for s in 'LR')
    ws=sorted(r['tl0']-r['tr0'] for r in R if cls(r,'L')=='m' and cls(r,'R')=='m'); o['폭중앙']=ws[len(ws)//2]; o['폭p5-95']=(ws[int(.05*len(ws))],ws[int(.95*len(ws))])
    return o
keys=None
for p in sys.argv[1:]:
    o=M(p)
    if keys is None: keys=list(o); print('파일\t'+'\t'.join(keys))
    print(p.replace('state_','').replace('.csv','')+'\t'+'\t'.join((f'{o[k]:.3f}' if isinstance(o[k],float) else (f'{o[k][0]:.2f}~{o[k][1]:.2f}' if isinstance(o[k],tuple) else str(o[k]))) for k in keys))
