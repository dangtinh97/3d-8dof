"""Render an inspection sheet from FreeCAD's triangulated reference geometry.
Run macro with RS306MD_MESH_JSON set, then:
python3 render_reference.py /path/to/mesh.json RS306MD_Reference.png
Requires Pillow; no external images or invented model geometry.
"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont
from array import array
from pathlib import Path

models=json.load(open(sys.argv[1]))
OUT=sys.argv[2]
REV='B' if len(sys.argv)>3 and sys.argv[3].upper()=='B' else 'A'
ENVELOPE='35.8 × 19.6 × 25 mm, later builder report' if REV=='B' else '36.8 × 19.5 × 25 mm reported envelope'
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def norm(v):
    l=math.sqrt(dot(v,v))
    return tuple(x/l for x in v)
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sub(a,b): return tuple(x-y for x,y in zip(a,b))

def render(models, camera, width, height, margin=18, offsets=None):
    camera=norm(camera)
    u=norm(cross((0,0,1),camera))
    v=norm(cross(camera,u))
    offsets=offsets or {}
    def project(o,p):
        p=(p[0]+offsets.get(o['name'],0),p[1],p[2])
        return (dot(p,u),-dot(p,v),dot(p,camera))
    allp=[project(o,p) for o in models for p in o['v']]
    minx=min(p[0] for p in allp);maxx=max(p[0] for p in allp)
    miny=min(p[1] for p in allp);maxy=max(p[1] for p in allp)
    scale=min((width-2*margin)/(maxx-minx),(height-2*margin)/(maxy-miny))
    cx=(minx+maxx)/2;cy=(miny+maxy)/2
    im=Image.new('RGB',(width,height),(245,247,250)); px=im.load()
    depth=array('f',[-1e9])*(width*height)
    light=norm(tuple(a+b for a,b in zip(camera,(-.55,-.60,.85))))
    for o in models:
        p=[project(o,p) for p in o['v']]
        screen=[((x-cx)*scale+width/2,(y-cy)*scale+height/2,z) for x,y,z in p]
        for face in o['f']:
            ia,ib,ic=face; A,B,C=(screen[i] for i in face)
            normal=cross(sub(o['v'][ib],o['v'][ia]),sub(o['v'][ic],o['v'][ia]))
            if dot(normal,normal)<1e-16: continue
            n=norm(normal)
            # BRep tessellation has outward normals. Cull rear faces.
            if dot(n,camera)<=0: continue
            diffuse=max(0,dot(n,light))
            intens=.64+.42*diffuse
            col=tuple(min(255,round((c*0.84+0.07)*255*intens)) for c in o['color'])
            x0,y0,z0=A;x1,y1,z1=B;x2,y2,z2=C
            den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
            if abs(den)<1e-7: continue
            for y in range(max(0,math.floor(min(y0,y1,y2))),min(height,math.ceil(max(y0,y1,y2))+1)):
                for x in range(max(0,math.floor(min(x0,x1,x2))),min(width,math.ceil(max(x0,x1,x2))+1)):
                    w0=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/den
                    w1=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/den
                    w2=1-w0-w1
                    if min(w0,w1,w2)<-1e-7: continue
                    z=w0*z0+w1*z1+w2*z2
                    k=y*width+x
                    if z>depth[k]:
                        depth[k]=z;px[x,y]=col
    return im

def fonts(size,bold=False):
    path='/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf'
    return ImageFont.truetype(path,size)
canvas=Image.new('RGB',(1440,1160),(255,255,255));d=ImageDraw.Draw(canvas)
d.text((48,30),'FUTABA RS306MD',font=fonts(44,True),fill='#172330')
d.text((50,88),f'MECHANICAL REFERENCE  /  {REV}  •  EXTERNAL GEOMETRY',font=fonts(19),fill='#597085')
def panel(x,y,w,h,title,desc,items,cam,offsets=None):
    d.rounded_rectangle((x,y,x+w,y+h),radius=15,outline='#dfe5ec',width=2,fill='#f5f7fa')
    d.text((x+25,y+18),title,font=fonts(24,True),fill='#23384d')
    d.text((x+25,y+51),desc,font=fonts(17),fill='#597085')
    img=render(items,cam,w-48,h-100,23,offsets)
    canvas.paste(img,(x+24,y+79))
whole=models
case=[o for o in models if o['name'] not in ('BS3354','BS0532','BS0168')]
drive=[o for o in models if o['name']=='BS3354']
free=[o for o in models if o['name']=='BS0168']
panel(48,125,670,464,'01  /  OUTPUT SIDE','Case + BS3354 horn and center retaining screw',whole,(1,-.55,.35))
panel(736,125,656,464,'02  /  OPPOSITE SIDE','BS0168 free horn with cable exit at axle',whole,(-1,.55,.35))
panel(48,606,424,462,'03  /  SERVO',ENVELOPE,case,(1,-.5,.3))
panel(490,606,442,462,'04  /  BS3354','Ø16  •  4 × Ø1.7  •  8.8 square pitch',drive,(1,-.28,.20))
panel(950,606,442,462,'05  /  BS0168','Ø17  •  7 × Ø1.7  •  2.5 cable slot',free,(-1,.28,.2))
d.text((48,1090),'RS30x drawings: 29.3 mm reference span. Shaft spline, housing axis and physical fit remain unverified.',font=fonts(19),fill='#865b20')
d.text((48,1120),'Not a printable servo or horn manufacturing model.',font=fonts(17,True),fill='#865b20')
canvas.save(OUT)
