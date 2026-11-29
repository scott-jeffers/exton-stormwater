"""Structure flood damage from NSI buildings + model max WSE (cells npz).
Depth-damage: USACE EGM 01-03 generic residential structure curves (percent of depreciated structure value vs depth above first floor, ft).
Non-residential and other residential types use the one-story no-basement curve as a simple proxy (screening only)."""
import numpy as np, pandas as pd, json, sys
from pyproj import Transformer
from scipy.spatial import cKDTree
C={'1SNB':([-1,0,1,2,3,4,5,6,7,8],[2.5,13.4,23.3,32.1,40.1,47.1,53.2,58.6,63.2,67.2]),
   '2SNB':([-1,0,1,2,3,4,5,6,7,8],[3.0,9.3,15.2,20.9,26.3,31.4,36.2,40.7,44.9,48.8]),
   '1SWB':([-8,-7,-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6,7,8],[0,0.7,0.8,2.4,5.2,9.0,13.8,19.4,25.5,32.0,38.7,45.5,52.2,58.6,64.5,69.8,74.3]),
   '2SWB':([-8,-7,-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6,7,8],[1.7,1.7,1.9,2.9,4.7,7.2,10.2,13.9,17.9,22.3,27.0,31.9,36.9,41.9,46.9,51.8,56.4])}
def curve(occ):
    for k in C:
        if occ.startswith('RES1-') and occ.endswith(k): return k
    return '1SNB'
def dmg_pct(k,d):
    x,y=C[k]; d=np.asarray(d,float); out=np.interp(d,x,y,left=0,right=y[-1]); out[d<x[0]]=0; return out
N=pd.read_pickle('/home/claude/nsi/nsi_chester.pkl')
t=Transformer.from_crs(4326,2272,always_xy=True); N['x'],N['y']=t.transform(N.lon.values,N.lat.values)
N['k']=N.occ.astype(str).map(curve)
def run(tags, R=60):
    """tags: list of cell npz tags (one per model) -> per-building depth above first floor + damage"""
    best=pd.Series(np.nan,index=N.index); src=pd.Series('',index=N.index)
    for tag in tags:
        z=np.load(f'/home/claude/dash/cells/{tag}.npz'); xy=z['xy']; wse=z['wse']; zmin=z['zmin']
        tr=cKDTree(xy); dist,i=tr.query(np.c_[N.x,N.y]); ok=(dist<R)&best.isna().values
        wet=(wse[i]-zmin[i])>0.3
        w=np.where(ok&wet, wse[i], np.nan)
        best=best.where(~ok, pd.Series(w,index=N.index)); src=src.where(~ok, tag)
    d=best-(N.ge+N.fh)
    pct=np.zeros(len(N)); m=d.notna().values
    for k in C:
        s=m&(N.k==k).values; pct[s]=dmg_pct(k,d[s].values)
    return d, pct/100*N.vs.values, src
if __name__=='__main__':
    print(N.k.value_counts().to_dict())
