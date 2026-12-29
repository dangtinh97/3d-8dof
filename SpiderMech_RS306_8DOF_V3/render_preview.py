from pathlib import Path
import json,struct
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
g={};exec((H.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0],g)
render=g['render'];fonts=g['fonts']
models=json.loads(Path('/tmp/spider_v3_mesh.json').read_text())
def panel(c,d,x,y,w,h,title,caption,cam,parts):
    d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dbe4ed',width=2)
    d.text((x+15,y+11),title,font=fonts(23,True),fill='#263e52')
    d.text((x+15,y+42),caption,font=fonts(15),fill='#597085')
    c.paste(render(parts,cam,w-24,h-66,15),(x+12,y+58))
c=Image.new('RGB',(1500,1000),'white');d=ImageDraw.Draw(c)
d.text((30,16),'SPIDERMECH V3 / 8 DOF',font=fonts(40,True),fill='#193147')
d.text((32,65),'nhen1 reference / aluminum 25T M3 / free horn M2 / bare ES3C28P',font=fonts(20),fill='#577184')
panel(c,d,30,105,870,530,'Complete assembly','Actual CAD geometry · orthogonal hip / knee',(1,-.65,.78),models)
panel(c,d,920,105,550,530,'Top view','Flat open chassis, 4 diagonal legs',(.001,0,1),models)
panel(c,d,30,650,480,311,'Front','Screen on open 25° mount',(1,0,.001),models)
panel(c,d,530,650,460,311,'Side','Pitch pivot / round toe',(0,-1,.001),models)
panel(c,d,1010,650,460,311,'One leg','Two metal drive horns, two free supports',(.6,-1,.75),[m for m in models if m['name'].startswith('FL')])
c.save(H/'SpiderMech_V3_Preview.png')
def load(n,c):
    b=(H/'STL'/(n+'.stl')).read_bytes();vs=[];fs=[]
    for i in range(struct.unpack_from('<I',b,80)[0]):
        a=struct.unpack_from('<12fH',b,84+50*i);j=len(vs);vs.extend([a[3:6],a[6:9],a[9:12]]);fs.append([j,j+1,j+2])
    return [dict(name=n,color=c,v=vs,f=fs)]
c=Image.new('RGB',(1500,1010),'white');d=ImageDraw.Draw(c)
d.text((30,16),'SPIDERMECH V3 / PRINT PARTS',font=fonts(39,True),fill='#193147')
d.text((32,66),'Actual STL geometry · print the interface coupons before printing a full set',font=fonts(20),fill='#577184')
blue=(.11,.48,.69)
for i,(n,t,cap,cam) in enumerate([
    ('BaseChassis','Base chassis ×1','H plate / four actuator pockets',(.6,-.8,1.4)),
    ('FLCoxa','U coxa ×4','M3 drive face / M2 support face',(.8,-1,.6)),
    ('FLTibia','Tibia ×4','70 mm knee-to-toe / curved web',(0.35,-.85,1.2)),
    ('ScreenMount','Display mount ×1','Open rear frame / 25°',(.7,-.9,1.3)),
    ('FreeHorn_Print7','Free horn ×7','Bore fit coupons Ø5.8–6.2 mm',(.6,-.9,1.2)),
    ('IMUStandL','IMU spacers ×2','Board mounts below chassis',(.6,-.8,1.2))]):
    x=30+(i%3)*490;y=105+(i//3)*448
    panel(c,d,x,y,470,430,t,cap,cam,load(n,blue))
c.save(H/'SpiderMech_V3_PrintParts.png')
