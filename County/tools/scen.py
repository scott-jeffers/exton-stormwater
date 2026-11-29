import numpy as np, pandas as pd
exec(open('/home/claude/nsi/damage.py').read().split("if __name__")[0])
GE=N['ge'].values; FH=N['fh'].values
def run2(tags,R=60):
    best=np.full(len(N),np.nan); src=np.array(['']*len(N),dtype=object)
    for tag in tags:
        z=np.load(f'/home/claude/dash/cells/{tag}.npz'); tr=cKDTree(z['xy']); dist,i=tr.query(np.c_[N.x,N.y])
        ok=(dist<R)&np.isnan(best); src[ok]=tag
        cd=z['wse'][i]-z['zmin'][i]; w=z['wse'][i]
        good=ok&(cd>0.5)&((w-GE)>0.5)
        best[good]=w[good]; best[ok&~good]=-9999
    d=best-(GE+FH); d[(best==-9999)|np.isnan(best)]=np.nan
    pct=np.zeros(len(N)); m=~np.isnan(d)
    for k in C:
        s=m&(N.k==k).values; pct[s]=dmg_pct(k,d[s])
    return d, pct/100*N.vs.values, src
S={'ida':['M02_p19w','M03_p19w','M12_p19w'],'ida_wb':['M04_p19w'],'y100':['M02_p17','M03_p17','M12_p17'],'y10':['M02_p03','M03_p03','M12_p03','M04_p03','M05_p03'],
   'mary_base':['M02_p17'],'mary_proj':['MARY2_p17']}
if __name__=='__main__':
    for k,tags in S.items():
        d,dm,src=run2(tags); N['d_'+k]=d; N['dm_'+k]=dm; N['src_'+k]=src
        print(f"{k:10s} in model {(src!='').sum():6d}  wet at bldg {np.isfinite(d).sum():5d}  above 1st floor {(d>0).sum():5d}  damage ${dm.sum()/1e6:6.1f}M ", {t:round(dm[src==t].sum()/1e6,1) for t in tags})
    N.to_pickle('nsi_scen.pkl')
