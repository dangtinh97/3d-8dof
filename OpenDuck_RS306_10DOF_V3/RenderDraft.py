from pathlib import Path
import json
from PIL import Image, ImageDraw
H=Path(__file__).resolve().parent
# Keep the calibrated rasterizer from the archived design.
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts']
models=json.loads((H/'Draft_mesh.json').read_text())
core=[m for m in models if not m['name'].startswith('ODM_') and m.get('role') not in ('cosmetic','reference')]
c=Image.new('RGB',(1400,960),'white');d=ImageDraw.Draw(c)
d.text((30,22),'RS306 10 DOF  /  WORKING DRAFT',font=fonts(34,True),fill='#20313f')
d.text((32,69),'Removable clamps • clearance revised • mechanical prototype',font=fonts(18),fill='#597085')
def panel(x,y,w,h,title,cam,parts):
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+15,y+10),title,font=fonts(22,True),fill='#20313f')
 c.paste(render(parts,cam,w-24,h-54,18),(x+12,y+46))
panel(30,110,605,790,'Complete draft',(.65,-1,.28),models)
panel(650,110,720,425,'Internal mechanics / 10 caps',(.6,-1,.4),core)
panel(650,550,720,350,'Left leg / mounts and horn plates',(.9,-.8,.3),[m for m in core if m['name'].startswith('L') and m['role']!='hardware'])
d.text((32,925),'CAD geometry only — fit test, wiring and load calibration required.',font=fonts(17),fill='#985f2b')
c.save(H/'Draft.png')
