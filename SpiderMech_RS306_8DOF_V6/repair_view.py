"""Rebuild FreeCAD view providers using a complete native FreeCAD template.
Geometry and document data remain byte-for-byte unchanged.
Also create a plain native-document fallback without custom GUI metadata.
"""
from pathlib import Path
import zipfile,copy,struct,math,xml.etree.ElementTree as E
H=Path(__file__).resolve().parent
p=H/(H.name+'.FCStd')
template=H.parent/'components/RS306MD/RS306MD_Reference_RevB.FCStd'
plain=H/(H.name+'_Clean.FCStd')
with zipfile.ZipFile(p) as src, zipfile.ZipFile(template) as ref:
    d=E.fromstring(src.read('Document.xml'))
    rgb={}
    for o in d.find('ObjectData'):
        prop=o.find("Properties/Property[@name='RGB']/String")
        if prop is not None:rgb[o.get('name')]=tuple(map(float,prop.get('value').split(',')))
    objects=[o for o in d.find('Objects') if o.get('type')]
    # Preserve only native application data and any referenced shape files.
    old_ui=set()
    if 'GuiDocument.xml' in src.namelist():
        old_ui.add('GuiDocument.xml')
        old_ui.update(n.get('file') for n in E.fromstring(src.read('GuiDocument.xml')).iter() if n.get('file'))
    old_ui.update(n for n in src.namelist() if n.startswith('thumbnails/'))
    native=[i for i in src.infolist() if i.filename not in old_ui]
    with zipfile.ZipFile(plain,'w',compression=zipfile.ZIP_DEFLATED) as dst:
        for info in native:dst.writestr(copy.copy(info),src.read(info.filename))
    t=E.fromstring(ref.read('GuiDocument.xml'))
    group=t.find(".//ViewProvider[@name='Servo']")
    feature=t.find(".//ViewProvider[@name='MotorCase']")
    root=E.Element('Document',SchemaVersion='1',HasExpansion='1')
    E.SubElement(root,'Expand')
    providers=E.SubElement(root,'ViewProviderData',Count=str(len(objects)))
    extra={}
    for rank,o in enumerate(objects):
        name=o.get('name');ty=o.get('type')
        vp=copy.deepcopy(feature if ty=='Part::Feature' else group)
        vp.set('name',name)
        vp.set('treeRank',str(rank))
        vp.set('expanded','0')
        props=vp.find('Properties')
        props.find("Property[@name='Visibility']/Bool").set('value','true')
        if ty=='Part::Feature':
            props.find("Property[@name='DisplayMode']/Integer").set('value','1')
            props.find("Property[@name='Deviation']/Float").set('value','0.1')
        for n in vp.iter():
            fn=n.get('file')
            if not fn:continue
            blob=bytearray(ref.read(fn))
            if n.tag=='MaterialList':
                assert len(blob)==40 and blob[:4]==struct.pack('<I',1)
                r,g,b=[round(255*x) for x in rgb.get(name,(.72,.77,.79))]
                blob[8:12]=bytes([255,b,g,r])
            new='SpiderView_'+name+'_'+fn
            n.set('file',new)
            extra[new]=bytes(blob)
        providers.append(vp)
    # Center camera on the whole assembly rather than the servo origin.
    x,y,z=.94040018,-.19988827,-.27512252;angle=1.3129092;c=math.cos(angle);s=math.sin(angle)
    direction=(y*s+x*z*(1-c),-x*s+y*z*(1-c),c+z*z*(1-c))
    dist=465
    pos=' '.join(str(round(v,6)) for v in (dist*direction[0],dist*direction[1],63+dist*direction[2]))
    camera=f'OrthographicCamera {{\n viewportMapping ADJUST_CAMERA\n position {pos}\n orientation {x} {y} {z} {angle}\n nearDistance 1\n farDistance 1100\n aspectRatio 1\n focalDistance {dist}\n height 340\n}}\n'
    E.SubElement(root,'Camera',settings=camera)
    tmp=p.with_suffix('.view.tmp')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as dst:
        for info in native:dst.writestr(copy.copy(info),src.read(info.filename))
        dst.writestr('GuiDocument.xml',E.tostring(root,encoding='utf-8',xml_declaration=True))
        for n,b in extra.items():dst.writestr(n,b)
    for path in (tmp,plain):
        with zipfile.ZipFile(path) as chk:
            assert chk.testzip() is None
            assert all(chk.read(i.filename)==src.read(i.filename) for i in native)
tmp.replace(p)
print('Repaired full view providers:',len(objects),'and clean native fallback',plain.name)
