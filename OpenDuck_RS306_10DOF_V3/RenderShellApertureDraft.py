"""Actual CAD comparison; pass the pre-edit Draft_mesh.json as argv[1]."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split('models=json.loads')[0],ns)
render,fonts=ns['render'],ns['fonts']
before=json.loads(Path(sys.argv[1]).read_text())
after=json.loads((H/'Draft_mesh.json').read_text())
c=Image.new('RGB',(1440,1040),'white');d=ImageDraw.Draw(c)
d.text((26,16),'DRAFT / VỎ DƯỚI — Ô KHỚP HÔNG',font=fonts(32,True),fill='#20313f')
d.text((28,62),'Bỏ lá nhựa dư • biên thuôn, góc bo • giữ trụ vít và gờ ghép vỏ',font=fonts(20),fill='#597085')
def panel(x,y,title,data,cam,assembly):
 d.rounded_rectangle((x,y,x+685,y+450),radius=12,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+14,y+10),title,font=fonts(20,True),fill='#20313f')
 keys={'ODM_body_middle_bottom'}
 if assembly:keys.update(['L1_RS306MD','L2_RS306MD','LYawRoll','L2ServoCap','R1_RS306MD','R2_RS306MD','RYawRoll','R2ServoCap'])
 q=[dict(m,color=[.83,.83,.79]) if m['name']=='ODM_body_middle_bottom' else m for m in data if m['name'] in keys]
 c.paste(render(q,cam,659,398,12),(x+13,y+42))
panel(25,100,'TRƯỚC / cạnh nhô và bậc khoét',before,(1,.08,.03),True)
panel(730,100,'SAU / bỏ lá nhựa, thuôn mép khớp',after,(1,.08,.03),True)
panel(25,565,'TRƯỚC / nhìn vào lòng vỏ',before,(1,-.45,.65),False)
panel(730,565,'SAU / giữ nguyên 4 trụ và gờ bắt vỏ',after,(1,-.45,.65),False)
c.save(H/'Draft_Shell.png')
