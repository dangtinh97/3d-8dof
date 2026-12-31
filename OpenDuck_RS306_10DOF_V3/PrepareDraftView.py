"""Store GUI metadata with the checked screw envelopes hidden (working Draft only)."""
from pathlib import Path
import zipfile,xml.etree.ElementTree as E,copy,os,json
import restore_view as r
H=Path(__file__).resolve().parent;p=H/'Draft.FCStd'
with zipfile.ZipFile(p) as z:_,roles=r.parts(z)
r.restore(p,roles)
tmp=p.with_suffix('.view.tmp')
with zipfile.ZipFile(p) as src:
 doc=E.fromstring(src.read('Document.xml'))
 hidden={o.get('name') for o in doc.find('ObjectData') if (o.find("Properties/Property[@name='VisualHidden']/String") is not None and o.find("Properties/Property[@name='VisualHidden']/String").get('value')=='true')}
 gui=E.fromstring(src.read('GuiDocument.xml'));count=0
 for vp in gui.find('ViewProviderData'):
  if vp.get('name') in hidden:
   b=vp.find("Properties/Property[@name='Visibility']/Bool")
   if b is not None:b.set('value','false');count+=1
 cam=gui.find('Camera')
 if cam is not None:cam.set('settings',cam.get('settings').replace('height 420','height 345'))
 br=json.loads((H/"Draft_build.json").read_text())
 expected=len(br["antenna_fastener_update"]["hidden_proxies"])+len(br.get("neck_direct_mount",{}).get("hidden_proxies",[]))
 assert count==len(hidden)==expected
 with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as dst:
  for info in src.infolist():
   dst.writestr(copy.copy(info),E.tostring(gui,encoding='utf-8',xml_declaration=True) if info.filename=='GuiDocument.xml' else src.read(info.filename))
 with zipfile.ZipFile(tmp) as check:
  assert check.testzip() is None and check.read('Document.xml')==src.read('Document.xml')
os.replace(tmp,p)
print('Draft GUI',count,'hidden collision envelopes; detailed fasteners remain visible.')
