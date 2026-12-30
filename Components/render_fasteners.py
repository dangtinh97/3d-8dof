from pathlib import Path
import json
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;src=H.parent/'OpenDuck_RS306_10DOF_V3'/'render_preview.py'
ns={'__file__':str(src)}
exec(src.read_text().split('models=json.loads')[0],ns)
render,fonts=ns['render'],ns['fonts'];data=json.loads((H/'fastener_mesh.json').read_text())
c=Image.new('RGB',(1500,1020),'white');d=ImageDraw.Draw(c)
d.text((27,18),'M2 / M3 – VÍT VÀ Ê-CU',font=fonts(36,True),fill='#20313f')
d.text((30,67),'Ren xoắn 3D, lục giác chìm, chamfer • dựng từ hình học CAD',font=fonts(20),fill='#597085')
def panel(x,y,w,h,title,sub,items,cam):
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+13,y+10),title,font=fonts(23,True),fill='#20313f');d.text((x+13,y+41),sub,font=fonts(17),fill='#597085')
 c.paste(render(items,cam,w-24,h-72,12),(x+12,y+66))
for i,(id,title,sub) in enumerate([('Screw_M2x8_Socket','M2 × 8 / đầu trụ','Ren 0,4 · đầu Ø3,8 · chìm 1,5'),('Screw_M3x10_Socket','M3 × 10 / đầu trụ','Ren 0,5 · đầu Ø5,5 · chìm 2,5'),('Screw_M3x8_Button','M3 × 8 / đầu thấp','Ren 0,5 · đầu Ø5,7 · cao 1,65')]):
 panel(25+490*i,110,470,550,title,sub,data[id],(.7,-1,.6))
panel(25,680,715,300,'Ê-cu M2','Cờ lê 4 · cao 1,6 · ren trong',data['Nut_M2_Hex'],(.7,-1,1.3))
panel(760,680,715,300,'Ê-cu M3','Cờ lê 5,5 · cao 2,4 · ren trong',data['Nut_M3_Hex'],(.7,-1,1.3))
d.text((30,992),'Ren cho hiển thị và bao lắp danh nghĩa; không dùng chế tạo hoặc kiểm tra cấp dung sai ren.',font=fonts(15),fill='#985f2b')
c.save(H/'Fasteners.png')
