"""Show actual old/new CAD geometry and highlight only the cylindrical recess wall."""
from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts,vecdot,unit,cross=ns['render'],ns['fonts'],ns['dot'],ns['norm'],ns['cross']
old=json.loads(Path(sys.argv[1]).read_text());new=json.loads((H/'Draft_mesh.json').read_text())
c=Image.new('RGB',(1250,760),'white');d=ImageDraw.Draw(c)
d.text((25,20),'HỐC ÂM HORN — Ø21 × SÂU 2 mm',font=fonts(33,True),fill='#20313f')
d.text((28,70),'Tăng vành 0,5 mm về servo • giữ nguyên mặt tì, PCD Ø14 và đáy 4 mm',font=fonts(19),fill='#597085')
camera=(-1,-.35,.28);cam=unit(camera);u=unit(cross((0,0,1),cam));v=unit(cross(cam,u))
center=(92.5,12,118);cx=vecdot(center,u);cy=-vecdot(center,v)
fr=(cx-16,cx+16,cy-16,cy+16)
for x,ms,rad,title in [(25,old,10.5,'TRƯỚC — SÂU 1,5'),(635,new,10.5,'SAU — SÂU 2,0')]:
 o=next(m for m in ms if m['name']=='LThigh')
 # Split actual CAD triangles into cylindrical wall and original surfaces.
 wall=[];other=[]
 for f in o['f']:
  if all(abs(math.hypot(o['v'][k][1]-12,o['v'][k][2]-118)-rad)<.01 and 91.999<=o['v'][k][0]<=94.001 for k in f):wall.append(f)
  else:other.append(f)
 assert wall
 d.rounded_rectangle((x,115,x+590,695),radius=12,fill='#f5f7fa',outline='#dce3e8')
 d.text((x+18,132),title,font=fonts(25,True),fill='#20313f')
 parts=[dict(o,f=other,color=[.72,.74,.77]),dict(o,f=wall,color=[.12,.67,.54])]
 c.paste(render(parts,camera,540,470,15,shared_frame=fr),(x+25,182))
 d.text((x+18,660),f'Ø21  •  Sâu {1.5 if x==25 else 2.0:g} mm  •  đáy 4 mm',font=fonts(19),fill='#526c81')
d.text((27,714),'Màu xanh = thành hốc thật trên mesh CAD; Giữ nguyên tâm lỗ vít và mặt đầu horn.',font=fonts(17),fill='#526c81')
c.save(H/'Draft_HornPocket.png')
