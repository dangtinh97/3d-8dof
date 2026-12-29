"""Compare the old and new near-axis cheek geometry from actual CAD meshes."""
import json
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
g={};exec((H.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0],g)
render=g['render'];fonts=g['fonts']
def select(path):
    return [m for m in json.loads(Path(path).read_text()) if m['name'] in ('FLCoxa','FL1Body','FL1CaseScrews','FL1DriveHorn','FL1CenterScrew','FL1Shaft','FLCheekWire')]
before=select(H/'rear_v7_reference_mesh.json');after=select('/tmp/spider_v8_mesh.json')
c=Image.new('RGB',(1500,820),'white');d=ImageDraw.Draw(c)
d.text((30,16),'SPIDERMECH V8 / MÁ DƯỚI SÁT SERVO',font=fonts(39,True),fill='#193147')
d.text((32,66),'Cùng một cụm servo hông · so sánh CAD V7 và V8',font=fonts(21),fill='#577184')
for x,title,desc,models in ((30,'V7 — má thấp và gờ','Khe tới mặt servo 3,5 mm · gờ cao 3,2 mm',before),(760,'V8 — má phẳng sát servo','Nâng 3 mm · khe danh nghĩa 0,5 mm · bỏ gờ',after)):
    d.rounded_rectangle((x,105,x+710,575),radius=14,fill='#f5f7fa',outline='#dbe4ed',width=2)
    d.text((x+15,120),title,font=fonts(26,True),fill='#263e52')
    d.text((x+15,155),desc,font=fonts(18),fill='#597085')
    c.paste(render(models,(.707,-.707,-.03),680,376,15),(x+15,182))
d.rounded_rectangle((30,595,1470,790),radius=14,fill='#f5f7fa',outline='#dbe4ed',width=2)
d.text((50,612),'V8 — chi tiết má dưới',font=fonts(26,True),fill='#263e52')
d.text((50,655),'Rãnh hở 3,4 mm và lỗ xuyên 7 × 5,5 mm giữ nguyên.',font=fonts(20),fill='#263e52')
d.text((50,691),'76 vị trí mẫu kiểm tra riêng má dưới: không giao thoa với servo.',font=fonts(20),fill='#263e52')
d.text((50,727),'Khe nhỏ nhất 0,5 mm trong CAD; chưa thử lắp vật thật.',font=fonts(20),fill='#597085')
c.paste(render([m for m in after if m['name']=='FLCoxa'],(.75,-1,-1.1),300,175,8),(1155,605))
c.save(H/'SpiderMech_V8_RearCheek.png')
