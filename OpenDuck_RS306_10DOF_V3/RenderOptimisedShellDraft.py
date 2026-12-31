"""Internal views from current FreeCAD tessellation. No invented geometry."""
from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split('models=json.loads')[0],ns)
render,fonts=ns['render'],ns['fonts']
after=json.loads((H/'Draft_mesh.json').read_text())
report=json.loads((H/'Draft_build.json').read_text())['decorative_shell_optimization']
before=json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else None
camera={'ODM_head':(.15,-.18,-1),'ODM_head_bot_sheet':(.12,-.15,1),'ODM_body_front':(.09,1,.12),'ODM_body_back':(.1,-1,.15),'ODM_body_middle_bottom':(.1,-.15,1),'ODM_body_middle_top':(.1,.12,-1),'LThighCover':(-1,-.12,.18),'RThighCover':(1,-.12,.18)}
plans=json.loads((H/'ShellLighteningPlan.json').read_text())
def highlighted(model):
 # Color only actual triangles on the measured new pocket-floor planes.
 floors=[]; other=[]; vs=model['v']
 for face in model['f']:
  triangle=[vs[i] for i in face]
  colored=False
  for p in plans[model['name']]:
   a,b,c,d=p['bounds'];ax=p['axis'];sg=p['sign'];u,v=[i for i in range(3) if i!=ax]
   A,B,C=p['outer'];offset=(p['target']+.025)*math.sqrt(1+A*A+B*B)
   if all(a-.01<=w[u]<=b+.01 and c-.01<=w[v]<=d+.01 and abs(sg*w[ax]-(A*w[u]+B*w[v]+C+offset))<.018 for w in triangle):
    colored=True;break
  (floors if colored else other).append(face)
 return [dict(model,color=[.79,.8,.82],f=other),dict(model,color=[.30,.65,.69],f=floors)]
rows=report['parts']; canvas=Image.new('RGB',(1600,1240),'white'); d=ImageDraw.Draw(canvas)
d.text((26,18),'DRAFT  /  DECORATIVE SHELL LIGHTENING',font=fonts(33,True),fill='#20313f')
d.text((28,66),f"Teal = actual recessed pocket floors. Removed {report['total_removed_cm3']:.2f} cm³; mounting zones retained.",font=fonts(20),fill='#597085')
for k,row in enumerate(rows):
 x=20+(k%4)*395;y=108+(k//4)*545
 d.rounded_rectangle((x,y,x+380,y+528),radius=12,fill='#f5f7fa',outline='#dfe5ec')
 name=row['part'];d.text((x+12,y+10),name.replace('ODM_',''),font=fonts(19,True),fill='#20313f')
 q=next(m for m in after if m['name']==name)
 d.text((x+12,y+38),f"−{row['removed_cm3']:.2f} cm³ ({100*row['removed_cm3']/row['old_cm3']:.1f}%)",font=fonts(17),fill='#257c57')
 if before is not None:
  p=next(m for m in before if m['name']==name)
  d.text((x+12,y+66),'Before',font=fonts(15,True),fill='#597085')
  canvas.paste(render([dict(p,color=[.79,.8,.82])],camera[name],354,205,12),(x+13,y+88))
  d.text((x+12,y+300),'After',font=fonts(15,True),fill='#257c57')
  canvas.paste(render(highlighted(q),camera[name],354,205,12),(x+13,y+320))
 else:canvas.paste(render(highlighted(q),camera[name],354,440,12),(x+13,y+70))
canvas.save(H/'Draft_LightenedShells.png')
