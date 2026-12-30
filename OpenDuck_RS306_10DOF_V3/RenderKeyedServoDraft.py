from pathlib import Path
from PIL import Image,ImageDraw
import json
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts']
models=json.loads((H/'Draft_KeyPreviewMesh.json').read_text())
im=Image.new('RGB',(1500,790),'white');d=ImageDraw.Draw(im)
d.text((30,20),'DRAFT / KEYED SERVO CRADLE',font=fonts(38,True),fill='#20313f')
d.text((32,73),'Raised case features locate in recessed rails  •  side-entry removable cap  •  all 10 mounts',font=fonts(21),fill='#526c81')
def panel(x,y,w,h,title,cam,objects):
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+16,y+12),title,font=fonts(22,True),fill='#20313f')
 im.paste(render(objects,cam,w-26,h-60,20),(x+13,y+48))
mount=[m for m in models if m['role'] in ('mount','key')]
servo=[m for m in models if m['role'] in ('servo','raised')]
cap=[m for m in models if m['role']=='cap']
def move(ms,dy):return [dict(m,v=[[x,y+dy,z] for x,y,z in m['v']]) for m in ms]
panel(30,116,465,600,'Cradle / recessed blue rails',( -1,1,.43),mount)
panel(510,116,465,600,'Side insertion / raised faces',(-1,.55,.25),mount+move(servo,31)+move(cap,58))
panel(990,116,480,600,'Installed / cap removed',(-1,1,.3),mount+servo)
d.text((32,744),'Orange: nominal 1.5 mm raised case areas. Verify actual dimensions and retention on the fit coupon.',font=fonts(18),fill='#985f2b')
im.save(H/'Draft_ServoKey.png')
