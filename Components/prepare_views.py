"""Restore native view metadata for headlessly saved component FCStd files.
Use the same material encoding as the known working CAD in this repository.
Only GUI metadata is changed, never the BRep or document.xml.
"""
from pathlib import Path
import xml.etree.ElementTree as E
import struct, zipfile, copy, os, math,json
H=Path(__file__).resolve().parent
T=H.parent/'OpenDuck_RS306_10DOF_V3'/'Reference'/'RS306MD_Reference_RevB.FCStd'
with zipfile.ZipFile(T) as ref: template=ref.read('ShapeAppearance')
assert len(template)==40 and template[:4]==struct.pack('<I',1)
for p in (H/'Models').glob('*.FCStd'):
 with zipfile.ZipFile(p) as r:
  if 'GuiDocument.xml' in r.namelist():continue
  root=E.fromstring(r.read('Document.xml'));roles={};colors={}
  for o in root.find('ObjectData'):
   for n,dct in [('RGB',colors),('MechanicalRole',roles)]:
    el=o.find(f"Properties/Property[@name='{n}']/String")
    if el is not None:dct[o.get('name')]=el.get('value')
  objs=[o for o in root.find('Objects') if o.get('type') and o.get('name')];gui=E.Element('Document',SchemaVersion='1',HasExpansion='1')
  providers=E.SubElement(gui,'ViewProviderData',Count=str(len(objs)));extra={}
  placeholder='Envelope' in p.stem
  for o in objs:
   n,t=o.get('name'),o.get('type')
   vp=E.SubElement(providers,'ViewProvider',name=n,expanded='0',treeRank='-1')
   ps=E.SubElement(vp,'Properties',Count='0',TransientCount='0')
   def prop(n,t,k,v):E.SubElement(E.SubElement(ps,'Property',name=n,type=t,status='1'),k,value=str(v))
   visible=(t=='App::Part' or t in ('Part::Feature','Mesh::Feature') and (placeholder or roles.get(n) not in ('keepout','optional_proxy')))
   if p.stem.startswith(('Screw_','Nut_')) and n=='CollisionEnvelope':visible=False
   prop('Visibility','App::PropertyBool','Bool','true' if visible else 'false')
   if t=='Part::Feature':
    prop('DisplayMode','App::PropertyEnumeration','Integer',1)
    app=E.SubElement(ps,'Property',name='ShapeAppearance',type='App::PropertyMaterialList',status='1')
    fn='Component_Material_'+n;E.SubElement(app,'MaterialList',file=fn,version='3')
    rgb=colors.get(n) or '.5,.5,.5';a,b,c=[round(255*float(v)) for v in rgb.split(',')]
    raw=bytearray(template);raw[8:12]=bytes([255,c,b,a]);extra[fn]=raw
   ps.set('Count',str(len(ps)))
  data=json.load(open(H/'verification.json'))['components'];size=next(i['size_xyz_mm'] for i in data if i['id']==p.stem)
  # Fit individual part instead of using robot camera.
  ax=(.94040018,-.19988827,-.27512252);ang=1.3129092
  x,y,z=ax;c=math.cos(ang);s=math.sin(ang);direction=(y*s+x*z*(1-c),-x*s+y*z*(1-c),c+z*z*(1-c))
  center=(-0.,0.,-9.) if p.stem=='RS306MD' else (13.65,0,0) if p.stem=='Horn_Aluminum_25T' else (-12.75,0,0) if p.stem=='Horn_BS0168_Reference' else (0,0,0)
  distance=max(size)*3
  pos=' '.join(str(round(v+d*distance,6)) for v,d in zip(center,direction))
  E.SubElement(gui,'Camera',settings=f'OrthographicCamera {{\n viewportMapping ADJUST_CAMERA\n position {pos}\n orientation {x} {y} {z} {ang}\n nearDistance 0.1\n farDistance {distance*5}\n aspectRatio 1\n focalDistance {distance}\n height {max(size)*1.8}\n}}\n')
  tmp=p.with_suffix('.tmp')
  with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as w:
   for i in r.infolist():w.writestr(copy.copy(i),r.read(i.filename))
   w.writestr('GuiDocument.xml',E.tostring(gui,encoding='utf-8',xml_declaration=True))
   for n,b in extra.items():w.writestr(n,b)
  with zipfile.ZipFile(tmp) as q:
   assert q.testzip() is None and all(q.read(n)==r.read(n) for n in r.namelist())
 os.replace(tmp,p)
 print('view',p.name)
