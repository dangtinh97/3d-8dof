"""Restore exact pre-edit native GUI view metadata for the same object names."""
from pathlib import Path
import zipfile,xml.etree.ElementTree as E,sys,copy,os
p=Path(__file__).resolve().parent/'Draft.FCStd';old=Path(sys.argv[1])/'Draft.FCStd';tmp=p.with_suffix('.view.tmp')
with zipfile.ZipFile(old) as a,zipfile.ZipFile(p) as b:
 gui=a.read('GuiDocument.xml')
 getobjs=lambda z:{o.get('name') for o in E.fromstring(z.read('Document.xml')).find('Objects')}
 assert getobjs(a)==getobjs(b)
 extra={'GuiDocument.xml'}|{n.get('file') for n in E.fromstring(gui).iter() if n.get('file')}
 assert all(fn in a.namelist() for fn in extra)
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
  for i in b.infolist():
   if i.filename not in extra:z.writestr(copy.copy(i),b.read(i.filename))
  for fn in extra:z.writestr(fn,a.read(fn))
 with zipfile.ZipFile(tmp) as z:
  assert z.testzip() is None and z.read('Document.xml')==b.read('Document.xml')
os.replace(tmp,p)
print('Preserved view metadata')
