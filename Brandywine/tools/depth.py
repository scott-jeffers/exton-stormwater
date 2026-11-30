import sys, numpy as np, rasterio, geopandas as gpd
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling, calculate_default_transform
from scipy.spatial import cKDTree
from PIL import Image
CFG={'M01':('/home/claude/ebb/dem10ft.tif','/home/claude/dash/M01_perimeter.gpkg'),
     'M03':('/home/claude/ebb/dem10ft.tif','/home/claude/ebb/m03/perimeter.gpkg'),
     'M02':('/home/claude/ebb/dem10ft.tif','/home/claude/dash/M02_perimeter.gpkg'),
     'M12':('/home/claude/wb/dem10ft.tif','/home/claude/wb/m12/perimeter.gpkg'),
     'M04':('/home/claude/wb/dem10ft.tif','/home/claude/wb/m04/perimeter.gpkg'),
     'M05':('/home/claude/bm/dem10ft.tif','/home/claude/bm/m05/perimeter.gpkg')}
BINS=[0.5,1,2,4,8]; COL=[(198,219,239),(158,202,225),(107,174,214),(49,130,189),(8,81,156),(8,48,107)]
_SFHA=None
def keep_flood(D,T,res,inside=None):
    """Keep water that is part of the flood system and drop model noise.
    A wet patch (0.5 ft+, 8-connected) stays if it touches a stream corridor (FEMA 1% zone, widened 100 ft, so small
    streams inside approximate Zone A count) or holds at least 5 acres of water (real ponding behind roads and dams). Water piled against the model's outer
    edge (a boundary artifact) is dropped unless it is in a stream corridor.
    Isolated puddles of rain on fields and lots are dropped. Same rule for every model and storm."""
    global _SFHA
    from scipy import ndimage
    from rasterio.features import rasterize
    if _SFHA is None: _SFHA=gpd.read_file('/home/claude/dash/fema_sfha_bw.geojson').to_crs(2272).buffer(100).union_all()
    cor=rasterize([(_SFHA,1)],out_shape=D.shape,transform=T,dtype='uint8')==1
    wet=np.isfinite(D)
    if inside is not None:
        edge=inside&~ndimage.binary_erosion(inside,iterations=max(1,int(round(80/res))))
        wet&=~(edge&~cor)
    lab,n=ndimage.label(wet,structure=np.ones((3,3)))
    if not n: return D
    idx=np.arange(1,n+1)
    sz=ndimage.sum(wet,lab,idx)*res*res/43560
    hit=ndimage.maximum(cor,lab,idx)>0
    ok=np.zeros(n+1,bool); ok[1:]=hit|(sz>=5.0)
    D=D.copy(); D[~(ok[lab]&wet)]=np.nan; return D
def run(m,p,res=10):
    dem,per=CFG[m]; d=rasterio.open(dem); poly=gpd.read_file(per).to_crs(2272).geometry.union_all()
    b=poly.bounds; w=rasterio.windows.from_bounds(*b,d.transform).round_offsets().round_lengths()
    sc=res/10; out_shape=(int(w.height/sc),int(w.width/sc))
    # native 10-ft ground: averaging to 20 ft lifted narrow stream beds onto the banks, so small streams came out dry
    Z=d.read(1,window=w,out_shape=out_shape,resampling=Resampling.average).astype('float32'); T=d.window_transform(w)*rasterio.Affine.scale(sc)
    Z[Z<-9000]=np.nan
    inside=~geometry_mask([poly],out_shape,T)
    C=np.load(f'cells/{m}_{p}.npz'); tree=cKDTree(C['xy'])
    rr,cc=np.where(inside); xs,ys=rasterio.transform.xy(T,rr,cc); _,idx=tree.query(np.c_[xs,ys])
    W=np.full(out_shape,np.nan,'float32'); W[rr,cc]=C['wse'][idx]
    D=W-Z; D[(D<0.5)|~inside]=np.nan
    from scipy import ndimage
    D=keep_flood(D,T,res,inside)
    prof=dict(driver='GTiff',height=out_shape[0],width=out_shape[1],count=1,dtype='float32',crs='EPSG:2272',transform=T,nodata=np.nan,compress='deflate')
    with rasterio.open(f'out/{m}_{p}_depth_ft.tif','w',**prof) as o: o.write(D,1)
    # web mercator png
    # display image at about 20 ft, each pixel taking the deepest water under it so narrow streams stay visible
    dt,dw,dh=calculate_default_transform('EPSG:2272','EPSG:3857',out_shape[1],out_shape[0],*rasterio.transform.array_bounds(out_shape[0],out_shape[1],T),resolution=8.0)
    M=np.full((dh,dw),np.nan,'float32'); reproject(D,M,src_transform=T,src_crs='EPSG:2272',dst_transform=dt,dst_crs='EPSG:3857',resampling=Resampling.max,src_nodata=np.nan,dst_nodata=np.nan)
    k=np.digitize(np.nan_to_num(M,nan=-1),BINS); rgba=np.zeros((dh,dw,4),'uint8')
    for i,c in enumerate(COL): rgba[k==i,:3]=c
    rgba[...,3]=np.where(np.isnan(M),0,210)
    Image.fromarray(rgba).save(f'out/{m}_{p}.png',optimize=True)
    from pyproj import Transformer
    tr=Transformer.from_crs(3857,4326,always_xy=True); l,bo,r,t=rasterio.transform.array_bounds(dh,dw,dt)
    (lo1,la1),(lo2,la2)=tr.transform(l,bo),tr.transform(r,t)
    area=np.isfinite(D).sum()*res*res/43560
    print(m,p,'flooded acres(>0.5ft)',round(area),'max depth',round(float(np.nanmax(D)),1))
    return dict(bounds=[[la1,lo1],[la2,lo2]],acres=round(area))
if __name__=='__main__':
    import json,os; os.makedirs('out',exist_ok=True)
    meta=json.load(open('out/meta.json')) if os.path.exists('out/meta.json') else {}
    for a in sys.argv[1:]:
        m,p=a.split('_'); meta[a]=run(m,p)
    json.dump(meta,open('out/meta.json','w'),indent=1)
