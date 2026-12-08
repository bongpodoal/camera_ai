import csv, math, collections
R=list(csv.DictReader(open('state_now.csv'))); g=lambda r,k: float(r[k])
def cls(r,s):
    v=int(g(r,'src'+s)); a=g(r,'t'+s.lower()+'0')
    return 'meas' if v==1 else 'hold' if v==2 else ('virt' if not math.isnan(a) else 'none')
n=len(R)
wrongL=[int(g(r,'frame')) for r in R if not math.isnan(g(r,'tl0')) and g(r,'tl0')<0.3]
wrongR=[int(g(r,'frame')) for r in R if not math.isnan(g(r,'tr0')) and g(r,'tr0')>-0.3]
print('L a0<0.3',len(wrongL),wrongL[:40]); print('R a0>-0.3',len(wrongR),wrongR[:40])
# 출력 선의 기울기 분포 (X=3 m 각도)
for s in 'LR':
    k='t'+s.lower()
    angs=[math.degrees(math.atan(g(r,k+'1')+2*g(r,k+'2')*3+3*g(r,k+'3')*9)) for r in R if cls(r,s)=='meas']
    big=sum(1 for a in angs if abs(a)>15); print(s,'meas angle |>15deg|',big,'of',len(angs), 'median abs', sorted(map(abs,angs))[len(angs)//2])
# 폭 (실측-실측) 분포
ws=sorted(g(r,'tl0')-g(r,'tr0') for r in R if cls(r,'L')=='meas' and cls(r,'R')=='meas')
q=lambda p: ws[int(p*len(ws))]
print('meas-meas width a0 diff pcts 5/25/50/75/95', [round(q(p),2) for p in (0.05,.25,.5,.75,.95)])
# 프레임간 a0 변화 (실측->실측) 분포
for s in 'LR':
    k='t'+s.lower()+'0'
    d=sorted(abs(g(b,k)-g(a,k)) for a,b in zip(R,R[1:]) if cls(a,s)=='meas' and cls(b,s)=='meas')
    print(s,'meas->meas |da0| 50/90/99',[round(d[int(p*len(d))],3) for p in (.5,.9,.99)], 'n',len(d), '>0.3:',sum(1 for x in d if x>0.3))
# 출력 있음 비율 (선 하나라도) / 양쪽
both=sum(1 for r in R if cls(r,'L')!='none' and cls(r,'R')!='none'); print('both output',both/n)
print('L meas',sum(cls(r,'L')=='meas' for r in R)/n,'R meas',sum(cls(r,'R')=='meas' for r in R)/n)
