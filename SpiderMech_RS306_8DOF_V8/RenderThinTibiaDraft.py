"""Illustrate the real CAD meshes before/after; shared local frame and scale."""
import json,sys,math
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py')}
exec((H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts']
old=json.loads((Path(sys.argv[1])/'Draft_mesh.json').read_text());new=json.loads((H/'Draft_mesh.json').read_text())
final=bool(json.loads((H/'Draft_horn_build.json').read_text()).get('final_leg_thickness'));target=3.6 if final else 3.5
j=json.loads((H/'validation.json').read_text());q=next(q for q in j['joints'] if q['name']=='FL_pitch');p=q['p'];a=q['axis'];l=next(l for l in j['legs'] if l['leg']=='FL');r=[x-y for x,y in zip(l['knee'],l['hip'])];norm=math.sqrt(sum(x*x for x in r));r=[x/norm for x in r]
def local(data):
 m=next(m for m in data if m['name']=='FLTibia')
 vv=[]
 for w in m['v']:
  u=[x-y for x,y in zip(w,p)];vv.append([sum(x*y for x,y in zip(u,r)),sum(x*y for x,y in zip(u,a))-17.75,-u[2]])
 # Frame (r, axis, -Z) is left-handed for FL; use +Z to preserve normals.
 vv=[[x,y,-z] for x,y,z in vv]
 return dict(m,v=vv,color=[.62,.68,.72])
before=local(old);after=local(new)
c=Image.new('RGB',(1330,840),'white');d=ImageDraw.Draw(c)
d.text((27,18),f'CẲNG CHÂN NHỆN — GIẢM DÀY THÂN XUỐNG {str(target).replace(chr(46),chr(44))} mm',font=fonts(31,True),fill='#20313f')
d.text((30,67),'Giữ đĩa horn 7 mm • hốc Ø21 × 2 mm • vùng chuyển tiếp 10,5 mm',font=fonts(20),fill='#597085')
for x,m,th,title in ((25,before,6.5,'TRƯỚC'),(675,after,target,'SAU')):
 d.rounded_rectangle((x,112,x+630,805),radius=13,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+17,130),f'{title} — thân {th:g} mm',font=fonts(25,True),fill='#20313f')
 c.paste(render([m],(.65,1,.25),600,385,18),(x+15,180))
 # ortho side-on along X: the actual Y thickness remains visible.
 c.paste(render([m],(1,0,.001),600,170,12),(x+15,585))
 d.text((x+17,773),'Mặt cạnh CAD • đĩa horn 7 mm giữ nguyên',font=fonts(17),fill='#526c81')
c.save(H/('Draft_Tibia_36.png' if final else 'Draft_Tibia_35.png'))
