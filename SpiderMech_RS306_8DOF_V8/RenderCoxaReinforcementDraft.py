"""CAD-derived close-ups from before and after reinforcing the two selected areas."""
from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py')}
exec((H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts'];dot,norm,cross=ns['dot'],ns['norm'],ns['cross']
old=json.loads((Path(sys.argv[1])/'Draft_mesh.json').read_text());new=json.loads((H/'Draft_mesh.json').read_text())
names={'FLCoxa','FLCoxaNoseCap','FL2Body','FL2DriveHorn','FL1Body','FL1DriveHorn','FLTibia','FLCoxaCapM2x8_1','FLCoxaCapM2x8_2'}
rt=2**-.5
def parts(ms,area):
 out=[]
 for m in ms:
  if m['name'] not in names:continue
  vv=[[(x-40+y-29)*rt,(-x+40+y-29)*rt,z-60] for x,y,z in m['v']]
  # Restrict the frame, not geometry, to show the real assembled context.
  q=dict(m,v=vv,color=[.61,.63,.65] if 'Body' not in m['name'] else [.46,.49,.52])
  if m['name']!='FLCoxa':out.append(q);continue
  if area=='tab':
   def sel(p):return 32.79<=p[0]<=36.501 and -10.001<=p[1]<=-1.999 and 10.299<=abs(p[2])<=13.501
  else:
   def sel(p):return 20.499<=p[0]<=26.001 and abs(p[1])<=10.001 and 12.79<=p[2]<=19.601
  hit=[f for f in m['f'] if all(sel(vv[i]) for i in f)]
  grey=[f for f in m['f'] if f not in hit]
  out.extend([dict(q,f=grey),dict(q,f=hit,color=[.27,.89,.45])])
 return out
def crop(ms,area,cam,center,width,height,rotate=False):
 ca=norm(cam);u=norm(cross((0,0,1),ca));v=norm(cross(ca,u));cx=dot(center,u);cy=-dot(center,v)
 # Crop mesh view using same projection box and size for before/after.
 if rotate:
  im=render(parts(ms,area),cam,height,width,10,shared_frame=(cx-18,cx+18,cy-19,cy+19));return im.rotate(270,expand=True)
 return render(parts(ms,area),cam,width,height,10,shared_frame=(cx-18,cx+18,cy-14,cy+14))
c=Image.new('RGB',(1280,1020),'white');d=ImageDraw.Draw(c)
d.text((26,18),'COXA — GIA CƯỜNG ĐÚNG HAI VỊ TRÍ TÔ XANH',font=fonts(31,True),fill='#20313f')
d.text((30,66),'Ảnh từ mesh CAD trước và sau; không thay khe lắp, tâm vít hay hốc horn',font=fonts(20),fill='#597085')
for x,t in ((26,'TRƯỚC'),(653,'SAU')):
 d.text((x+5,105),t,font=fonts(25,True),fill='#20313f')
for y,h,area,cam,center,rot,labels in [
 (143,420,'tab',(.23,-1,-.27),(33,-8,0),True,('Đầu ngàm 0,8 mm','Đầu ngàm 2,5 mm')),
 (580,415,'root',(.3,1,.65),(22,2,13),False,('Mép nhô và khe dưới má horn','Chân nối liền, bù kín khe 1,5 mm'))]:
 for x,ms,label in ((25,old,labels[0]),(650,new,labels[1])):
  d.rounded_rectangle((x,y,x+605,y+h),radius=12,fill='#f5f7fa',outline='#dfe5ec')
  d.text((x+14,y+11),label,font=fonts(23,True),fill='#20313f')
  c.paste(crop(ms,area,cam,center,579,h-52,rot),(x+13,y+45))
c.save(H/'Draft_Coxa_Reinforcement.png')
