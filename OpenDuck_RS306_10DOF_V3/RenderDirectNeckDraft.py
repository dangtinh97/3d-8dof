"""Current CAD views of the direct neck mount; optional previous tessellation for comparison."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
ns={'__file__':str(H/'render_preview.py')}
exec((H/'render_preview.py').read_text().split('models=json.loads')[0],ns)
render,fonts=ns['render'],ns['fonts']
old=json.loads(Path(sys.argv[1]).read_text());new=json.loads((H/'Draft_mesh.json').read_text())
r=json.loads((H/'Draft_build.json').read_text())['neck_direct_mount']
col={'FixedNeck':[.91,.55,.10],'HeadClampUpper':[.22,.50,.77],'HeadClampSpacer1':[.51,.54,.59],'HeadClampSpacer2':[.51,.54,.59],'ODM_head_bot_sheet':[.88,.89,.90]}
def pick(data,names,shifts=None,hardware=False):
 out=[]
 for m in data:
  n=m['name']
  if n not in names and not(hardware and n.startswith('NeckMount') and m['role']=='fastener_visual'):continue
  dz=(shifts or {}).get(n,0)
  if shifts and n.startswith('NeckMount'):
   dz=shifts.get('nut',0) if 'Nut' in n else shifts.get('bolt',0)
  out.append(dict(m,color=col.get(n,m['color']),v=[(x,y,z+dz) for x,y,z in m['v']]))
 return out
c=Image.new('RGB',(1600,1120),'white');draw=ImageDraw.Draw(c)
draw.text((26,18),'CỤM CỔ — BẮT TRỰC TIẾP 4 VÍT M3',font=fonts(33,True),fill='#20313f')
draw.text((28,63),f'114 → 44 mm chiều rộng gá • bỏ 3 chi tiết kẹp • giảm {r["net_removed_cm3"]:.2f} cm³ nhựa CAD',font=fonts(20),fill='#597085')
def panel(x,y,w,h,title,sub,data,cam):
 draw.rounded_rectangle((x,y,x+w,y+h),radius=12,fill='#f5f7fa',outline='#dfe5ec')
 draw.text((x+16,y+12),title,font=fonts(23,True),fill='#20313f')
 draw.text((x+16,y+44),sub,font=fonts(17),fill='#597085')
 c.paste(render(data,cam,w-28,h-80,14),(x+14,y+70))
oldnames={'FixedNeck','HeadClampUpper','HeadClampSpacer1','HeadClampSpacer2','ODM_head_bot_sheet'}
newnames={'FixedNeck','ODM_head_bot_sheet'}
panel(20,110,770,450,'TRƯỚC — hai thanh ngang','Lỗ lớn và thanh kẹp rộng 114 mm',pick(old,oldnames),(.62,-1,.73))
panel(810,110,770,450,'SAU — 4 tay liền đáy đầu','4 vít xuyên và hốc giữ ê-cu tích hợp',pick(new,newnames,hardware=True),(.62,-1,.73))
panel(20,575,770,525,'Gá cổ mới / chi tiết riêng','44 × 41 mm, giữ nguyên gá chân cổ',pick(new,{'FixedNeck'}),(.83,-1,.45))
panel(810,575,770,525,'Tách chi tiết để lắp','Dịch Z minh họa; 4 ê-cu lắp từ phía trong đầu',pick(new,newnames,{'ODM_head_bot_sheet':22,'nut':28,'bolt':-8},True),(.7,-1,.36))
c.save(H/'Draft_Neck.png')
