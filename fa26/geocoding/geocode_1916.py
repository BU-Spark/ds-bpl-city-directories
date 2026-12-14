import argparse,csv,hashlib,json,re,time
from pathlib import Path
from collections import Counter
import requests
p=argparse.ArgumentParser();p.add_argument('--volume',choices=['vol1','vol2'],required=True);p.add_argument('--pilot',action='store_true');a=p.parse_args()
root=Path(__file__).resolve().parents[2]; out=root/'fa26'/'geocoding_output'/a.volume;out.mkdir(parents=True,exist_ok=True)
files=sorted((root/'fa26/results/normalized').glob(a.volume+'-*.csv')); assert files,'No input CSVs found'
neighborhoods='west roxbury|jamaica plain|south boston|east boston|hyde park|dorchester|charlestown|roslindale|roxbury|brighton|allston|mattapan'
def query(s):
 s=' '.join(s.lower().strip().split());s=re.sub(r'^rooms?\s+','',s);s=re.sub(r'\s+(?:room|rooms|suite|floor)\s+\d+.*$','',s);s=s.strip(' ,.;:');
 if not re.match(r'^\d+\s+[a-z]',s):return None
 if re.search(r'\b(?:at|house at)\b',s):return None
 s=re.sub(r'\s+('+neighborhoods+r')$','',s)
 if not re.match(r'^\d+\s+[a-z]',s):return None
 return s
rows=[]; unique={}
for f in files:
 with f.open(encoding='utf-8-sig',newline='') as h:
  for i,r in enumerate(csv.DictReader(h),1):
   r['geocode_record_id']=f'{f.stem}-{i}';rows.append(r)
   for kind in ('Home','Work'):
    q=query(r[kind+' address']);r[kind+'_query']=q or ''
    if q:unique[q]=hashlib.sha256(q.encode()).hexdigest()[:24]
items=sorted(unique.items());print('Records:',len(rows),'Unique queries:',len(items),flush=True)
if a.pilot:items=items[:100]
results={}
for start in range(0,len(items),5000):
 chunk=items[start:start+5000]; key=hashlib.sha256(repr(chunk).encode()).hexdigest()[:16]; inp=out/f'input_{key}.csv'; raw=out/f'result_{key}.csv'
 with inp.open('w',newline='',encoding='utf-8') as h:csv.writer(h).writerows((id,q,'Boston','MA','') for q,id in chunk)
 expected={id for q,id in chunk}
 def parse(path):
  with path.open(encoding='utf-8-sig',newline='') as h: data=list(csv.reader(h))
  if len(data)!=len(expected) or {r[0] for r in data if len(r)>=3}!=expected:raise ValueError('Incomplete or invalid batch response')
  return data
 for attempt in range(3):
  try:
   if not raw.exists():
    with inp.open('rb') as h: res=requests.post('https://geocoding.geo.census.gov/geocoder/locations/addressbatch',files={'addressFile':h},data={'benchmark':'Public_AR_Current'},timeout=(30,900))
    res.raise_for_status();tmp=raw.with_suffix('.tmp');tmp.write_bytes(res.content);parse(tmp);tmp.replace(raw)
   data=parse(raw);break
  except (requests.RequestException,ValueError) as e:
   print('Batch error:',e,flush=True);raw.unlink(missing_ok=True);time.sleep(10*(attempt+1))
 else:continue
 for r in data:results[r[0]]=r
 print('Completed',start+len(chunk),'/',len(items),flush=True)
if a.pilot:
 print(Counter(r[2] for r in results.values()));print('Inspect result CSV in',out);raise SystemExit
fields=['status','match_type','matched_address','latitude','longitude','tigerline_id','confidence','historical_verification']
counts=Counter(); failures=[]; geo=out/'addresses.geojson'
with geo.open('w',encoding='utf-8') as g:
 g.write('{"type":"FeatureCollection","features":[');first=True
 for r in rows:
  for kind in ('Home','Work'):
   q=r[kind+'_query'];raw=r[kind+' address'];v={k:'' for k in fields};v['status']='missing' if not raw.strip() else 'insufficient_address';v['historical_verification']='not_verified'
   if q:
    rr=results.get(unique[q]);v['status']='request_failed' if rr is None else rr[2];
    if rr and len(rr)>5 and rr[2].lower()=='match':
     v['match_type']=rr[3];v['matched_address']=rr[4];v['tigerline_id']=rr[6] if len(rr)>6 else '';v['confidence']='candidate_review_required'
     try:
      x,y=map(float,rr[5].split(','));v['longitude']=x;v['latitude']=y
      feature={'type':'Feature','geometry':{'type':'Point','coordinates':[x,y]},'properties':{'record_id':r['geocode_record_id'],'address_type':kind,'query':q,'matched_address':rr[4],'historical_verification':'not_verified'}}
      if not first:g.write(',')
      json.dump(feature,g);first=False
     except ValueError:v['status']='invalid_coordinates'
   counts[(kind,v['status'])]+=1
   if raw.strip() and v['status'].lower()!='match':failures.append({'record_id':r['geocode_record_id'],'address_type':kind,'address':raw,'query':q,'status':v['status']})
   for k,val in v.items():r[kind+'_'+k]=val
 g.write(']}')
def write(name,data,cols):
 with (out/name).open('w',newline='',encoding='utf-8-sig') as h:w=csv.DictWriter(h,fieldnames=cols);w.writeheader();w.writerows(data)
write(a.volume+'_geocoded.csv',rows,list(rows[0]));write('unmatched.csv',failures,['record_id','address_type','address','query','status']);write('summary.csv',[{'address_type':k[0],'status':k[1],'count':v} for k,v in counts.items()],['address_type','status','count']);print(counts)
