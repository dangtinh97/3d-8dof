"""Render two views of the real coxa STL, including its open integral pad."""
from pathlib import Path
from PIL import Image,ImageDraw
import struct
H=Path(__file__).resolve().parent
g={};exec((H.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0],g)
render=g['render'];fonts=g['fonts']
b=(H/'STL'/'FLCoxa.stl').read_bytes();v=[];f=[]
for i in range(struct.unpack_from('<I',b,80)[0]):
    a=struct.unpack_from('<12fH',b,84+50*i);j=len(v);v.extend([a[3:6],a[6:9],a[9:12]]);f.append([j,j+1,j+2])
m=[dict(name='Coxa',color=(.11,.48,.69),v=v,f=f)]
# Render actual coupon, a shortened representation of the same lower pad.
b=(H/'FitTests'/'RearPad_D6p5.stl').read_bytes();v=[];f=[]
for i in range(struct.unpack_from('<I',b,80)[0]):
    a=struct.unpack_from('<12fH',b,84+50*i);j=len(v);v.extend([a[3:6],a[6:9],a[9:12]]);f.append([j,j+1,j+2])
coupon=[dict(name='Pad',color=(.11,.48,.69),v=v,f=f)]
c=Image.new('RGB',(1280,720),'white');d=ImageDraw.Draw(c)
d.text((26,20),'V5 / INTEGRATED REAR SUPPORT',font=fonts(34,True),fill='#193147')
d.text((30,66),'Actual STL geometry · no separate passive horn, no M2 bolt holes',font=fonts(18),fill='#577184')
for x,y,w,h,ttl,subt,cam,models in [(30,108,650,544,'One-piece coxa','M3 upper ear / fixed raised lower pad',(.8,-1,.34),m),(696,108,554,544,'Rear pad fit coupon','Ø6.5 × 3.2 mm / open cable groove 3.4 mm',(-.9,-.6,1.2),coupon)]:
    d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dbe4ed',width=2)
    d.text((x+15,y+12),ttl,font=fonts(23,True),fill='#263e52');d.text((x+15,y+44),subt,font=fonts(15),fill='#597085')
    c.paste(render(models,cam,w-24,h-68,24),(x+12,y+62))
d.text((30,674),'Pad is an axial support stop, not a radial bearing. Nominal 0.3 mm gap to the rear cover.',font=fonts(16),fill='#806025')
c.save(H/'RearPad_V5.png')
