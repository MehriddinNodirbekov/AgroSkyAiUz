"""Muammolar xaritasi (Leaflet): sun'iy yo'ldosh / gibrid / relyef / oddiy qatlamlar,
muammo turlari bo'yicha yoqib-o'chiriladigan bo'limlar, uchish yo'li va rasm ko'rinishli belgilar.
Fon xaritasi internet talab qiladi."""
import base64
import json
from pathlib import Path

import cv2

from .io_utils import imread_u
from .problems import CATS


def _hex(key):
    b, g, r = CATS[key][1]
    return f"#{r:02x}{g:02x}{b:02x}"


def _thumb(path, w=180):
    img = imread_u(path)
    if img is None:
        return None
    h = max(1, int(img.shape[0] * w / img.shape[1]))
    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode() if ok else None


_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
html,body,#map{height:100%;margin:0}body{font-family:'Segoe UI',Arial,sans-serif}
.legend{background:rgba(255,255,255,.93);padding:8px 11px;border-radius:12px;font-size:12px;line-height:1.55;box-shadow:0 2px 12px rgba(0,0,0,.28);color:#222}
.legend b{display:block;margin-bottom:2px}
.legend i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px;border:1.5px solid #fff;box-shadow:0 0 0 1px rgba(0,0,0,.3)}
.pop img{width:180px;border-radius:8px;display:block;margin-bottom:5px}
.leaflet-control-layers{border-radius:12px !important;box-shadow:0 2px 12px rgba(0,0,0,.28) !important}
#err{padding:24px;font-size:14px;color:#444}
</style></head><body><div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const DATA=__DATA__, L10N=__L10N__, COLORS=__COLORS__, ORDER=__ORDER__;
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function start(){
  if(typeof L==='undefined'){document.body.innerHTML='<div id="err">'+esc(L10N.offline)+'</div>';return;}
  const map=L.map('map',{zoomControl:true,maxZoom:21});
  const E='https://server.arcgisonline.com/ArcGIS/rest/services/';
  const imagery=()=>L.tileLayer(E+'World_Imagery/MapServer/tile/{z}/{y}/{x}',{maxNativeZoom:18,maxZoom:21,attribution:'Imagery &copy; Esri, Maxar, Earthstar Geographics'});
  const places=L.tileLayer(E+'Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}',{maxNativeZoom:18,maxZoom:21});
  const hybrid=L.layerGroup([imagery(),places]);
  const sat=imagery();
  const relief=L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{subdomains:'abc',maxNativeZoom:17,maxZoom:21,attribution:'&copy; OpenTopoMap (CC-BY-SA), &copy; OpenStreetMap'});
  const plain=L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxNativeZoom:19,maxZoom:21,attribution:'&copy; OpenStreetMap contributors'});
  const base={};
  base['\\u{1F6F0}\\uFE0F '+L10N.hybrid]=hybrid; base['\\u{1F30D} '+L10N.sat]=sat;
  base['\\u26F0\\uFE0F '+L10N.relief]=relief; base['\\u{1F5FA}\\uFE0F '+L10N.plain]=plain;
  hybrid.addTo(map);

  const groups={}, over={}, counts={}, all=[];
  ORDER.forEach(k=>{groups[k]=L.layerGroup(); counts[k]=0;});
  DATA.forEach(p=>{
    const ok=(p.key==='muammosiz'||p.key==='sifatsiz');
    const m=L.circleMarker([p.lat,p.lon],{radius:ok?6:10,color:'#fff',weight:2,fillColor:COLORS[p.key],fillOpacity:ok?.75:.95});
    m.bindPopup('<div class="pop">'+(p.img?'<img src="'+p.img+'">':'')+'<b>'+esc(p.file)+'</b><br>'+esc(L10N['cat_'+p.key])+
      (p.pct>0?' &mdash; '+p.pct+'%':'')+'<br><small>'+p.lat.toFixed(6)+', '+p.lon.toFixed(6)+'</small></div>',{maxWidth:210});
    groups[p.key].addLayer(m); counts[p.key]++; all.push([p.lat,p.lon]);
  });
  ORDER.forEach(k=>{ if(counts[k]){ groups[k].addTo(map); over['<i style="display:inline-block;width:10px;height:10px;border-radius:50%;background:'+COLORS[k]+';margin-right:5px"></i>'+esc(L10N['cat_'+k])+' ('+counts[k]+')']=groups[k]; }});
  if(all.length>1){ const path=L.polyline(all,{color:'#ffffff',weight:3,opacity:.85,dashArray:'6 8'}).addTo(map);
    over['\\u2708\\uFE0F '+esc(L10N.path)]=path; }
  L.control.layers(base,over,{collapsed:window.innerWidth<520,position:'topright'}).addTo(map);
  L.control.scale({imperial:false}).addTo(map);
  const lg=L.control({position:'bottomleft'});
  lg.onAdd=function(){const d=L.DomUtil.create('div','legend');
    d.innerHTML='<b>'+esc(L10N.legend)+'</b>'+ORDER.filter(k=>counts[k]).map(k=>'<div><i style="background:'+COLORS[k]+'"></i>'+esc(L10N['cat_'+k])+' &middot; '+counts[k]+'</div>').join('');return d;};
  lg.addTo(map);
  if(all.length===1){map.setView(all[0],17);} else {map.fitBounds(L.latLngBounds(all).pad(0.25),{maxZoom:18});}
}
if(typeof L==='undefined'){
  const s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js';
  s.onload=start;s.onerror=start;document.head.appendChild(s);
}else{start();}
</script></body></html>"""


def build_map_html(rows, out_dir, labels, max_points=300):
    """rows: lat/lon bor qatorlar (field_scan natijasi). labels: tarjima lug'ati."""
    out_dir = Path(out_dir)
    pts = [r for r in rows if r.get("lat") is not None and r.get("lon") is not None][:max_points]
    data = [{"lat": float(r["lat"]), "lon": float(r["lon"]), "key": r["key"], "file": r["file"],
             "pct": float(r.get("problem_pct") or 0), "img": _thumb(out_dir / r["saved_as"])} for r in pts]
    dump = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    return (_HTML.replace("__DATA__", dump(data)).replace("__L10N__", dump(labels))
            .replace("__COLORS__", dump({k: _hex(k) for k in CATS})).replace("__ORDER__", dump(list(CATS))))
