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

models=json.load(open(sys.argv[1]))
# Keep face shading; camera points from object toward camera.
out=sys.argv[2]
canvas=Image.new("RGB",(1600,1150),(255,255,255));d=ImageDraw.Draw(canvas)
d.text((46,28),"RS306MD / 8 DOF BIPED",font=fonts(43,True),fill="#172330")
d.text((48,88),"Juan-inspired mechanical V2  ·  8 servos / 16 H1 horns   ·   2S / ES3C28P / IMU bay",font=fonts(20),fill="#597085")
def panel(x,y,w,h,title,desc,cam,items=models):
    d.rounded_rectangle((x,y,x+w,y+h),radius=13,fill="#f5f7fa",outline="#dfe5ec",width=2)
    d.text((x+19,y+14),title,font=fonts(23,True),fill="#2c4054")
    d.text((x+19,y+45),desc,font=fonts(16),fill="#597085")
    img=render(items,cam,w-26,h-80,16)
    canvas.paste(img,(x+13,y+67))
panel(45,126,695,963,"ASSEMBLY","Neutral / actual CAD geometry",(.53,-1,.24))
panel(757,126,390,590,"FRONT","Joint spacing 74 mm",(0,-1,.0001))
panel(1164,126,390,590,"SIDE","New roll / pitch / pitch / pitch chain",(1,0,.0001))
detail=[o for o in models if o["name"].startswith("L") and (o["name"][1:2].isdigit() or o["name"].startswith("LLink") or o["name"] in ("LFoot","LSole"))]
panel(757,734,390,355,"LEG","Roll hip / pitch knee & ankle",(.8,-1,.22),detail)
top=[o for o in models if not o["name"].startswith(("L1","L2","L3","L4","R1","R2","R3","R4","LLink","RLink","LPad","RPad","LFoot","RFoot","LSole","RSole")) and not o["name"].startswith(("Display","Screen","ES3C","PCB","Touch","LCD","HeadStand"))]
panel(1164,734,390,355,"TORSO","Battery and allocated electronic bays",(.35,-.55,1),top)
d.text((46,1106),"Prototype: confirm horn/case fit, screw lengths, electronics size and load tests before fabrication.",font=fonts(18,True),fill="#866123")
canvas.save(out)
