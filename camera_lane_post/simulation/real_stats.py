import pandas as pd, numpy as np, sys, warnings; warnings.filterwarnings('ignore')
R=sys.argv[1]
c=pd.read_csv(R+'/cand.csv'); s=pd.read_csv(R+'/state.csv'); p=pd.read_csv(R+'/post.csv')
n=len(p); print('frames',n)
print('n_cand dist', c.n_cand.value_counts().sort_index().to_dict())
conf=np.concatenate([c[f'conf{k}'].values[c.n_cand.values>k] for k in range(8)])
print('cand conf pct 5/25/50/75/95:', np.percentile(conf,[5,25,50,75,95]).round(3))
xr0=np.concatenate([c[f'xr{k}_min'].values[c.n_cand.values>k] for k in range(8)]); xr1=np.concatenate([c[f'xr{k}_max'].values[c.n_cand.values>k] for k in range(8)])
print('xr min pct', np.percentile(xr0,[5,50,95]).round(2), 'xr max pct', np.percentile(xr1,[5,50,95]).round(2))
nm={0:'X',1:'H',2:'L',3:'V_H',4:'V_L'}
pair=p.status_l.map(nm)+'/'+p.status_r.map(nm); print('L/R 조합:', pair.value_counts().to_dict())
print('status', p.status.value_counts().to_dict(), 'path_state', p.path_state.value_counts().to_dict())
print('srcL',s.srcL.value_counts().to_dict(),'srcR',s.srcR.value_counts().to_dict())
for side in ['status_l','status_r']:
    for code in [0,1,3,4,2]:
        x=(p[side].values==code).astype(int); d=np.diff(np.r_[0,x,0]); st=np.where(d==1)[0]; en=np.where(d==-1)[0]; L=en-st
        if len(L): print(side,nm[code],'구간수',len(L),'길이(프레임) 중앙/90%/최대',np.median(L),np.percentile(L,90),L.max())
h=(p.status_l==1)&(p.status_l.shift()==1); print('H연속 left0 변화 std', np.nanstd(np.diff(p.left0)[h.values[1:]]).round(3))
w=(p.left0-p.right0)[(p.status_l==1)&(p.status_r==1)]; print('H/H 폭 pct', np.percentile(w,[5,50,95]).round(2))
print('W(T7) pct', np.nanpercentile(s.W,[5,50,95]).round(2))
print('score_l dist', p.score_l.value_counts().sort_index().to_dict())
print('center_score dist', p.center_score.value_counts().sort_index().to_dict())
