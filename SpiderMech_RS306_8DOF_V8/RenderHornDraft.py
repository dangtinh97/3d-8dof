"""Render the actual current spider mesh, including resized Coxa and Tibia seats."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py')}
exec((H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts'];models=json.loads((H/'Draft_mesh.json').read_text())
c=Image.new('RGB',(1450,950),'white');d=ImageDraw.Draw(c)
d.text((25,17),'SPIDERMECH — DRAFT HỐC HORN Ø21',font=fonts(34,True),fill='#20313f')
d.text((27,67),'8 hốc • sâu 2 mm • horn chuẩn Ø20 (thực Ø19,6) • PCD 14',font=fonts(20),fill='#597085')
def panel(x,y,w,h,title,subtitle,parts,cam):
 d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+14,y+13),title,font=fonts(23,True),fill='#20313f')
 d.text((x+14,y+45),subtitle,font=fonts(17),fill='#526c81')
 c.paste(render(parts,cam,w-24,h-80,14),(x+12,y+70))
panel(25,110,795,800,'Robot nhện 8 DOF','Draft duy nhất; toàn bộ khung giữ nguyên',models,(1,-.65,.45))
def wall_highlight(o,p,a,clip=None):
 def sub(a,b):return tuple(x-y for x,y in zip(a,b))
 def dot(a,b):return sum(x*y for x,y in zip(a,b))
 def onwall(pt):
  w=sub(pt,p);h=dot(w,a);rad=math.sqrt(max(0,dot(w,w)-h*h))
  return 13.999<=h<=16.001 and abs(rad-10.5)<.012
 faces0=[f for f in o['f'] if clip is None or all(clip(o['v'][k]) for k in f)]
 wall=[f for f in faces0 if all(onwall(o['v'][k]) for k in f)]
 others=[f for f in faces0 if not all(onwall(o['v'][k]) for k in f)]
 def compact(fs,col):
  ids=sorted({i for f in fs for i in f});mp={i:k for k,i in enumerate(ids)}
  return dict(o,color=col,v=[o['v'][i] for i in ids],f=[[mp[i] for i in f] for f in fs])
 return [compact(others,[.70,.73,.76]),compact(wall,[.12,.67,.54])]
coxa=wall_highlight(next(m for m in models if m['name']=='FLCoxa'),(40,29,60),(0,0,1),lambda pt:pt[2]>=73.999)
tibia=wall_highlight(next(m for m in models if m['name']=='FLTibia'),(76.06244584051393,65.06244584051393,60),(-.7071067811865475,.7071067811865475,0))

panel(835,110,590,392,'Coxa • miệng trượt hở 21','Chỉ hiện vùng má trên để thấy lòng hốc',coxa,(-.35,-.45,-1.4))
panel(835,515,590,395,'Tibia • hốc tròn Ø21','Tâm trục giữ nguyên • 4 lỗ M3 theo PCD 14',tibia,(.8,-.8,.3))
c.save(H/'Draft.png')
