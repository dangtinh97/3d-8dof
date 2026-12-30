"""CAD-only close-up of the narrowed rear-guide cable mouth."""
from pathlib import Path
from PIL import Image,ImageDraw
import json
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts']
models=json.loads((H/'Draft_mesh.json').read_text())
guide=next(m for m in models if m['name']=='LAnkleRearGuide')
guide=dict(guide,color=[.18,.50,.68])
names=['LFoot','LTPUSole','L5_RS306MD','L5ServoCap','L5_AlHorn','LAnkleRearGuide','LAnkleGuideBolt1','LAnkleGuideBolt2','LAnkleGuideNut1','LAnkleGuideNut2']
assembly=[guide if m['name']==guide['name'] else m for m in models if m['name'] in names]
# Crop the isolated guide, not the original CAD geometry.
im=Image.new('RGB',(1280,730),'white');d=ImageDraw.Draw(im)
d.text((30,20),'DRAFT / FLAT CABLE GUIDE',font=fonts(37,True),fill='#20313f')
d.text((32,71),'3.2 mm mouth • Ø6 mm center pocket • 0.5 mm case clearance',font=fonts(21),fill='#526c81')
def panel(x,y,w,h,title,cam,objects):
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+16,y+12),title,font=fonts(23,True),fill='#20313f')
 im.paste(render(objects,cam,w-26,h-60,20),(x+13,y+48))
panel(30,115,600,540,'Guide / narrow keyhole slot',(-1,-.02,.11),[guide])
panel(645,115,605,540,'Assembled / cable exits behind servo',(-1,-.65,.30),assembly)
d.text((30,680),'Nominal 5 × 2 mm flat ribbon insertion edgewise. Measure actual wire and connector before printing.',font=fonts(17),fill='#985f2b')
im.save(H/'Draft_AnkleSlot.png')
