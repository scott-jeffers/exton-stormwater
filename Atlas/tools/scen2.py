import numpy as np, pandas as pd, rasterio
from scipy import ndimage
exec(open('/home/claude/nsi/damage.py').read().split("if __name__")[0])
FH=N['fh'].values
def sample(tag, min_acres=5):
    r=rasterio.open(f'/home/claude/dash/out/{tag}_depth_ft.tif'); D=r.read(1)
    wet=np.isfinite(D)&(D>=0.5); lab,n=ndimage.label(wet,structure=np.ones((3,3)))
    px_ac=abs(r.res[0]*r.res[1])/43560; sz=ndimage.sum(wet,lab,range(1,n+1))*px_ac
    big=np.zeros(n+1,bool); big[1:]=sz>=min_acres; keep=big[lab]
    rr,cc=rasterio.transform.rowcol(r.transform,N.x.values,N.y.values); rr=np.array(rr); cc=np.array(cc)
    inb=(rr>=0)&(rr<D.shape[0])&(cc>=0)&(cc<D.shape[1])
    out=np.full(len(N),np.nan); inside=np.zeros(len(N),bool)
    ii=np.where(inb)[0]; v=D[rr[ii],cc[ii]]; k=keep[rr[ii],cc[ii]]
    inside[ii]=np.isfinite(D[rr[ii],cc[ii]])|True
    out[ii[k]]=v[k]
    return out
def scen(tags):
    ag=np.full(len(N),np.nan); src=np.array(['']*len(N),dtype=object)
    for t in tags:
        a=sample(t); s=np.isnan(ag)&~np.isnan(a); ag[s]=a[s]; src[s]=t
    d=ag-FH; pct=np.zeros(len(N)); m=~np.isnan(d)
    for k in C:
        s=m&(N.k==k).values; pct[s]=dmg_pct(k,d[s])
    return ag,d,pct/100*N.vs.values,src
S={'ida':['M02_p19w','M03_p19w','M12_p19w'],'y100':['M02_p17','M03_p17','M12_p17'],'y10':['M02_p03','M03_p03','M12_p03','M04_p03','M05_p03']}
if __name__=='__main__':
    for k,tags in S.items():
        ag,d,dm,src=scen(tags)
        print(f"{k:5s} bldgs in flood {np.isfinite(ag).sum():5d}  >=1ft {(ag>=1).sum():5d}  above 1st floor {(d>0).sum():5d}  damage ${np.nansum(dm)/1e6:6.1f}M", {t:round(dm[src==t].sum()/1e6,1) for t in tags})
