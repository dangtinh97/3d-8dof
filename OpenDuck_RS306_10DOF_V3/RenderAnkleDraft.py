"""CAD-only compact foot comparison and rear-guide disassembly."""
from pathlib import Path
from PIL import Image,ImageDraw
import json,sys
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split("models=json.loads")[0],ns)
render,fonts=ns['render'],ns['fonts']
models=json.loads((H/'Draft_mesh.json').read_text())
names=['LFoot','LTPUSole','L5_RS306MD','L5_AlHorn','L5_CaseScrews','L5ServoCap','L5CapScrewHead1','L5CapScrewHead2','LAnkleRearGuide','LAnkleGuideBolt1','LAnkleGuideBolt2','LAnkleGuideNut1','LAnkleGuideNut2','LShin']
def select(ms):return [dict(m,color=[.18,.50,.68]) if m['name']=='LAnkleRearGuide' else m for m in ms if m['name'] in names]
parts=select(models)
before=select(json.loads(Path(sys.argv[1]).read_text())) if len(sys.argv)>1 else None
br=json.loads((H/'Draft_build.json').read_text())
info=br.get('compact_foot',[{}])[0]
im=Image.new('RGB',(1500,850),'white');d=ImageDraw.Draw(im)
d.text((30,20),'DRAFT / COMPACT ANKLE',font=fonts(38,True),fill='#20313f')
d.text((32,72),'46 × 70 mm sole  •  Ø25 horn seat  •  two 8 mm rounded ribs  •  detachable rear guide',font=fonts(21),fill='#526c81')
def panel(x,y,w,h,title,cam,objects,offsets=None,shared=None):
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+16,y+12),title,font=fonts(21,True),fill='#20313f')
 im.paste(render(objects,cam,w-26,h-60,20,offsets=offsets,shared_frame=shared),(x+13,y+48))
cam=(1,-.65,.22)
def projection_frame(objects,cam):
 c=ns['norm'](cam);u=ns['norm'](ns['cross']((0,0,1),c));v=ns['norm'](ns['cross'](c,u));dot=ns['dot']
 ps=[(dot(p,u),-dot(p,v)) for o in objects for p in o['v']]
 return (min(p[0] for p in ps),max(p[0] for p in ps),min(p[1] for p in ps),max(p[1] for p in ps))
if before:
 shared=projection_frame(parts+before,cam)
 panel(30,115,465,660,'Before / solid web',cam,before,shared=shared)
 panel(510,115,465,660,'Now / open rib frame',cam,parts,shared=shared)
 panel(990,115,480,660,'Rear guide / removable',(-.6,-1,.35),[m for m in parts if 'GuideBolt' not in m['name'] and 'GuideNut' not in m['name']],{'LAnkleRearGuide':-31})
else:
 panel(30,115,710,660,'Drive side / rounded ribs',cam,parts)
 panel(755,115,715,660,'Rear guide / removable',(-.6,-1,.35),[m for m in parts if 'GuideBolt' not in m['name'] and 'GuideNut' not in m['name']],{'LAnkleRearGuide':-31})
d.text((32,800),'Same joint and horn holes • smaller support footprint; physical load and balance still need testing.',font=fonts(18),fill='#985f2b')
im.save(H/'Draft_Ankle.png')
