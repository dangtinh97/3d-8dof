"""Finalize user-specified spider leg thicknesses on active Draft.
Restore 0.1 mm Tibia material from exact pre-thinning BRep, narrow rear cheek,
and retain the strengthened removable Coxa cap.
"""
import FreeCAD as A,Part,Mesh,MeshPart,Import,json,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H/'Print_Draft';V=A.Vector;Z=V(0,0,1)
path=H/'Draft.FCStd';prior=hashlib.sha256(path.read_bytes()).hexdigest()
d=A.openDocument(str(path));basepath=Path(sys.argv[1])/'Draft.FCStd';src=A.openDocument(str(basepath))
j=json.loads((H/'validation.json').read_text())
pbuild=H/'Draft_horn_build.json';br=json.loads(pbuild.read_text());models=json.loads((H/'Draft_mesh.json').read_text())
assert br.get('coxa_web_and_cap') and not br.get('final_leg_thickness')
assert hashlib.sha256(basepath.read_bytes()).hexdigest()==br['tibia_web_35mm']['prior_cad_sha256']
def poly(pts,extr):return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(extr)
def one(s,name):
 q=s.removeSplitter();assert q.isValid() and len(q.Solids)==1,name;return q
def bb(s,t):
 a=s.BoundBox;b=t.BoundBox
 return all(min(getattr(a,k+'Max'),getattr(b,k+'Max'))-max(getattr(a,k+'Min'),getattr(b,k+'Min'))>1e-6 for k in 'XYZ')
def coll(s,t):return s.common(t).Volume if bb(s,t) else 0.
def export(s,file,axis):
 q=s.copy()
 if axis is not None:q.rotate(V(),axis.cross(Z),-90)
 b=q.BoundBox;q.translate(V(-b.XMin,-b.YMin,-b.ZMin))
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 m.write(str(file));m=Mesh.Mesh(str(file));assert m.isSolid() and len(m.getSeparateComponents())==1
 return dict(file=file.name,facets=m.CountFacets,size_mm=[round(x,2) for x in (b.XLength,b.YLength,b.ZLength)],closed=True,components=1,volume_error_percent=round(abs(m.Volume-s.Volume)/s.Volume*100,4))
rows=[];prepared=[]
for l in j['legs']:
 tag=l['leg'];p=V(*l['hip']);r=V(*l['knee'])-p;r.normalize();a=Z.cross(r)
 o=d.getObject(tag+'Coxa');s=o.Shape
 # Upper disk: mouth datum 14, floor 16, new outer face 17.5.
 # Smoothly ramp from that face to previously requested 3.6mm web.
 toptrim=poly([p+r*x+Z*z-a*40 for x,z in ((-30,17.5),(13,17.5),(15.8,18.1),(15.8,25),(-30,25))],a*80)
 # Rear cheek: maintain original inner plane -11.5; 2.8mm flat through x=20.5.
 # Taper the root to the unchanged upright through x=23.5.
 reartrim=poly([p+r*x+Z*z-a*40 for x,z in ((-30,-14.3),(20.5,-14.3),(23.5,-15.1),(23.5,-25),(-30,-25))],a*80)
 q=one(s.cut(toptrim).cut(reartrim),o.Name)
 # Narrow rounded free head, reference duck's tapered guide approach. Retain
 # the existing actual cable cut, by intersection (not filling any void).
 # R6 tip, taper from width12 to unchanged root at x=20.5.
 rearbase=p-Z*14.301
 tip=Part.makeCylinder(6,2.802,rearbase,Z)
 stem=poly([rearbase+r*x+a*y for x,y in ((0,-6),(7,-6.5),(14,-8.8),(20.5,-9.5),(30,-9.5),(30,9.5),(20.5,9.5),(14,8.8),(7,6.5),(0,6))],Z*2.802)
 keep=tip.fuse(stem).removeSplitter()
 zone=poly([rearbase+r*x+a*y for x,y in ((-25,-25),(19,-25),(19,25),(-25,25))],Z*2.802)
 q=one(q.cut(zone.cut(keep)),o.Name)
 assert q.cut(s).Volume<.001 and q.Volume<s.Volume
 # Exact disk wall and floor / unchanged seating area, M3 pattern.
 disk=Part.makeCylinder(13,3.5,p+Z*14,Z)
 assert abs(coll(s,disk)-coll(q,disk))<.001
 forward=q.common(Part.makeCylinder(13,10,p+Z*13,Z))
 assert abs(forward.BoundBox.ZMin-(p.z+14))<1e-5 and abs(forward.BoundBox.ZMax-(p.z+17.5))<1e-5
 # Sample web and rear cheek at solid cross-sections.
 for x,zl,zh,t in ((17,14.5,18.1,3.6),(8,-14.3,-11.5,2.8)):
  b=poly([p+r*xx+a*yy+Z*(zl-.01) for xx,yy in ((x-.1,4),(x+.1,4),(x+.1,5),(x-.1,5))],Z*(t+.02))
  section=q.common(b)
  assert abs(section.BoundBox.ZLength-t)<1e-5,(tag,t,section.BoundBox)
 tipcheck=q.common(poly([p+r*x+a*y-Z*14.31 for x,y in ((-15,-20),(-.001,-20),(-.001,20),(-15,20))],Z*2.82))
 assert tipcheck.Volume>0
 assert all((vx.Point-p).dot(r)**2+(vx.Point-p).dot(a)**2<=36.0002 for vx in tipcheck.Vertexes)
 # Tip cable slot, servo and drive horn remained unchanged geometrically.
 assert coll(q,d.getObject(tag+'1Body').Shape)<.001
 assert coll(q,d.getObject(tag+'1DriveHorn').Shape)<.001
 prepared.append((o,q,None,'Horn disk 3.5 / floor 1.5; web 3.6; rear 2.8 and R6 tapered head.'))
 co=dict(part=o.Name,web_thickness_mm=3.6,disk_outer_thickness_mm=3.5,pocket_depth_mm=2.,pocket_floor_mm=1.5,rear_thickness_mm=2.8,rear_head_diameter_mm=12.,rear_head_previous_diameter_mm=15.,rear_inner_datum_mm=-11.5,rear_root_taper_radial_mm=[20.5,23.5],old_intermediate_volume_cm3=round(s.Volume/1000,6),new_volume_cm3=round(q.Volume/1000,6))
 # Tibia restore precisely from original pre-thinning BRep, with symmetric +0.05 each side.
 # Preserve the full pad and original midplane, holes and outline.
 k=next(k for k in j['joints'] if k['name']==tag+'_pitch');pc=V(*k['p']);axis=V(*k['axis'])
 t=d.getObject(tag+'Tibia');old=t.Shape;original=src.getObject(tag+'Tibia').Shape
 prof=[(14.,0.),(14.,14.5),(14.5,14.5),(15.95,25.),(15.95,100.),(19.55,100.),(19.55,25.),(21.,14.5),(21.,0.)]
 pts=[pc+axis*x+r*y for x,y in prof];en=one(Part.Face(Part.makePolygon(pts+[pts[0]])).revolve(pc,axis,360),tag+' envelope')
 tq=one(original.common(en),t.Name)
 assert old.cut(tq).Volume<.001 and tq.Volume>old.Volume
 assert tq.cut(original).Volume<.001
 root=Part.makeCylinder(14.499,7.2,pc+axis*13.9,axis)
 assert abs(coll(original,root)-coll(tq,root))<.001
 mid=Part.makeCylinder(100,3.6,pc+axis*15.95,axis)
 assert abs(coll(original,mid)-coll(tq,mid))<.001
 assert abs(tq.BoundBox.ZMin-old.BoundBox.ZMin)<.001
 outer=Part.makeCylinder(100,7.2,pc+axis*13.9,axis).cut(Part.makeCylinder(25,7.2,pc+axis*13.9,axis))
 hh=[(v.Point-pc).dot(axis) for v in tq.common(outer).Vertexes];assert abs(max(hh)-min(hh)-3.6)<1e-5
 prepared.append((t,tq,axis,'Web 3.6 mm centered; pad 7 mm / floor 5 mm; original profile and holes.'))
 ti=dict(part=t.Name,web_thickness_mm=3.6,old_web_thickness_mm=3.5,web_datum_limits_mm=[15.95,19.55],horn_disk_thickness_mm=7.,horn_floor_thickness_mm=5.,original_volume_cm3=round(original.Volume/1000,6),new_volume_cm3=round(tq.Volume/1000,6),added_from_35_cm3=round((tq.Volume-old.Volume)/1000,6),reduction_vs_65_percent=round(100*(1-tq.Volume/original.Volume),3))
 rows.append(dict(coxa=co,tibia=ti));print(tag,co,ti,flush=True)
for o,q,axis,desc in prepared:
 o.Shape=q
 if not hasattr(o,'LocalRefinement'):o.addProperty('App::PropertyString','LocalRefinement','Design')
 o.LocalRefinement=desc
 if hasattr(o,'WebThickness'):o.WebThickness=desc
 m=MeshPart.meshFromShape(Shape=q,LinearDeflection=.015,AngularDeflection=.08,Relative=False)
 assert m.isSolid() and len(m.getSeparateComponents())==1
 vs,fs=m.Topology;next(x for x in models if x['name']==o.Name).update(v=[list(v) for v in vs],f=[list(f) for f in fs])
 it=next(x for x in br['stl_parts'] if x['file'].endswith('_'+o.Name+'.stl'));it.update(export(q,P/it['file'],axis))
br['final_leg_thickness']=dict(prior_cad_sha256=prior,original_tibia_cad_sha256=hashlib.sha256(basepath.read_bytes()).hexdigest(),legs=rows,warning='Coxa horn floor only 1.5 mm after requested 3.5mm total disk. Load/fatigue/fastener length unverified; test a single printed leg before full set.')
# Current horn measurements distinguished from historical depth-2 operation.
for row in br['parts']:
 if row['part'].endswith('Coxa'):row['floor_thickness_mm']=1.5
d.recompute();d.save()
(H/'Draft_mesh.json').write_text(json.dumps(models,separators=(',',':')));pbuild.write_text(json.dumps(br,indent=2))
Import.export([o for o in d.Objects if o.TypeId=='Part::Feature'],str(H/'Draft_Core.step'))
print('DONE final coxa and tibia dimensions',flush=True)
