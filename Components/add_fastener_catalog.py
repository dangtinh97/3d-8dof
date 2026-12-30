from pathlib import Path
import json
H=Path(__file__).resolve().parent;p=H/'catalog.json';j=json.loads(p.read_text());C=j['components']
cap_source='https://www.wasishop.de/pdf_datenblatt/din912_en.pdf#page=1'
nut_source='https://eshop.boellhoff.de/out/media/pdf/DIN_934_Stahl_8___en.pdf#page=1'
button_source='https://www.keller-kalmbach.com/products/fasteners/screws/round-head-screws/din-en-iso-7380-1-button-head-screw/p/25738035'
for d,pitch,head,k,s,t,af,nut_h,lens in [(2,.4,3.8,2,1.5,1,4,1.6,[4,5,6,8,10,12]),(3,.5,5.5,3,2.5,1.3,5.5,2.4,[4,5,6,8,10,12,16])]:
 for l in lens:
  id=f'Screw_M{d}x{l}_Socket'
  C[id]=dict(label=f'M{d}×{l} socket head cap screw',status='standard_nominal_reference',kind='screw',head_type='socket_cap',diameter=d,pitch=pitch,length=l,head_diameter=head,head_height=k,hex_socket=s,socket_depth=t,standard='ISO 4762 / DIN 912',sources=[cap_source],verify=['measure actual head and length','verify grip/thread engagement'])
 C[f'Nut_M{d}_Hex']=dict(label=f'M{d} hex nut',status='standard_nominal_reference',kind='nut',diameter=d,pitch=pitch,across_flats=af,height=nut_h,standard='DIN 934 (similar to ISO 4032)',sources=[nut_source],verify=['measure actual hex nut width/height'])
for l in [5,6,8,10,12]:
 C[f'Screw_M3x{l}_Button']=dict(label=f'M3×{l} button head socket screw',status='standard_nominal_reference',kind='screw',head_type='button',diameter=3,pitch=.5,length=l,head_diameter=5.7,head_height=1.65,hex_socket=2,socket_depth=1.0,standard='ISO 7380-1',sources=[button_source,'https://www.metal-ad.co.il/data-sheets/approved/Metal-Ad-ISO7380.pdf'],verify=['measure actual screw head and hex depth'])
j['coordinate_convention']['fasteners']='Screw origin = underside of head, +Z head, -Z shank (length excludes head); nut bottom Z=0, axis Z. Detailed visual threads, simplified nominal CAD collision solid.'
(H/'catalog.json').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
