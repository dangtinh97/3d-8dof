"""Before/after actual CAD mesh; isolate the cap-edge strip, not the adjacent tab."""
from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py')}
exec((H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts'];dot,norm,cross=ns['dot'],ns['norm'],ns['cross']
old=json.loads((Path(sys.argv[1])/'Draft_mesh.json').read_text());new=json.loads((H/'Draft_mesh.json').read_text())
rt=2**-.5;names={'FLCoxa','FLCoxaNoseCap','FL2Body','FL2DriveHorn','FL1Body','FL1DriveHorn','FLTibia','FLCoxaCapM2x8_1','FLCoxaCapM2x8_2'}
def parts(ms):
 out=[]
 for m in ms:
  if m['name'] not in names:continue
  vv=[[(x-40+y-29)*rt,(-x+40+y-29)*rt,z-60] for x,y,z in m['v']]
  q=dict(m,v=vv,color=[.63,.65,.67] if 'Body' not in m['name'] else [.48,.50,.53])
  if m['name']!='FLCoxa':out.append(q);continue
  # Highlight the very narrow cap-side edge. No coloration of existing
  # terminal tab (which ends farther inboard at y=-10).
  def sel(p):return 32.39<=p[0]<=35.401 and -15.725<=p[1]<=-9.71 and 10.19<=abs(p[2])<=13.101
  hit=[f for f in m['f'] if all(sel(vv[i]) for i in f)]
  grey=[f for f in m['f'] if f not in hit]
  out.extend([dict(q,f=grey),dict(q,f=hit,color=[.18,.92,.45])])
 return out
def crop(ms,cam,center,W,H,rotate=False):
 ca=norm(cam);u=norm(cross((0,0,1),ca));v=norm(cross(ca,u));cx=dot(center,u);cy=-dot(center,v)
 if rotate:return render(parts(ms),cam,H,W,8,shared_frame=(cx-9,cx+9,cy-12,cy+12)).rotate(270,expand=True)
 return render(parts(ms),cam,W,H,8,shared_frame=(cx-12,cx+12,cy-9,cy+9))
c=Image.new('RGB',(1320,1000),'white');d=ImageDraw.Draw(c)
d.text((21,17),'COXA — THANH MÉP SÁT NẮP: 0,6 → 3,0 mm',font=fonts(32,True),fill='#20313f')
d.text((24,64),'Màu xanh: vị trí thanh đỡ ngay cạnh nắp, không phải đầu ngàm đã chỉnh trước',font=fonts(20),fill='#597085')
for x,t in ((26,'TRƯỚC'),(670,'SAU')):
 d.text((x+5,105),t,font=fonts(25,True),fill='#20313f')
for y,h,cam,center,rot,labels in [
 (145,440,(.45,-1,.42),(33,-13,11.6),True,('Thanh mép 0,6 mm','Thanh mép 3,0 mm • nối liền ngàm')),
 (600,375,(.75,-1,.5),(33,-13,11.6),False,('Góc nhìn nghiêng','Góc nhìn nghiêng — không đổi nắp'))]:
 for x,ms,t in ((22,old,labels[0]),(666,new,labels[1])):
  d.rounded_rectangle((x,y,x+628,y+h),radius=12,fill='#f5f7fa',outline='#dfe5ec')
  d.text((x+15,y+11),t,font=fonts(23,True),fill='#20313f')
  c.paste(crop(ms,cam,center,600,h-52,rot),(x+14,y+43))
c.save(H/'Draft_CoxaCapLip.png')
