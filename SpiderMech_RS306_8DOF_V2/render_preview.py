"""Render actual BRep mesh, not a generated concept image."""
from pathlib import Path
import json,sys,runpy,math
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
src=(here.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0]
g={};exec(src,g)
render=g['render'];fonts=g['fonts']
models=json.load(open(sys.argv[1]))
# Display-only graphic for the bare LCD (not additional CAD or printable parts).
# Project the reference eye layout onto the *real* CAD glass face.
theta=math.radians(25);p=(23,0,107.2);u=(0,1,0);v=(-math.sin(theta),0,math.cos(theta));n=(math.cos(theta),0,math.sin(theta))
# P from CAD: TOP=76.2, P.z=107.2
def world(x,y,z):return [p[i]+u[i]*x+v[i]*y+n[i]*z for i in range(3)]
def ring(cx,cy,rx,ry,inner,clr,name,z):
    vs=[];fs=[];m=72
    if inner:
        for i in range(m):
            t=i*2*math.pi/m
            vs.extend([world(cx+rx*math.cos(t),cy+ry*math.sin(t),z),world(cx+rx*inner*math.cos(t),cy+ry*inner*math.sin(t),z)])
        for i in range(m):
            j=(i+1)%m;fs.extend([[2*i,2*j,2*j+1],[2*i,2*j+1,2*i+1]])
    else:
        vs=[world(cx,cy,z)]+[world(cx+rx*math.cos(i*2*math.pi/m),cy+ry*math.sin(i*2*math.pi/m),z) for i in range(m)]
        fs=[[0,1+i,1+(i+1)%m] for i in range(m)]
    models.append(dict(name=name,color=clr,v=vs,f=fs))
for i,x in enumerate((-16,16)):
    ring(x,0,10,11.2,.68,(.18,.88,1.),'LCDGraphic'+str(i),5.96)
    ring(x+2.3,4.4,2.2,2.2,0,(.86,.98,1.),'LCDHighlight'+str(i),5.98)

out=here/'SpiderMech_Preview.png'
canvas=Image.new('RGB',(1560,1040),'white');d=ImageDraw.Draw(canvas)
d.text((34,16),'SPIDERMECH V2 / RS306 · 8 DOF',font=fonts(40,True),fill='#193147')
d.text((37,70),'8 × RS306MD-DF   /   dual horn support   /   bare ES3C28P   /   4 legs',font=fonts(19),fill='#577184')
def panel(x,y,w,h,title,caption,cam,parts=models):
    d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dbe4ed',width=2)
    d.text((x+15,y+11),title,font=fonts(23,True),fill='#263e52')
    d.text((x+15,y+42),caption,font=fonts(15),fill='#597085')
    im=render(parts,cam,w-24,h-64,15)
    canvas.paste(im,(x+12,y+58))
panel(34,110,878,560,'Complete assembly','Actual CAD geometry · LCD face mockup',(1,-.43,.8))
panel(930,110,596,560,'Top view','Four diagonal legs / eight motors',(-.0001,0,1))
panel(34,686,492,309,'Front','Bare LCD · four screws, no enclosure',(1,0,.0001))
panel(540,686,448,309,'Right side','Battery below open chassis',(0,-1,.0001))
panel(1002,686,524,309,'One leg','Aluminum horn + rear free horn / arched tibia',(.7,-1,.55),[m for m in models if m['name'].startswith('FL')])
d.text((35,1005),'CAD prototype · screen graphics are illustrative · physical fit and motion under load not verified.',font=fonts(17,True),fill='#886222')
canvas.save(out)
