"""Inspection render of actual FreeCAD tessellations, no hand-modeled geometry."""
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
canvas=Image.new("RGB",(1440,1050),(255,255,255))
d=ImageDraw.Draw(canvas)
d.text((45,25),"RS306MD  /  HORN FIT KIT",font=fonts(42,True),fill="#172330")
d.text((47,81),"25T candidate  •  original and reinforced test geometry  •  mm",font=fonts(21),fill="#597085")
def panel(x,y,w,h,model,title,desc,cam):
    d.rounded_rectangle((x,y,x+w,y+h),radius=13,outline="#dfe5ec",width=2,fill="#f5f7fa")
    d.text((x+18,y+13),title,font=fonts(21,True),fill="#22364a")
    d.text((x+18,y+41),desc,font=fonts(15),fill="#597085")
    im=render([model],cam,w-30,h-75,12)
    canvas.paste(im,(x+15,y+65))
for i,(title,desc) in enumerate([
   ("DRIVEN / original","Ø16 · 25T · 4 holes"),
   ("FREE / original","Ø17 · 7 holes · open slot"),
   ("DRIVEN / reinforced","2.5 flange · screw seat retained"),
   ("FREE / reinforced","2.5 flange · open slot")]):
    panel(45+i*340,124,330,390,models[i],title,desc,(.24,-.37,1))
panel(45,532,1350,410,models[4],"PRINT FIRST / 10-fit coupon plate","Top row: driven +0.00 / +0.10 / +0.20 / +0.30 / +0.40 mm (diameter)",(0,-.2,1))
d.text((64,948),"Bottom row: free axle bore 5.80 / 5.90 / 6.00 / 6.10 / 6.20 mm.",font=fonts(19),fill="#36536a")
d.text((64,980),"Not load-certified. Standard spline assumed; verify actual servo fit before installing.",font=fonts(20,True),fill="#865b20")
canvas.save(sys.argv[2])
