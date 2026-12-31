"""Actual CAD mesh comparison for the refined Coxa rear guide and nose cap."""
from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py')}
exec((H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts']
old=json.loads((Path(sys.argv[1])/'Draft_mesh.json').read_text());new=json.loads((H/'Draft_mesh.json').read_text())
p=(40,29,60);r=(2**-.5,2**-.5,0);a=(-r[1],r[0],0)
def local(ms,name,clip=None):
 m=next(m for m in ms if m['name']==name)
 vs=[]
 for v in m['v']:
  u=[x-y for x,y in zip(v,p)]
  vs.append([sum(x*y for x,y in zip(u,r)),sum(x*y for x,y in zip(u,a)),u[2]])
 fs=m['f'] if clip is None else [f for f in m['f'] if all(clip(vs[i]) for i in f)]
 ids=sorted({i for f in fs for i in f});mp={i:k for k,i in enumerate(ids)}
 return dict(m,v=[vs[i] for i in ids],f=[[mp[i] for i in f] for f in fs],color=[.49,.69,.75])
def frame(ms,cam):
 dot,norm,cross=ns['dot'],ns['norm'],ns['cross'];ca=norm(cam);u=norm(cross((0,0,1),ca));v=norm(cross(ca,u))
 pts=[(dot(p,u),-dot(p,v)) for m in ms for p in m['v']]
 return (min(x for x,y in pts),max(x for x,y in pts),min(y for x,y in pts),max(y for x,y in pts))
c=Image.new('RGB',(1390,1160),'white');d=ImageDraw.Draw(c)
d.text((30,17),'NHỆN — THU GỌN GÁ SAU, GIA CƯỜNG NẮP COXA',font=fonts(32,True),fill='#20313f')
d.text((32,66),'Tibia 3,6 mm  •  đĩa horn Coxa 3,5 mm  •  má đối diện 2,8 mm',font=fonts(22),fill='#597085')
for x,title in ((32,'TRƯỚC'),(705,'SAU')):
 d.text((x,110),title,font=fonts(25,True),fill='#20313f')
def row(y,h,name,clip,cam,captions):
 m0=local(old,name,clip);m1=local(new,name,clip);f=frame([m0,m1],cam)
 for i,(x,m) in enumerate(((25,m0),(700,m1))):
  d.rounded_rectangle((x,y,x+665,y+h),radius=12,fill='#f5f7fa',outline='#dfe5ec')
  d.text((x+15,y+11),captions[i],font=fonts(21,True),fill='#20313f')
  c.paste(render([m],cam,635,h-48,15,shared_frame=f),(x+15,y+40))
row(150,295,'FLCoxa',lambda v:v[2]<-11.49 and v[0]<23.6,(.01,.08,-1),('Đầu má sau Ø15 mm','Đầu má sau Ø12 mm • giữ khe dây'))
row(460,300,'FLCoxaNoseCap',None,(0,-1,.03),('Mép lỗ M2: 0,3 mm • dài 26','Mép lỗ M2: 2,3 mm • dài 30'))
row(775,350,'FLCoxa',None,(.15,-1,.32),('Coxa nguyên bản trước chỉnh','Coxa mới • đĩa 3,5 / má sau 2,8 mm'))
c.save(H/'Draft_LegRefinement.png')
