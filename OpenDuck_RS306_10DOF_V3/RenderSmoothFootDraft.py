"""Compare actual previous/updated foot mesh, plus a close-up of library fasteners."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split('models=json.loads')[0],ns)
render,fonts=ns['render'],ns['fonts']
before=json.loads(Path(sys.argv[1]).read_text());after=json.loads((H/'Draft_mesh.json').read_text())
report=json.loads((H/'Draft_build.json').read_text())['smooth_foot']['parts'][0]
def choose(m):
 return [q for q in m if q['name'] in ('LFoot','LTPUSole','LAnkleRearGuide') or q['name'].startswith(('L5HornScrewHead','LAnkleGuideBolt','LAnkleGuideNut'))]
c=Image.new('RGB',(1440,1050),'white');d=ImageDraw.Draw(c)
d.text((26,18),'FOOT / CONTINUOUS HORN-TO-BASE WEB',font=fonts(32,True),fill='#20313f')
d.text((28,62),'5.5 mm continuous web • R11 outline • 46 × 70 mm original footprint',font=fonts(20),fill='#597085')
def panel(x,y,title,data,cam):
 d.rounded_rectangle((x,y,x+685,y+450),radius=12,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+14,y+10),title,font=fonts(23,True),fill='#20313f')
 c.paste(render(choose(data),cam,659,398,20),(x+13,y+42))
panel(25,100,'BEFORE / 2 spokes',before,(.9,-.75,.35))
panel(730,100,'AFTER / continuous plate',after,(.9,-.75,.35))
panel(25,565,'BEFORE / outside load face',before,(1,-.12,.10))
panel(730,565,'AFTER / solid load path + rounded sole',after,(1,-.12,.10))
c.save(H/'Draft_Foot.png')
# Magnified actual placed screw views: make the recessed hex legible.
c=Image.new('RGB',(1340,750),'white');d=ImageDraw.Draw(c)
d.text((26,18),'STANDARD FASTENERS IN THE WORKING DRAFT',font=fonts(30,True),fill='#20313f')
d.text((28,60),'Library visual references; clearance envelopes hidden in FreeCAD.',font=fonts(19),fill='#597085')
items=[('M2 × 8 / cap screw',('L3CapScrewHead1_Visual','L3CapScrewHead1_Thread'),(.35,-1,.32)),('M3 / horn head',('L5HornScrewHead1_Visual',),(1,-.35,.35)),('M3 × 10 / ankle screw and nut',('LAnkleGuideBolt1_Visual','LAnkleGuideBolt1_Thread','LAnkleGuideNut1_Visual'),(.8,-.6,-.55))]
for k,(label,keys,cam) in enumerate(items):
 x=20+440*k;d.rounded_rectangle((x,110,x+420,720),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+12,126),label,font=fonts(20,True),fill='#20313f')
 c.paste(render([q for q in after if q['name'] in keys],cam,396,520,24),(x+12,174))
c.save(H/'Draft_Fasteners.png')
