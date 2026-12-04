"""Generate Volume 2 visualizations from the final SAM output; no geocoding calls."""
import argparse,json,csv
from pathlib import Path
from collections import Counter
import folium
from folium.plugins import HeatMap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
p=argparse.ArgumentParser(); p.add_argument('--input',type=Path,default=Path(__file__).resolve().parents[2]/'fa26/geocoding_output/vol2_sam'); p.add_argument('--output',type=Path); a=p.parse_args(); out=a.output or a.input/'maps';out.mkdir(parents=True,exist_ok=True)
features=json.loads((a.input/'addresses_final.geojson').read_text(encoding='utf-8'))['features']
points={k:Counter() for k in ('Home','Work')}; sources=Counter(); occupations=Counter()
for f in features:
    x,y=f['geometry']['coordinates']; q=f['properties']; k=q['address_type']; points[k][(y,x)]+=1; sources[q['source']]+=1
    if k=='Work' and q.get('occupation','').strip(): occupations[q['occupation']]+=1
m=folium.Map(location=[42.35,-71.07],zoom_start=12,tiles='OpenStreetMap')
for k in points:
    layer=folium.FeatureGroup(name=f'{k} — {sum(points[k].values()):,} candidate entries',show=k=='Home'); HeatMap([[y,x,n] for (y,x),n in points[k].items()],radius=12,blur=15).add_to(layer);layer.add_to(m)
folium.LayerControl(collapsed=False).add_to(m)
m.get_root().html.add_child(folium.Element('<div style="position:fixed;bottom:25px;left:15px;z-index:9999;background:white;color:black;padding:12px;max-width:320px;font:14px Arial"><b>1916 Boston City Directory | Volume 2</b><br>Modern candidate locations, not individually historically verified. Heat intensity represents address entries, including repeated locations.</div>'))
m.save(str(out/'interactive_map.html'))
for k,name in [('Home','residential'),('Work','workplace')]:
    xy=np.array([(x,y,n) for (y,x),n in points[k].items()]); fig,ax=plt.subplots(figsize=(9,8)); h=ax.hexbin(xy[:,0],xy[:,1],C=xy[:,2],reduce_C_function=np.sum,gridsize=85,bins='log',mincnt=1);fig.colorbar(h,ax=ax,label='Address entries per cell (log scale)');ax.set(title=f'1916 Boston directory | {name.title()} candidate density',xlabel='Longitude',ylabel='Latitude');ax.set_aspect(1/np.cos(np.deg2rad(42.35)));fig.text(.1,.02,'Coordinate grid, no basemap. Modern candidate locations; historical accuracy not established.',fontsize=9);fig.tight_layout(rect=(0,.05,1,1));fig.savefig(out/f'{name}_density.png',dpi=160);plt.close(fig)
def bars(counter,title,name,label):
    items=counter.most_common(15)[::-1];fig,ax=plt.subplots(figsize=(10,7));ax.barh([x[0] for x in items],[x[1] for x in items]);ax.set(title=title,xlabel=label);fig.tight_layout();fig.savefig(out/name,dpi=160);plt.close(fig)
bars(occupations,'Most frequent historical occupations | geocoded workplace entries','occupation_distribution.png','Workplace address entries')
bars(sources,'Final candidate locations by geocoding source','geocoding_sources.png','Address entries')
with (a.input/'summary.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
status=Counter()
for r in rows:status[r['status']]+=int(r['count'])
bars(Counter({k:v for k,v in status.items() if k!='missing'}),'Outcomes for nonempty address entries','geocoding_coverage.png','Address entries')
print('Candidate entries:',sum(sources.values()),'Maps saved to',out)
