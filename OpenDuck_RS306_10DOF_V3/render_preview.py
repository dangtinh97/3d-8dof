"""Render actual CAD meshes (not an AI image)."""
from pathlib import Path
import json
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
"""Render actual FreeCAD tessellation for visual review."""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont
from array import array
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def norm(v):
    l=math.sqrt(dot(v,v))
    return tuple(x/l for x in v)
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sub(a,b): return tuple(x-y for x,y in zip(a,b))

def render(models, camera, width, height, margin=18, offsets=None, shared_frame=None):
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
    if shared_frame is not None:minx,maxx,miny,maxy=shared_frame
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



models=json.loads((H/'mesh_preview.json').read_text())
core=[m for m in models if not m['name'].startswith('ODM_') and m.get('role') not in ('cosmetic','reference')]
c=Image.new('RGB',(1450,1000),'white');d=ImageDraw.Draw(c)
d.text((32,22),'OPEN DUCK MINI V2  /  RS306MD',font=fonts(38,True),fill='#20313f')
d.text((34,73),'V3 COMPACT  •  275 mm body height  •  RS306MD ×10  •  2S',font=fonts(19),fill='#597085')
def panel(x,y,w,h,title,cam,parts):
 d.rounded_rectangle((x,y,x+w,y+h),radius=14,fill='#f5f7fa',outline='#dfe5ec')
 d.text((x+15,y+10),title,font=fonts(24,True),fill='#20313f')
 c.paste(render(parts,cam,w-24,h-54,18),(x+12,y+46))
panel(30,115,630,815,'V3 / complete assembly',(.65,-1,.28),models)
panel(675,115,745,460,'Internal mechanics / all 10 servos',(.6,-1,.4),core)
panel(675,590,355,340,'Side view',(1,0,.0001),models)
panel(1045,590,375,340,'Electronics and chassis',(.6,1,.7),[m for m in core if not m['name'].startswith(('L','R'))])
d.text((32,954),'Engineering draft — not cleared for production or powered motion. Verify physical mounting and shell clearances.',font=fonts(16),fill='#985f2b')
c.save(H/'Preview.png')
