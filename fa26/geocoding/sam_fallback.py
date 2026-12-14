"""Boston SAM modern address-point fallback; preserves Census results."""
import csv,json,re,argparse
from pathlib import Path
from collections import defaultdict,Counter
import requests
from reconcile_geocoding import ROOT,HOODS,SUFFIX,distance,point,ALIASES
URL='https://gis.boston.gov/arcgis/rest/services/SAM/Live_SAM_Address/MapServer/1/query'
OUT=ROOT/'vol2_sam'; CACHE=OUT/'sam_pages'
TOWNS=set('cambridge brookline somerville medford malden everett chelsea revere winthrop quincy milton newton watertown waltham belmont arlington melrose dedham needham lynn salem braintree weymouth swampscott beverly'.split())
def canon(s):
 t=re.findall(r'[a-z0-9]+',s.lower()); return ' '.join(ALIASES.get(x,x) if x not in ('n','s','e','w') or (i==0 and len(t)>1) else x for i,x in enumerate(t))
def parse(s):
 s=' '.join(s.lower().split()).strip(' ,.;'); s=re.sub(r'^rooms?\s+','',s)
 s=re.sub(r'\s+(?:rooms?|suite|floor)\s+\d+$','',s)
 city='boston'
 for loc in sorted(HOODS|TOWNS|{'boston'},key=len,reverse=True):
  if s.endswith(' '+loc): s=s[:-len(loc)].strip(' ,'); city=loc; break
 if city in TOWNS or re.search(r'\b(and|at|corner|cor)\b',s):return None
 m=re.fullmatch(r'([1-9]\d*)\s+([a-z][a-z .\'-]*)',s)
 if not m:return None
 street=canon(m[2]); explicit=street.split()[-1] in SUFFIX
 if len(street)==1 and city!='south boston':return None
 return m[1],street,city,explicit

def get(params):
 r=requests.get(URL,params={'f':'json',**params},timeout=120);r.raise_for_status(); d=r.json()
 if 'error' in d:raise RuntimeError(d['error'])
 return d

def load():
 CACHE.mkdir(parents=True,exist_ok=True)
 manifest=CACHE/'ids.json'
 if not manifest.exists():manifest.write_text(json.dumps(sorted(get({'where':'1=1','returnIdsOnly':'true'})['objectIds'])))
 ids=json.loads(manifest.read_text()); idx=defaultdict(set)
 for i in range(0,len(ids),100):
  chunk=ids[i:i+100]; p=CACHE/f'{i}.json'
  if not p.exists():
   d=get({'objectIds':','.join(map(str,chunk)),'outFields':'objectid,street_number,full_street_name,mailing_neighborhood,unit','returnGeometry':'true','outSR':4326});
   if {f['attributes']['objectid'] for f in d['features']}!=set(chunk):raise RuntimeError('Incomplete SAM page')
   p.write_text(json.dumps(d))
  d=json.loads(p.read_text())
  for f in d['features']:
   a=f['attributes']; g=f.get('geometry') or {}; n=str(a.get('street_number') or '').strip(); street=canon(a.get('full_street_name') or ''); hood=(a.get('mailing_neighborhood') or '').lower().strip()
   if a.get('unit') or not n.isdigit() or not street or not (-71.3<g.get('x',0)<-70.9 and 42.2<g.get('y',0)<42.5):continue
   val=(street,hood,round(g['x'],7),round(g['y'],7));idx[n,street].add(val)
   if street.split()[-1] in SUFFIX and len(street.split())>1:idx[n,street.rsplit(' ',1)[0]].add(val)
  if i%10000==0:print('SAM records loaded:',min(i+100,len(ids)),'/',len(ids),flush=True)
 return idx

def match(q,idx):
 if not q:return None
 n,s,city,explicit=q; vals=idx.get((n,s),set()); vals={v for v in vals if (not explicit or v[0]==s) and (city=='boston' or v[1]==city)}
 return next(iter(vals)) if len(vals)==1 else None

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--pilot',action='store_true');args=ap.parse_args();idx=load(); counts=Counter(); features=[]; unresolved=[]
 src=ROOT/'vol2_reconciled/vol2_geocoded_reconciled.csv'; dest=OUT/('pilot.csv' if args.pilot else 'vol2_geocoded_final.csv')
 with src.open(encoding='utf-8-sig',newline='') as f,dest.open('w',encoding='utf-8-sig',newline='') as g:
  rd=csv.DictReader(f); fields=['status','source','confidence','longitude','latitude','matched_address','historical_verification']; wr=csv.DictWriter(g,fieldnames=rd.fieldnames+[k+'_delivery_'+s for k in ('Home','Work') for s in fields]);wr.writeheader()
  for i,r in enumerate(rd):
   if args.pilot and i>=1000:break
   for k in ('Home','Work'):
    p=k+'_final_'; v={s:r[p+s] for s in fields}; q=parse(r[k+' address']); m=match(q,idx) if v['status'] not in ('missing','candidate_match','review_coordinate_conflict') else None
    if m:
     street,hood,x,y=m; old=point(r,k+'_') if r[k+'_status']=='Match' else None
     if old is None or distance(old,(x,y))<=50:
      v.update(status='candidate_match',source='Boston_SAM',confidence='sam_unique_modern_address',longitude=x,latitude=y,matched_address=f'{q[0]} {street}, {hood}, MA')
    r.update({k+'_delivery_'+s:t for s,t in v.items()});counts[k,v['status'],v['source']]+=1
    if v['status']=='candidate_match':features.append({'type':'Feature','geometry':{'type':'Point','coordinates':[float(v['longitude']),float(v['latitude'])]},'properties':{'record_id':r['geocode_record_id'],'address_type':k,'occupation':r['Occupation'],'source':v['source'],'confidence':v['confidence'],'historical_verification':'not_verified'}})
    elif v['status']!='missing':unresolved.append({'record_id':r['geocode_record_id'],'address_type':k,'address':r[k+' address'],'status':v['status']})
   wr.writerow(r)
 print('Candidate points:',len(features),'Unresolved:',len(unresolved));print(counts)
 if not args.pilot:
  (OUT/'addresses_final.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8')
  for name,rows,cols in [('summary.csv',[dict(address_type=k,status=s,source=t,count=n) for (k,s,t),n in sorted(counts.items())],['address_type','status','source','count']),('unresolved.csv',unresolved,['record_id','address_type','address','status'])]:
   with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
