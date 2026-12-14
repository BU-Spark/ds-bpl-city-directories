"""Conservative reconciliation of Volume 2 Census candidates; no network calls."""
import csv, json, math, re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]/'fa26/geocoding_output'
SRC=ROOT/'vol2_improved/vol2_geocoded_improved.csv'
OUT=ROOT/'vol2_reconciled'
ALIASES=dict(st='street',av='avenue',ave='avenue',pl='place',ct='court',rd='road',sq='square',ter='terrace',pk='park',blvd='boulevard',ln='lane',cir='circle',dr='drive',n='north',s='south',e='east',w='west',first='1st',second='2nd',third='3rd',fourth='4th',fifth='5th',sixth='6th',seventh='7th',eighth='8th',ninth='9th',tenth='10th')
HOODS=set('west roxbury|jamaica plain|south boston|east boston|hyde park|dorchester|charlestown|roslindale|roxbury|brighton|allston|mattapan'.split('|'))
SUFFIX=set('street avenue place court road square terrace park boulevard lane circle drive row way walk parkway alley highway'.split())
def canon(s):
    tokens=re.findall(r'[a-z0-9]+',s.lower()); return ' '.join(ALIASES.get(t,t) for t in tokens)
def point(r,p):
    try:
        x,y=float(r[p+'longitude']),float(r[p+'latitude'])
        return (x,y) if -74<x<-69 and 41<y<43 else None
    except (ValueError,KeyError,TypeError): return None
def distance(a,b):
    x,y=map(math.radians,a); X,Y=map(math.radians,b)
    h=math.sin((Y-y)/2)**2+math.cos(y)*math.cos(Y)*math.sin((X-x)/2)**2
    return 12742000*math.asin(min(1,math.sqrt(h)))
def consistent(r,k,p):
    q=canon(r[k+'_v2_query']); city=r[k+'_v2_city'].lower().strip(); parts=r[p+'matched_address'].split(',')
    if not q or not city or len(parts)<3: return False
    actual=canon(parts[0]); locality=parts[1].lower().strip()
    if not (locality==city or city in HOODS and locality=='boston'): return False
    if not re.match(r'^\d+\s',q): return False
    return actual==q

def choose(r,k):
    p=k+'_'; v=k+'_v2_'; raw=r[k+' address'].strip()
    a=point(r,p) if r[p+'status']=='Match' else None
    b=point(r,v) if r[v+'status']=='Match' else None
    d=distance(a,b) if a and b else None
    if not raw: return 'missing','','',None,d
    if a and b and d>50: return 'review_coordinate_conflict','','',None,d
    if b and consistent(r,k,v):
        return 'candidate_match','pass2','agreement_candidate' if a else r[v+'confidence'] or 'pass2_candidate',b,d
    if a and not b and r[v+'status']=='review_mismatch' and consistent(r,k,p) and r[p+'match_type'].lower()=='exact':
        return 'candidate_match','pass1','rechecked_pass1_candidate',a,d
    if a or b: return 'review_candidate','','',None,d
    return ('insufficient_address' if r[v+'status']=='missing' else r[v+'status']),'','',None,d

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    counts=Counter(); features=[]; failures=[]; seen=set()
    fields=['status','source','confidence','longitude','latitude','matched_address','pass_distance_m','historical_verification']
    with SRC.open(encoding='utf-8-sig',newline='') as f, (OUT/'vol2_geocoded_reconciled.csv').open('w',encoding='utf-8-sig',newline='') as g:
        reader=csv.DictReader(f); writer=csv.DictWriter(g,fieldnames=reader.fieldnames+[k+'_final_'+s for k in ('Home','Work') for s in fields]); writer.writeheader()
        for r in reader:
            rid=r['geocode_record_id']; assert rid not in seen, rid; seen.add(rid)
            for k in ('Home','Work'):
                status,source,confidence,xy,d=choose(r,k); counts[k,status]+=1
                p=k+('_v2_' if source=='pass2' else '_')
                v=dict(status=status,source=source,confidence=confidence,longitude=xy[0] if xy else '',latitude=xy[1] if xy else '',matched_address=r[p+'matched_address'] if xy else '',pass_distance_m=round(d,2) if d is not None else '',historical_verification='not_verified')
                r.update({k+'_final_'+s:t for s,t in v.items()})
                if xy: features.append(dict(type='Feature',geometry=dict(type='Point',coordinates=xy),properties=dict(record_id=rid,address_type=k,occupation=r['Occupation'],confidence=confidence,source=source,historical_verification='not_verified')))
                elif status!='missing': failures.append(dict(record_id=rid,address_type=k,address=r[k+' address'],status=status,pass1_status=r[k+'_status'],pass2_status=r[k+'_v2_status'],pass_distance_m=v['pass_distance_m']))
            writer.writerow(r)
    assert sum(counts.values())==2*len(seen)
    assert len(features)==sum(n for (k,s),n in counts.items() if s=='candidate_match')
    def write(name,rows,fields):
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    write('unresolved.csv',failures,['record_id','address_type','address','status','pass1_status','pass2_status','pass_distance_m'])
    write('summary.csv',[dict(address_type=k,status=s,count=n) for (k,s),n in sorted(counts.items())],['address_type','status','count'])
    (OUT/'addresses_reconciled.geojson').write_text(json.dumps(dict(type='FeatureCollection',features=features)),encoding='utf-8')
    print('Records:',len(seen),'Candidate features:',len(features),'Unresolved nonempty:',len(failures));print(counts)
if __name__=='__main__': main()
