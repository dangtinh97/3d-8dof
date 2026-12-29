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


from pathlib import Path
models=json.load(open(sys.argv[1]))
out=sys.argv[2]
canvas=Image.new("RGB",(1480,1040),(255,255,255));d=ImageDraw.Draw(canvas)
d.text((35,22),"EmoDuck / 10 DOF",font=fonts(40,True),fill="#172330")
d.text((37,77),"RS306MD-DF  ·  Aluminum 25T horns  ·  ESP32-S3  ·  2S  ·  5 joints per leg",font=fonts(19),fill="#597085")
def panel(x,y,w,h,title,desc,cam,items=models):
    d.rounded_rectangle((x,y,x+w,y+h),radius=13,fill="#f5f7fa",outline="#dfe5ec",width=2)
    d.text((x+16,y+12),title,font=fonts(23,True),fill="#2c4054")
    d.text((x+16,y+43),desc,font=fonts(15),fill="#597085")
    img=render(items,cam,w-24,h-72,16)
    canvas.paste(img,(x+12,y+64))
panel(35,115,650,865,"Complete duck","Removable shell / 10 fully modelled servos",(.7,-1,.28))
lower=[o for o in models if o['name'] not in ('HeadShell','BodyShell','Bill','EyeL','EyeR')]
panel(702,115,365,540,"Open chassis","Battery, ESP32-S3, IMU",(.55,-1,.23),lower)
panel(1082,115,363,540,"Side view","Five joint centers per leg",(1,0,.0001),models)
leg=[o for o in models if o['name'].startswith('L') and o['name']!='LogicPower' and o['name']!='LogicPowerMount']
panel(702,670,365,310,"Left leg","Roll / pitch / knee / pitch / roll",(.7,-1,.3),leg)
top=[o for o in lower if not o['name'].startswith(('L1','L2','L3','L4','L5','R1','R2','R3','R4','R5','LLink','RLink','LFoot','RFoot','LSole','RSole'))]
panel(1082,670,363,310,"Electronics deck","Cover removed",(.35,-.65,1),top)
d.text((35,997),"CAD prototype. Print fit coupons before all structural parts; physical fit/load/combined motion not verified.",font=fonts(17,True),fill="#806025")
canvas.save(out)
