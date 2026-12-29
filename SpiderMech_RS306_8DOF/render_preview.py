"""Render actual BRep mesh, not a generated concept image."""
from pathlib import Path
import json,sys,runpy
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
src=(here.parent/'EmoDuck_RS306_10DOF'/'render_preview.py').read_text().split('from pathlib import Path')[0]
g={};exec(src,g)
render=g['render'];fonts=g['fonts']
models=json.load(open(sys.argv[1]))
out=here/'SpiderMech_Preview.png'
canvas=Image.new('RGB',(1560,1040),'white');d=ImageDraw.Draw(canvas)
d.text((34,16),'SPIDERMECH / RS306 · 8 DOF',font=fonts(40,True),fill='#193147')
d.text((37,70),'8 × RS306MD-DF   /   dual horn support   /   bare ES3C28P   /   4 legs',font=fonts(19),fill='#577184')
def panel(x,y,w,h,title,caption,cam,parts=models):
    d.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dbe4ed',width=2)
    d.text((x+15,y+11),title,font=fonts(23,True),fill='#263e52')
    d.text((x+15,y+42),caption,font=fonts(15),fill='#597085')
    im=render(parts,cam,w-24,h-64,15)
    canvas.paste(im,(x+12,y+58))
panel(34,110,878,560,'Complete assembly','Actual CAD geometry · front + side',(1,-.55,.65))
panel(930,110,596,560,'Top view','Four diagonal legs / eight motors',(-.0001,0,1))
panel(34,686,492,309,'Front','Bare LCD with 4 mounting points',(1,0,.0001))
panel(540,686,448,309,'Right side','Battery below open chassis',(0,-1,.0001))
panel(1002,686,524,309,'One leg','Aluminum horn + rear free horn / arched tibia',(.7,-1,.55),[m for m in models if m['name'].startswith('FL')])
d.text((35,1005),'CAD prototype: fit coupons first. Physical fit, loading, wiring, recovery and gait are not verified.',font=fonts(17,True),fill='#886222')
canvas.save(out)
