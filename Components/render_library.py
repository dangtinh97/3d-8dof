"""Render the actual component BRep tessellations, no synthetic imagery."""
import json
from pathlib import Path
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
render_src=H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py'
ns={'__file__':str(render_src)}
exec(render_src.read_text().split('models=json.loads')[0],ns)
render,fonts=ns['render'],ns['fonts']
data=json.loads((H/'preview_mesh.json').read_text())
c=Image.new('RGB',(1500,1090),'white');d=ImageDraw.Draw(c)
d.text((28,22),'IOT / SHARED COMPONENTS',font=fonts(35,True),fill='#20313f')
d.text((30,68),'CAD tham chiếu dùng chung cho vịt và nhện • kích thước mm',font=fonts(20),fill='#597085')
panels=[
 ('RS306MD','35,8 × 19,6 × 25 | gờ 1,5 (tham chiếu)',(1,-.6,.45),[q for q in data['RS306MD'] if q['role'] not in ('keepout','optional_proxy')]+data['Horn_Aluminum_25T']),
 ('Horn nhôm 25T / M3','Ø20 danh nghĩa • PCD 14 • thực đo Ø19,6', (1,.5,.45),data['Horn_Aluminum_25T']),
 ('ES3C28P / ESP32-S3','86 × 50 • 4 lỗ Ø3,2 • tâm 78 × 42',(0.5,-.55,1.4),data['ES3C28P']),
 ('GY-521 / MPU6050','20,26 × 15,56 • 2 lỗ Ø3,0 • bước 15,24 dự kiến',(.5,-.55,1.4),data['GY521_MPU6050']),
 ('Horn sau / BS0168 tùy chọn','Ø17 • không gắn mặc định vào servo',(-1,.4,.5),data['Horn_BS0168_Reference']),
 ('Pin 2S / vùng dự phòng','70 × 40 × 21 • cần đo pack thật',(.5,-.55,1.0),data['Battery_2S_Envelope'])]
for i,(name,sub,cam,ms) in enumerate(panels):
 x=25+(i%2)*750;y=112+(i//2)*315;w=725;h=300
 d.rounded_rectangle((x,y,x+w,y+h),radius=12, fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+14,y+10),name,font=fonts(22,True),fill='#20313f')
 d.text((x+14,y+40),sub,font=fonts(16),fill='#597085')
 c.paste(render(ms,cam,w-24,h-75,10),(x+12,y+68))
d.text((30,1060),'Hình CAD kiểm tra lắp ráp; không phải bản sao đo kiểm hoặc file in các linh kiện điện tử.',font=fonts(16),fill='#985f2b')
c.save(H/'Preview.png')
