"""Compare CAD geometry before/after correction (reference source: current session backup)."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts']
before=json.loads(Path(sys.argv[1]).read_text());after=json.loads((H/'Draft_mesh.json').read_text())
c=Image.new('RGB',(1500,850),'white');d=ImageDraw.Draw(c)
d.text((28,20),'DRAFT / HORN INTERFACE',font=fonts(36,True),fill='#20313f')
d.text((30,68),'Flat screw seats • tapered hip arm • real CAD geometry',font=fonts(20),fill='#597085')
def panel(x,y,w,h,title,models,cam):
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+14,y+12),title,font=fonts(22,True),fill='#20313f')
 c.paste(render(models,cam,w-24,h-55,18),(x+12,y+43))
def select(ms,keys):
 return [dict(q,color=[.2,.65,.62] if q['name']=='LRollPitch' else q['color']) for q in ms if q['name'] in keys]
keys=['LRollPitch','L2_RS306MD','L2_AlHorn','L3_RS306MD','L3ServoCap','LYawRoll']
panel(25,110,715,520,'BEFORE / raised beam edge',select(before,keys),(.45,1,.25))
panel(760,110,715,520,'AFTER / flat face and tapered neck',select(after,keys),(.45,1,.25))
# Face visible and heads visible at lower row, separate detail.
panel(25,650,715,175,'Flat drive flange',select(after,['LRollPitch']),(.05,1,.02))
panel(760,650,715,175,'Installed M3 head envelopes',select(after,['LRollPitch']+[f'L2HornScrewHead{i}' for i in range(1,5)]),(.05,1,.02))
c.save(H/'Draft_HornSeat.png')
