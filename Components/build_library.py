"""Generate reference components from one catalog, with standard mating datums.
FreeCAD Python. Geometry is for fit/assembly only, not a fabrication drawing.
"""
import json,math
from pathlib import Path
import FreeCAD as A, Part, Import
H=Path(__file__).resolve().parent
C=json.loads((H/'catalog.json').read_text())['components']
V=A.Vector;X=V(1,0,0);Z=V(0,0,1)
OUT=H/'Models';OUT.mkdir(exist_ok=True)
black=(.13,.15,.18);gray=(.65,.69,.73);blue=(.1,.34,.72);green=(.1,.43,.28);gold=(.78,.61,.24)
def box(x,y,z,w,d,h):return Part.makeBox(w,d,h,V(x,y,z))
def cyl(d,h,p,axis=Z):return Part.makeCylinder(d/2,h,V(*p),axis)
def rounded(x,y,z,w,d,h,r):
 s=box(x,y,z,w,d,h)
 if r:
  ed=[e for e in s.Edges if len(e.Vertexes)==2 and (e.Vertexes[-1].Point-e.Vertexes[0].Point).cross(Z).Length<1e-6]
  s=s.makeFillet(r,ed)
 return s
def profile(x,h,zlo,zhi,w,rlo,rhi):
 # Exact same end contour as the prior RS306MD family reference.
 a=w/2;p=lambda y,z:V(x,y,z);q=math.sqrt(.5)
 e=[Part.makeLine(p(-a+rlo,zlo),p(a-rlo,zlo)),
 Part.Arc(p(a-rlo,zlo),p(a-rlo+rlo*q,zlo+rlo-rlo*q),p(a,zlo+rlo)).toShape(),
 Part.makeLine(p(a,zlo+rlo),p(a,zhi-rhi)),
 Part.Arc(p(a,zhi-rhi),p(a-rhi+rhi*q,zhi-rhi+rhi*q),p(a-rhi,zhi)).toShape(),
 Part.makeLine(p(a-rhi,zhi),p(-a+rhi,zhi)),
 Part.Arc(p(-a+rhi,zhi),p(-a+rhi-rhi*q,zhi-rhi+rhi*q),p(-a,zhi-rhi)).toShape(),
 Part.makeLine(p(-a,zhi-rhi),p(-a,zlo+rlo)),
 Part.Arc(p(-a,zlo+rlo),p(-a+rlo-rlo*q,zlo+rlo-rlo*q),p(-a+rlo,zlo)).toShape()]
 return Part.Face(Part.Wire(e)).extrude(X*h)
def screw_head(x,y,z):
 a=cyl(2.6,.55,(x,y,z),X)
 return a.cut(box(x+.27,y-.22,z-.80,.32,.44,1.6)).cut(box(x+.27,y-.8,z-.22,.32,1.6,.44)).removeSplitter()
def item(name,shape,color,role='body'):
 assert shape.isValid() and shape.Solids and shape.Volume>0,name
 return dict(name=name,shape=shape,color=color,role=role)
def servo(c):
 l,w,t,h,near=[c[k] for k in ('length','width','core_thickness','raised_height','axis_from_near_end')]
 far=near-l;f=t/2;cv=c['cover_thickness'];rlo=c['far_radius'];rhi=c['near_radius']
 b=profile(-f+cv,t-2*cv,far,near,w,rlo,rhi)
 front=profile(f-cv,cv,far,near,w,rlo,rhi);rear=profile(-f,cv,far,near,w,rlo,rhi)
 holes=[(s*(w/2-c['body_screw_near_edge']),near-c['body_screw_near_edge']) for s in (-1,1)]+[(s*(w/2-c['body_screw_far_edge']),far+c['body_screw_far_edge']) for s in (-1,1)]
 for y,z in holes:
  front=front.cut(cyl(2.7,.75,(f-.65,y,z),X));rear=rear.cut(cyl(2.7,.75,(-f-.1,y,z),X))
 front=front.cut(cyl(5.6,.4,(f-.3,0,0),X));rear=rear.cut(cyl(5.8,.45,(-f-.1,0,0),X))
 fr=profile(f,h,far+c['front_raised_from_tail'],far+c['front_raised_from_tail']+c['front_raised_length'],w-.15,1,5)
 rr=profile(-f-h,h,far+c['rear_raised_from_tail'],far+c['rear_raised_from_tail']+c['rear_raised_length'],w-.15,1,2.5)
 result=[item(n,s,col) for n,s,col in [('MotorCase',b,black),('OutputCover',front,(.18,.2,.22)),('RearCover',rear,(.18,.2,.22)),('FrontRaised',fr,(.25,.27,.3)),('RearRaised',rr,(.25,.27,.3))]]
 for i,(y,z) in enumerate(holes,1):
  a=screw_head(f-.6,y,z);b=a.copy();b.rotate(V(),Z,180);b.translate(V(0,2*y,0))
  result.extend([item('CoverScrewF'+str(i),a,gray,'hardware'),item('CoverScrewR'+str(i),b,gray,'hardware')])
 # Smooth spline envelope intentionally separate; no rear axle or free horn is attached.
 shaft=cyl(5.6,4.1,(f-.3,0,0),X).cut(cyl(2,4.3,(f-.31,0,0),X))
 result.append(item('OutputShaft_Proxy',shaft,gray,'optional_proxy'))
 ri=c['ribbon_exit_proxy'];result.append(item('FlatCable_Keepout',box(-f-ri['length'],-ri['width']/2,-ri['thickness']/2,ri['length'],ri['width'],ri['thickness']),gold,'keepout'))
 return result
def horn(c):
 d,p,t,h,start,face=[c[k] for k in ('outer_diameter','pcd','flange_thickness','hub_diameter','hub_start_x','mating_face_x')]
 a=cyl(d,t,(face-t,0,0),X).fuse(cyl(h,face-t-start,(start,0,0),X))
 # Exact duck envelope. A smooth cylindrical center opening, not a 25T spline.
 r=p/(2*math.sqrt(2))
 for y in (-r,r):
  for z in (-r,r):a=a.cut(cyl(c['mount_hole_diameter_proxy'],t+.2,(face-t-.1,y,z),X))
 a=a.cut(cyl(c['center_clearance_diameter'],face-start+.2,(start-.1,0,0),X)).removeSplitter()
 return [item('AluminumHorn',a,gray)]
def rearhorn(c):
 x=c['rear_face_x'];t=c['flange_thickness'];r=c['mount_square_pitch']/2;rr=r*math.sqrt(2)
 a=cyl(c['outer_diameter'],t,(x,0,0),X).fuse(cyl(c['hub_diameter'],c['hub_thickness'],(x+t,0,0),X))
 a=a.cut(cyl(c['bore'],t+c['hub_thickness']+.2,(x-.1,0,0),X)).cut(box(x-.1,-c['slot_width']/2,0,t+c['hub_thickness']+.2,c['slot_width'],c['outer_diameter']/2+1))
 for y,z in [(y,z) for y in (-r,r) for z in (-r,r)]+[(-rr,0),(rr,0),(0,-rr)]:
  a=a.cut(cyl(c['mount_hole_diameter'],t+.2,(x-.1,y,z),X))
 return [item('BS0168',a.removeSplitter(),black)]
def screen(c):
 l,w,t,gx,gy=c['pcb_length'],c['pcb_width'],c['pcb_thickness'],*c['hole_grid']
 pcb=rounded(-l/2,-w/2,0,l,w,t,c['corner_radius'])
 for x in (-gx/2,gx/2):
  for y in (-gy/2,gy/2):pcb=pcb.cut(cyl(c['hole_diameter'],t+.2,(x,y,-.1)))
 lx,ly=c['lcd_size'];cx,cy=c['lcd_center'];fx,fy=c['active_area'];ax,ay=c['active_center'];fh=c['front_height'];rw,rd=c['rear_keepout_size'];rh=c['rear_smd_max_height']
 result=[item('PCB',pcb,green),item('LCD_Touch',rounded(cx-lx/2,cy-ly/2,t,lx,ly,fh-t,.5),black),item('ActiveArea',box(ax-fx/2,ay-fy/2,fh,fx,fy,.04),(.05,.08,.11),'visual')]
 result.append(item('RearSMD_Keepout',box(-rw/2,-rd/2,-rh,rw,rd,rh),(.30,.35,.43),'keepout'))
 result.append(item('USBC_Envelope',rounded(*c['usb_envelope'],.7),gray,'keepout'))
 for n,y in enumerate(c['button_centers_y'],1):result.append(item('Button'+str(n)+'_Envelope',box(39,y-1.6,-2.4,3.8,3.2,2.4),black,'keepout'))
 return result
def imu(c):
 l,w,t=c['pcb_length'],c['pcb_width'],c['pcb_thickness'];y=-w/2+c['hole_edge_offset']; hy=w/2-c['header_edge_offset'];n=c['header_count'];p=c['header_pitch'];s=c['pin_section']
 pcb=rounded(-l/2,-w/2,0,l,w,t,c['corner_radius'])
 for x in (-c['hole_pitch']/2,c['hole_pitch']/2):pcb=pcb.cut(cyl(c['hole_diameter'],t+.2,(x,y,-.1)))
 header=box(-l/2,hy-1.25,t,l,2.5,2.5);pins=[]
 for i in range(n):
  x=(i-(n-1)/2)*p; pin=box(x-s/2,hy-s/2,-c['pin_below_pcb'],s,s,c['pin_height'])
  pins.append(pin);pcb=pcb.cut(cyl(1,t+.2,(x,hy,-.1)));header=header.cut(pin)
 return [item('PCB',pcb,blue),item('MPU6050_Chip_Proxy',box(-2,-2,t,4,4,.9),black,'optional_proxy'),item('Regulator_Proxy',box(-5.5,1.5,t,3,1.8,1.2),black,'optional_proxy'),item('Header',header,black),item('HeaderPins',Part.makeCompound(pins),gold)]
def envelope(c):
 if 'size' in c:
  x,y,z=c['size'];s=rounded(-x/2,-y/2,0,x,y,z,min(2,y/4,z/2))
 else:s=cyl(c['diameter'],c['height'],(0,0,0))
 return [item('ReservedVolume',s,(.74,.47,.19),'keepout')]
BUILD={'RS306MD':servo,'Horn_Aluminum_25T':horn,'Horn_BS0168_Reference':rearhorn,'ES3C28P':screen,'GY521_MPU6050':imu}
def metadata(o,ident,c,role):
 for key,val in [('ComponentID',ident),('FitStatus',c['status']),('MechanicalRole',role),('ReferenceData',json.dumps(c,ensure_ascii=False)),('RGB','')]:
  o.addProperty('App::PropertyString',key,'Component');setattr(o,key,val)
def save_component(ident,c,items):
 d=A.newDocument(ident);d.Label=c['label'];g=d.addObject('App::Part','Component');g.Label=c['label'];metadata(g,ident,c,'component')
 objs=[]
 for it in items:
  o=d.addObject('Part::Feature',it['name']);g.addObject(o);o.Shape=it['shape'];metadata(o,ident,c,it['role']);o.RGB=','.join(map(str,it['color']));objs.append(o)
  if A.GuiUp:o.ViewObject.ShapeColor=it['color']
 d.recompute();path=OUT/(ident+'.FCStd');d.saveAs(str(path));Import.export(objs,str(OUT/(ident+'.step')))
 shape=Part.makeCompound([it['shape'] for it in items if it['role'] not in ('visual','optional_proxy','keepout')]) if any(it['role'] not in ('visual','optional_proxy','keepout') for it in items) else Part.makeCompound([it['shape'] for it in items])
 b=shape.BoundBox
 entries=[]
 for it in items:
  vs,fs=it['shape'].tessellate(.12)
  entries.append(dict(name=it['name'],role=it['role'],color=list(it['color']),v=[list(v) for v in vs],f=[list(f) for f in fs]))
 A.closeDocument(d.Name)
 return dict(id=ident,status=c['status'],files=[str(path.relative_to(H)),str(path.with_suffix('.step').relative_to(H))],size_xyz_mm=[round(b.XLength,3),round(b.YLength,3),round(b.ZLength,3)],features=len(items)),entries
def verify(ident,c,data):
 shapes={it['name']:it['shape'] for it in data}
 def check_hole(s,diam,height,point,axis=Z):
  assert s.common(cyl(diam-.03,height,point,axis)).Volume<1e-5,(ident,point)
 if ident=='RS306MD':
  b=Part.makeCompound([shapes[n] for n in ('MotorCase','OutputCover','RearCover','FrontRaised','RearRaised')]).BoundBox
  assert all(abs(a-v)<1e-5 for a,v in zip((b.XLength,b.YLength,b.ZLength),(c['core_thickness']+2*c['raised_height'],c['width'],c['length'])))
 if ident=='Horn_Aluminum_25T':
  s=shapes['AluminumHorn'];r=c['pcd']/(2*math.sqrt(2));f=c['mating_face_x'];t=c['flange_thickness']
  assert abs(s.BoundBox.YLength-c['outer_diameter'])<1e-5
  for y in (-r,r):
   for z in (-r,r):check_hole(s,c['mount_hole_diameter_proxy'],t+.1,(f-t-.05,y,z),X)
 if ident=='ES3C28P':
  x,y=c['hole_grid'];t=c['pcb_thickness'];s=shapes['PCB']
  assert abs(s.BoundBox.XLength-c['pcb_length'])<1e-5 and abs(s.BoundBox.YLength-c['pcb_width'])<1e-5
  for a in (-x/2,x/2):
   for b in (-y/2,y/2):check_hole(s,c['hole_diameter'],t+.1,(a,b,-.05))
 if ident=='GY521_MPU6050':
  for x in (-c['hole_pitch']/2,c['hole_pitch']/2):check_hole(shapes['PCB'],c['hole_diameter'],c['pcb_thickness']+.1,(x,-c['pcb_width']/2+c['hole_edge_offset'],-.05))
if __name__=='__main__':
 report=[];previews={}
 for ident,c in C.items():
  if c['status']=='awaiting_exact_board_no_geometry' or c.get('kind') in ('screw','nut'):continue
  data=BUILD.get(ident,envelope)(c);verify(ident,c,data)
  entry,visual=save_component(ident,c,data);report.append(entry);previews[ident]=visual
  print(ident,entry['size_xyz_mm'],entry['features'],flush=True)
 (H/'verification.json').write_text(json.dumps({'status':'reference geometry verified, physical fit unverified','components':report},indent=2))
 (H/'preview_mesh.json').write_text(json.dumps(previews,separators=(',',':')))
