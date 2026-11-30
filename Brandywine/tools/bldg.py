import geopandas as gpd, numpy as np, rasterio, json, sys
from rasterio.features import rasterize
mun=gpd.read_file('/home/claude/bm/gis/munis.gpkg')
mcol=[c for c in mun.columns if c.upper() in ('MUNI_NAME','NAME','MUNICIPALI','MUN_NAME')][0]
res={}
B={'ebb':gpd.read_file('bldg_ebb.gpkg'),'wb':gpd.read_file('bldg_wb.gpkg'),'bm':gpd.read_file('bldg_bm.gpkg')}
for k in B: B[k]=gpd.sjoin(B[k],mun[[mcol,'geometry']].to_crs(B[k].crs),how='left',predicate='intersects').drop_duplicates(subset=None).reset_index()
for tag in sys.argv[1:]:
    m=tag.split('_')[0]; bb=B['wb' if m in('M04','M12') else 'bm' if m=='M05' else 'ebb']
    with rasterio.open(f'out/{tag}_depth_ft.tif') as r:
        D=r.read(1); tr=r.transform; sh=D.shape
        bb2=bb.to_crs(r.crs).cx[r.bounds.left:r.bounds.right, r.bounds.bottom:r.bounds.top].copy()
    bb2=bb2[~bb2.index.duplicated()]
    ids=np.arange(1,len(bb2)+1)
    lab=rasterize(zip(bb2.geometry.buffer(10),ids),out_shape=sh,transform=tr,fill=0,dtype='int32',all_touched=True)
    # depth alongside the building: 90th percentile of the 10-ft cells within 10 ft of the footprint (dry = 0), not the
    # single deepest cell - with 1-m lidar a lone pit (window well, stairwell, inlet) would otherwise flag the house
    v=np.nan_to_num(D,nan=0); L=lab.ravel(); sel=L>0; L=L[sel]; V=v.ravel()[sel]
    o=np.lexsort((V,L)); L=L[o]; V=V[o]
    st=np.searchsorted(L,np.arange(1,len(bb2)+1)); en=np.searchsorted(L,np.arange(1,len(bb2)+1),side='right')
    cnt=en-st; idx=np.clip(st+np.floor(0.9*(cnt-1)).astype(int),0,max(len(V)-1,0))
    q=np.where(cnt>0,V[idx] if len(V) else 0,0.0); bb2['d']=q
    hit=bb2[bb2.d>=0.5]
    res[tag]={'bldg_0p5':int(len(hit)),'bldg_2':int((bb2.d>=2).sum()),'by_muni':hit.groupby(mcol).size().sort_values(ascending=False).to_dict()}
    hit[['d',mcol,'geometry']].to_crs(4326).to_file(f'out/{tag}_bldg.geojson')
    print(tag,res[tag])
old=json.load(open('out/bldg.json'));old.update(res);json.dump(old,open('out/bldg.json','w'),indent=1)
