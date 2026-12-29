from pathlib import Path
import struct
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
src=(H.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0]
g={};exec(src,g);render=g['render'];fonts=g['fonts']
def load(name,c):
    b=(H/'STL'/(name+'.stl')).read_bytes();N=struct.unpack_from('<I',b,80)[0]
    vs=[];fs=[]
    for i in range(N):
        nums=struct.unpack_from('<12fH',b,84+i*50);j=len(vs)
        vs.extend([nums[3:6],nums[6:9],nums[9:12]]);fs.append([j,j+1,j+2])
    return [{'name':name,'color':c,'v':vs,'f':fs}]
canvas=Image.new('RGB',(1280,870),'white');d=ImageDraw.Draw(canvas)
d.text((28,18),'SPIDERMECH V2 / Printed parts',font=fonts(35,True),fill='#193147')
d.text((30,64),'16 parts · 4 legs · 2 open screen brackets · no screen enclosure',font=fonts(18),fill='#577184')
cards=[
 ('BaseChassis','01 / Base chassis ×1',(.10,.49,.67),'4 servo cups + 4 standoffs'),
 ('TopDeck','02 / Top deck ×1',(.24,.29,.34),'Mounts & cable openings'),
 ('ScreenMountL','03 / Screen mounts ×2',(.10,.49,.67),'2 holes / bracket; 25° tilt'),
 ('FLCoxa','04 / Coxa ×4',(.09,.47,.65),'Dual supports / knee socket'),
 ('FLTibia','05 / Tibia ×4',(.19,.23,.27),'Curved converging dual cheek'),
 ('FLPad','06 / TPU pad ×4',(.12,.14,.17),'Replaceable anti-slip contact')]
for i,(name,title,col,cap) in enumerate(cards):
    x=28+(i%3)*413;y=103+(i//3)*367;w=397;h=350
    d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dbe4ed',width=2)
    d.text((x+13,y+10),title,font=fonts(20,True),fill='#263e52')
    d.text((x+13,y+38),cap,font=fonts(14),fill='#597085')
    cam=(.7,-.85,1.2) if name!='FLTibia' else (.2,-.85,1.5)
    im=render(load(name,col),cam,w-22,h-64,13);canvas.paste(im,(x+11,y+61))
d.text((28,844),'Actual STL geometry; not to a common scale. Print the interface fit coupons before structural parts.',font=fonts(15,True),fill='#886222')
canvas.save(H/'SpiderMech_PrintParts.png')
