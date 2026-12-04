import argparse,csv,re,json,hashlib,random,time,math
from pathlib import Path
from collections import Counter
import requests
P=argparse.ArgumentParser(); P.add_argument('--pilot',action='store_true'); A=P.parse_args()
root=Path(__file__).resolve().parents[2]/'fa26/geocoding_output'; out=root/'vol2_improved'; out.mkdir(exist_ok=True)
source=root/'vol2/vol2_geocoded.csv'
with source.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
localities='west roxbury|jamaica plain|south boston|east boston|hyde park|dorchester|charlestown|roslindale|roxbury|brighton|allston|mattapan|cambridge|brookline|somerville|medford|malden|everett|chelsea|revere|winthrop|quincy|milton|newton|watertown|waltham|belmont|arlington|melrose|dedham|needham|lynn|salem|braintree|weymouth|swampscott|beverly|boston'
hoods=set(localities.split('|')[:12]); suffix={'st':'street','ave':'avenue','av':'avenue','pl':'place','ct':'court','rd':'road','sq':'square','ter':'terrace','pk':'park','blvd':'boulevard','ln':'lane','cir':'circle','dr':'drive'}
def canon(s):
 t=re.findall(r'[a-z0-9]+',s.lower()); return ' '.join(suffix.get(x,x) for x in t)
def prepare(raw):
 s=' '.join(raw.lower().split()).strip(' ,.;'); s=re.sub(r'^rooms?\s+','',s)
 if not s:return None,'missing'
 if re.search(r'\b(and|at|corner|cor)\b|\d\s*[-/]\s*\d',s):return None,'complex_address'
 s=re.sub(r'\s+(?:rooms?|suite|floor)\s+\d+.*$','',s)
 m=re.search(r'(?:,?\s+)('+localities+r')$',s); city=m[1] if m else 'boston'; s=s[:m.start()].strip(' ,') if m else s
 if not re.fullmatch(r'[1-9]\d*\s+[a-z][a-z .\'-]*',s):return None,'insufficient_address'
 street=canon(s); tokens=street.split(); explicit=tokens[-1] in set(suffix.values())|{'row','way','walk','parkway','alley','lane','highway'}
 if not explicit:
  if len(tokens[-1])==1 and not (city=='south boston' and tokens[-1] in 'abcdefghijklmno'):return None,'insufficient_address'
  street+=' street'
 return (street,city,explicit),'ready'
keys={}; entries=[]
for r in rows:
 for k in ('Home','Work'):
  q,status=prepare(r[k+' address']); entries.append((r,k,q,status))
  if q:keys[q[:2]]=hashlib.sha256(repr(q[:2]).encode()).hexdigest()[:24]
items=sorted(keys.items()); print('Records:',len(rows),'Unique revised queries:',len(items),flush=True)
if A.pilot:items=random.Random(1916).sample(items,min(500,len(items)))
results={}
for i in range(0,len(items),5000):
 chunk=items[i:i+5000]; tag=hashlib.sha256(repr(chunk).encode()).hexdigest()[:16]; inp=out/f'input_{tag}.csv'; raw=out/f'result_{tag}.csv'
 with inp.open('w',newline='',encoding='utf-8') as f:csv.writer(f).writerows((id,q[0],q[1],'MA','') for q,id in chunk)
 expected={id for q,id in chunk}
 for attempt in range(3):
  try:
   if not raw.exists():
    with inp.open('rb') as f:res=requests.post('https://geocoding.geo.census.gov/geocoder/locations/addressbatch',files={'addressFile':f},data={'benchmark':'Public_AR_Current'},timeout=(30,900))
    res.raise_for_status(); raw.write_bytes(res.content)
   with raw.open(encoding='utf-8-sig',newline='') as f:data=list(csv.reader(f))
   if len(data)!=len(expected) or {r[0] for r in data if len(r)>=3}!=expected:raise ValueError('Invalid response')
   break
  except (ValueError,requests.RequestException) as e:
   raw.unlink(missing_ok=True); print(e,flush=True);time.sleep(10*(attempt+1))
 else:raise SystemExit('Batch failed; rerun to resume cached batches')
 results.update((r[0],r) for r in data);print('Completed',i+len(chunk),'/',len(items),flush=True)
def assess(q,rr):
 if not rr:return 'request_failed',None
 if rr[2]!='Match':return rr[2],None
 try:
  parts=rr[4].split(','); x,y=map(float,rr[5].split(',')); city=parts[1].strip().lower(); expected=q[1]
  if canon(parts[0])!=q[0] or (city!=expected and not(expected in hoods and city=='boston')) or not(-74<x<-69 and 41<y<43):return 'review_mismatch',None
  return 'Match',(x,y)
 except (ValueError,IndexError):return 'invalid_response',None
if A.pilot:
 print('API outcomes:',Counter(r[2] for r in results.values()));print('Strict candidate outcomes:',Counter(assess((*q,True),results[id])[0] for q,id in items));raise SystemExit
counts=Counter(); transitions=Counter(); failures=[]; features=[]
for r,k,q,status in entries:
 old=r[k+'_status']; rr=results.get(keys[q[:2]]) if q else None; xy=None
 if q:status,xy=assess(q,rr)
 v={'status':status,'query':q[0] if q else '', 'city':q[1] if q else '', 'matched_address':rr[4] if rr and len(rr)>4 else '', 'match_type':rr[3] if rr and len(rr)>3 else '', 'longitude':'','latitude':'','confidence':'','historical_verification':'not_verified'}
 if xy:
  v.update(longitude=xy[0],latitude=xy[1],confidence='explicit_suffix_candidate' if q[2] else 'inferred_suffix_candidate');features.append({'type':'Feature','geometry':{'type':'Point','coordinates':xy},'properties':{'record_id':r['geocode_record_id'],'address_type':k,'occupation':r['Occupation'],'confidence':v['confidence']}})
 elif status!='missing':failures.append({'record_id':r['geocode_record_id'],'address_type':k,'address':r[k+' address'],'status':status})
 for field,val in v.items():r[k+'_v2_'+field]=val
 counts[k,status]+=1;transitions[k,old,status]+=1
def write(name,data,fields):
 with (out/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
write('vol2_geocoded_improved.csv',rows,list(rows[0]));write('unmatched_v2.csv',failures,['record_id','address_type','address','status']);write('comparison.csv',[dict(address_type=k,first_pass=o,second_pass=s,count=n) for (k,o,s),n in transitions.items()],['address_type','first_pass','second_pass','count']);(out/'addresses_v2.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8');print(counts)
