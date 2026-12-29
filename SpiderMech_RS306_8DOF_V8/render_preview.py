from pathlib import Path
import json,struct
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
g={};exec((H.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0],g)
render=g['render'];fonts=g['fonts']
models=json.loads(Path('/tmp/spider_v8_mesh.json').read_text())
def panel(c,d,x,y,w,h,title,caption,cam,parts):
    d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dbe4ed',width=2)
    d.text((x+15,y+11),title,font=fonts(23,True),fill='#263e52')
    d.text((x+15,y+42),caption,font=fonts(15),fill='#597085')
    c.paste(render(parts,cam,w-24,h-66,15),(x+12,y+58))
c=Image.new('RGB',(1500,1000),'white');d=ImageDraw.Draw(c)
d.text((30,16),'SPIDERMECH V8 / 8 DOF',font=fonts(40,True),fill='#193147')
d.text((32,65),'Flat close rear cheek / 0.5 mm nominal clearance / all V7 electronics mounts',font=fonts(20),fill='#577184')
panel(c,d,30,105,870,530,'Complete assembly','Battery below chassis · bare display',(1,-.65,.36),models)
panel(c,d,920,105,550,530,'Rear view','Power and bus shelf behind display',(-1,.65,.6),models)
panel(c,d,30,650,480,311,'Front','Screen and low battery position',(1,0,.001),models)
panel(c,d,530,650,460,311,'Side','18.5 mm neutral belly clearance',(0,-1,.001),models)
panel(c,d,1010,650,460,311,'One leg','Cable clips at knee and hip',(.75,-1,.3),[m for m in models if m['name'].startswith('FL') and not m['name'].endswith('ChassisWire')])
c.save(H/'SpiderMech_V8_Preview.png')
def load(n,c):
    b=(H/'STL'/(n+'.stl')).read_bytes();vs=[];fs=[]
    for i in range(struct.unpack_from('<I',b,80)[0]):
        a=struct.unpack_from('<12fH',b,84+50*i);j=len(vs);vs.extend([a[3:6],a[6:9],a[9:12]]);fs.append([j,j+1,j+2])
    return [dict(name=n,color=c,v=vs,f=fs)]
c=Image.new('RGB',(1500,1455),'white');d=ImageDraw.Draw(c)
d.text((30,16),'SPIDERMECH V8 / PRINT PARTS',font=fonts(39,True),fill='#193147')
d.text((32,66),'Actual STL geometry · print the interface coupons before printing a full set',font=fonts(20),fill='#577184')
blue=(.11,.48,.69)
for i,(n,t,cap,cam) in enumerate([
    ('BaseChassis','Base chassis ×1','H plate / actuator bays / IMU bosses',(.6,-.8,1.4)),
    ('FLCoxa','U coxa ×4','M3 drive / flat close rear cheek',(.8,-1,.6)),
    ('FLTibia','Tibia ×4','Single 6.5 mm plate / 1.5 mm recess',(0.35,-.85,1.2)),
    ('ScreenMount','Display mount ×1','Open rear frame / 25°',(.7,-.9,1.3)),
    ('FLCoxa','Flat rear cheek','No raised pad / M2 holes / separate horn',(.2,-.4,-1.4)),
    ('BaseChassis','Integrated IMU bosses','Two slotted 4 mm mounts on top',(.45,-.5,1.5)),
    ('BatteryTray','Battery tray ×1','2S 18650 / strap and end-stop slots',(.7,-1,.8)),
    ('PowerBusShelf','Power / bus shelf ×1','34 × 30 mm / slotted tie-down',(.7,-1,.8)),
    ('FLCoxa','Cable clip detail','Ø5.5 mm bore / open mouth',(.8,.8,.5))]):
    x=30+(i%3)*490;y=105+(i//3)*448
    panel(c,d,x,y,470,430,t,cap,cam,load(n,blue))
c.save(H/'SpiderMech_V8_PrintParts.png')

# Dedicated layout, battery and cable exits visible in isolated CAD views.
c=Image.new('RGB',(1500,1070),'white');d=ImageDraw.Draw(c)
d.text((30,16),'SPIDERMECH V8 / PIN & DÂY SERVO',font=fonts(39,True),fill='#193147')
d.text((32,66),'Hình trích từ CAD · cam: vị trí dây mẫu · xanh lá: 18650',font=fonts(20),fill='#577184')
battery=[m for m in models if m['name'].startswith('Battery')]
deck=[m for m in models if m['name'] in ('BaseChassis','PowerBusShelf','PowerBoardBay','BusBoardBay') or m['name'].endswith('ChassisWire')]
coxa=[m for m in models if m['name'] in ('FLCoxa','FLKneeGuideWire','FLCheekWire')]
panel(c,d,30,105,710,430,'Khay pin 2S tháo rời','2 × 18650 · bao tối đa 70 × 40 × 21 mm',(.7,-1,.8),battery)
panel(c,d,760,105,710,430,'Mạch nguồn / bus và khung','4 lỗ thân 10 × 6,5 mm · khay mạch 34 × 30 mm',(-.5,-.9,1),deck)
panel(c,d,30,550,710,480,'Càng hông: lỗ xuyên dây','Lỗ 7 × 5,5 mm ở má dưới · rãnh hở 3,4 mm giữ nguyên',(.65,-1,-1.2),coxa)
panel(c,d,760,550,710,480,'Móc dẫn dây servo gối','Lỗ Ø5,5 mm · miệng hở 3,8 mm',(.9,.75,.38),coxa)
c.save(H/'SpiderMech_V8_Wiring.png')

# PCB interface overview rendered from the actual new CAD.
imu=[m for m in models if m['name'].startswith('IMU')]
section=json.loads(Path('/tmp/spider_v8_imu_detail.json').read_text())
display=[m for m in models if m['name'] in ('DisplayPCB','Display','DisplayActiveArea')]
mount=[m for m in models if m['name']=='ScreenMount']
c=Image.new('RGB',(1500,1070),'white');d=ImageDraw.Draw(c)
d.text((30,16),'SPIDERMECH V8 / GÁ LINH KIỆN',font=fonts(39,True),fill='#193147')
d.text((32,66),'GY-521 8 chân · ES3C28P · hình trích trực tiếp từ CAD',font=fonts(20),fill='#577184')
panel(c,d,30,105,710,430,'GY-521 MPU6050','PCB 20,26 × 15,56 · 2 lỗ Ø3 · chân cắm 2,54 mm',(.45,-.65,1.5),imu)
panel(c,d,760,105,710,430,'GY-521 gắn trên thân','Trụ cao 4 mm · khe 3,3 × 4,1 · vít M2.5 + ê-cu',(.45,-.65,1.4),[section]+imu)
panel(c,d,30,550,710,480,'Hai trụ bắt vít thật trên thân','Cắt vùng giữa khung để xem rõ lỗ xuyên',(.45,-.65,1.3),[section])
panel(c,d,760,550,710,480,'Gá màn hình ES3C28P','4 lỗ Ø3,3 · khoảng tâm 78 × 42 mm',(.95,-.3,.45),mount)
c.save(H/'SpiderMech_V8_Electronics.png')
