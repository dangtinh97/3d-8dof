"""Render both generations at the same physical scale in a front view."""
import json
from pathlib import Path
from PIL import Image,ImageDraw
import render_preview as r
H=Path(__file__).resolve().parent
v2=json.loads((H.parent/'OpenDuck_RS306_10DOF_V2'/'mesh_preview.json').read_text())
v3=json.loads((H/'mesh_preview.json').read_text())
cam=(0,-1,0)
# Exact front elevation: u = +X, screen v = -Z, ground at lower baseline.
allp=[p for m in v2+v3 for p in m['v']]
frame=(min(p[0] for p in allp),max(p[0] for p in allp),-max(p[2] for p in allp),-min(p[2] for p in allp))
c=Image.new('RGB',(1150,900),'white');d=ImageDraw.Draw(c)
d.text((26,20),'RS306MD / V2 LIGHT vs V3 COMPACT',font=r.fonts(35,True),fill='#20313f')
d.text((28,70),'Same physical scale • 10 servos each • 46 mm shorter',font=r.fonts(20),fill='#597085')
for x,title,models,height in [(22,'V2 LIGHT',v2,321.12),(588,'V3 COMPACT',v3,275.12)]:
 y=114;w=540;h=720;mw=516;mh=650;margin=22
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+15,y+12),title,font=r.fonts(25,True),fill='#20313f')
 im=r.render(models,cam,mw,mh,margin,shared_frame=frame)
 px=x+12;py=y+54;c.paste(im,(px,py))
 scale=min((mw-2*margin)/(frame[1]-frame[0]),(mh-2*margin)/(frame[3]-frame[2]))
 ground=py+mh/2+(0-(frame[2]+frame[3])/2)*scale
 top=ground-height*scale
 bx=x+35
 d.line((bx,top,bx,ground),fill='#507899',width=2)
 d.line((bx-6,top,bx+6,top),fill='#507899',width=2);d.line((bx-6,ground,bx+6,ground),fill='#507899',width=2)
 d.text((bx+7,top-27),f'{height:.0f} mm',font=r.fonts(20,True),fill='#365e80')
d.text((28,854),'Height excludes optional flexible antenna rods. Views rendered from the actual CAD models.',font=r.fonts(17),fill='#597085')
c.save(H/'Comparison.png')
