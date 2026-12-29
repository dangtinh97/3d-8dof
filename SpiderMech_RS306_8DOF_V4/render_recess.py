from pathlib import Path
from PIL import Image,ImageDraw
import struct
H=Path(__file__).resolve().parent
g={};exec((H.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0],g)
render=g['render'];fonts=g['fonts']
def stl(n):
    b=(H/'STL'/n).read_bytes();v=[];f=[]
    for i in range(struct.unpack_from('<I',b,80)[0]):
        a=struct.unpack_from('<12fH',b,84+50*i);j=len(v);v.extend([a[3:6],a[6:9],a[9:12]]);f.append([j,j+1,j+2])
    return [dict(name=n,color=(.11,.48,.69),v=v,f=f)]
im=Image.new('RGB',(1280,680),'white');d=ImageDraw.Draw(im)
d.text((32,20),'V4 / SINGLE TIBIA + RECESSED 25T HORN',font=fonts(31,True),fill='#193147')
d.text((34,62),'Actual STL geometry / M3 interface',font=fonts(18),fill='#577184')
parts=stl('FLTibia.stl')
im.paste(render(parts,(.45,-.8,1.35),700,510,22),(12,104))
# Technical section of the real CAD dimensions; horn sits on pocket floor.
d.text((760,110),'SECTION THROUGH JOINT',font=fonts(20,True),fill='#263e52')
# section coordinate x centered 1005; 11 px per mm; z 10px per mm
cx=1010;y=235;k=11
l=cx-13*k;r=cx+13*k;pl=cx-9.55*k;pr=cx+9.55*k
# cut view is rotated for ease of reading: inner face upward
top=y; floor=y+1.5*22;bottom=y+6.5*22
d.polygon([(l,top),(pl,top),(pl,floor),(pr,floor),(pr,top),(r,top),(r,bottom),(l,bottom)],fill='#367fa6',outline='#23475c',width=2)
# central access through material
c=3*k;d.rectangle((cx-c,floor,cx+c,bottom),fill='white',outline='#23475c',width=2)
# representative flange seating on floor, only 0.2 mm projects above the lip
d.rectangle((cx-9.3*k,floor-1.7*22,cx+9.3*k,floor),fill='#b7c2cc',outline='#6d7f8d',width=2)
d.rectangle((cx-c,floor-1.7*22,cx+c,floor),fill='white',outline='#6d7f8d')
d.text((760,170),'Ø19.1 mm pocket / Ø18.6 mm horn',font=fonts(17,True),fill='#263e52')
d.line((r+12,top,r+12,floor),fill='#263e52',width=2);d.line((r+7,top,r+17,top),fill='#263e52',width=2);d.line((r+7,floor,r+17,floor),fill='#263e52',width=2)
d.text((r+23,top+3),'1.5 mm',font=fonts(15,True),fill='#263e52')
d.line((l-12,floor,l-12,bottom),fill='#263e52',width=2);d.line((l-17,floor,l-7,floor),fill='#263e52',width=2);d.line((l-17,bottom,l-7,bottom),fill='#263e52',width=2)
d.text((l-78,floor+43),'5 mm',font=fonts(15,True),fill='#263e52')
d.text((780,440),'6.5 mm total thickness',font=fonts(20,True),fill='#263e52')
d.text((780,477),'Four M3 holes: Ø3.3 mm\nSeat depth: 1.5 mm\nRadial clearance: 0.25 mm',font=fonts(18),fill='#577184',spacing=7)
d.text((34,640),'Section schematic; dimensions match CAD. Verify horn fit by printing the test coupon first.',font=fonts(18),fill='#806025')
im.save(H/'Horn_Recess_V4.png')
