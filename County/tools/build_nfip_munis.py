"""Build County/data/nfip_munis.geojson: FEMA NFIP claims and multiple-loss properties summarized by Chester County municipality.
Inputs (OpenFEMA, redacted): NfipClaims v3 and NfipMultipleLossProperties v1 pulled for countyCode 42029 -> nfip_claims.json, nfip_multiloss.json.
Usage: python3 build_nfip_munis.py <claims.json> <multiloss.json> <munis.gpkg> <out.geojson>"""
import json, collections, re, sys
import geopandas as gpd
cf, mf, gf, out = sys.argv[1:5]
g = gpd.read_file(gf).to_crs(4326)
c = json.load(open(cf)); m = json.load(open(mf))
def norm(s):
    s = (s or '').upper().replace(',', '')
    s = re.sub(r'\b(TOWNSHIP|BOROUGH|CITY|TWP) OF\b', '', s); s = re.sub(r'\b(TOWNSHIP|BOROUGH|CITY|TWP)\b', '', s)
    return re.sub(r'\s+', ' ', s).strip()
key = {norm(r.MUNI_NAME): r.MUNI_NAME for r in g.itertuples()}
paid = lambda x: sum((x.get(k) or 0) for k in ('amountPaidOnBuildingClaim', 'amountPaidOnContentsClaim', 'amountPaidOnIncreasedCostOfComplianceClaim'))
blank = lambda: dict(claims=0, paid=0.0, ida_claims=0, ida_paid=0.0, rl=0, srl=0, rl_mitigated=0, last_year=0, top_years={})
S = collections.defaultdict(blank); yrs = collections.defaultdict(collections.Counter); un = collections.Counter()
for x in c:
    if x['countyCode'] != '42029': continue
    k = key.get(norm(x.get('nfipCommunityName')))
    if not k: un[x.get('nfipCommunityName')] += 1; continue
    s = S[k]; s['claims'] += 1; s['paid'] += paid(x); s['last_year'] = max(s['last_year'], x['yearOfLoss'] or 0); yrs[k][x['yearOfLoss']] += 1
    if (x.get('dateOfLoss') or '').startswith(('2021-09-01', '2021-09-02')): s['ida_claims'] += 1; s['ida_paid'] += paid(x)
for x in m:
    if x['fipsCountyCode'] != '42029': continue
    k = key.get(norm(x['communityName']))
    if not k: un['multiloss: ' + x['communityName']] += 1; continue
    s = S[k]; s['rl'] += 1; s['srl'] += bool(x.get('nfipSrl') or x.get('fmaSrl')); s['rl_mitigated'] += bool(x.get('mitigatedIndicator'))
print('not matched to a Chester County municipality:', un.most_common(8))
for k in S: S[k]['by_year'] = {str(a): b for a, b in sorted(yrs[k].items())}; S[k]['top_years'] = {str(a): b for a, b in yrs[k].most_common(3)}; S[k]['paid'] = round(S[k]['paid']); S[k]['ida_paid'] = round(S[k]['ida_paid'])
g['geometry'] = g.geometry.simplify(0.0004)
feats = []
for r in g.itertuples():
    p = {'name': r.MUNI_NAME, 'type': r.MUNI_TYPE}; p.update(S.get(r.MUNI_NAME, blank()))
    feats.append({'type': 'Feature', 'properties': p, 'geometry': json.loads(gpd.GeoSeries([r.geometry]).to_json())['features'][0]['geometry']})
asof = max((x.get('asOfDate') or '') for x in m)[:10] if m else ''
fc = {'type': 'FeatureCollection', 'meta': {'source': 'FEMA OpenFEMA NfipClaims (v3) and NfipMultipleLossProperties (v1), redacted; Chester County, PA', 'as_of': asof,
      'note': 'Insured (NFIP) losses only, so uninsured damage is not counted. Claims are assigned to the NFIP community on the claim. Repetitive-loss (RL) and severe repetitive-loss (SRL) counts and the mitigated flag are as FEMA reports them.'}, 'features': feats}
s = re.sub(r'(\d+\.\d{5})\d+', r'\1', json.dumps(fc, separators=(',', ':')))
open(out, 'w').write(s); print(out, len(s) // 1024, 'KB;', sum(f['properties']['claims'] for f in feats), 'claims matched')
