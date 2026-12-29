"""Add saved camera, visibility/material info to headless CAD (geometry unchanged)."""
from pathlib import Path
import zipfile,copy,struct,math,xml.etree.ElementTree as E
H=Path(__file__).resolve().parent
p=H/'SpiderMech_RS306_8DOF_V4.FCStd'
template=H.parent/'components/RS306MD/RS306MD_Reference_RevB.FCStd'
with zipfile.ZipFile(p) as src,zipfile.ZipFile(template) as ref:
    if 'GuiDocument.xml' in src.namelist():raise SystemExit('Already has view')
    d=E.fromstring(src.read('Document.xml'))
    rgb={}
    for o in d.find('ObjectData'):
        prop=o.find("Properties/Property[@name='RGB']/String")
        if prop is not None:rgb[o.get('name')]=tuple(map(float,prop.get('value').split(',')))
    objects=[o for o in d.find('Objects') if o.get('type')]
    material=ref.read('ShapeAppearance')
    assert len(material)==40 and material[:4]==struct.pack('<I',1)
    root=E.Element('Document',SchemaVersion='1',HasExpansion='1')
    providers=E.SubElement(root,'ViewProviderData',Count=str(len(objects)))
    extra={}
    def setp(pr,name,ty,tag,val):
        el=E.SubElement(pr,'Property',name=name,type=ty,status='1')
        E.SubElement(el,tag,value=str(val))
    for o in objects:
        name=o.get('name');ty=o.get('type')
        vp=E.SubElement(providers,'ViewProvider',name=name,expanded='0',treeRank='-1')
        pr=E.SubElement(vp,'Properties',Count='0',TransientCount='0')
        setp(pr,'Visibility','App::PropertyBool','Bool','true')
        if ty=='Part::Feature':
            setp(pr,'DisplayMode','App::PropertyEnumeration','Integer',1)
            mat=E.SubElement(pr,'Property',name='ShapeAppearance',type='App::PropertyMaterialList',status='1')
            fn='SpiderMaterial_'+name;E.SubElement(mat,'MaterialList',file=fn,version='3')
            r,g,b=[round(255*x) for x in rgb.get(name,(.72,.77,.79))]
            blob=bytearray(material);blob[8:12]=bytes([255,b,g,r]);extra[fn]=bytes(blob)
        pr.set('Count',str(len(pr)))
    # Known working FreeCAD axis-angle camera from project, different focal point.
    x,y,z=.94040018,-.19988827,-.27512252;angle=1.3129092;c=math.cos(angle);s=math.sin(angle)
    direction=(y*s+x*z*(1-c),-x*s+y*z*(1-c),c+z*z*(1-c))
    dist=465
    pos=' '.join(str(round(v,6)) for v in (dist*direction[0],dist*direction[1],65+dist*direction[2]))
    camera=f'OrthographicCamera {{\n viewportMapping ADJUST_CAMERA\n position {pos}\n orientation {x} {y} {z} {angle}\n nearDistance 1\n farDistance 1100\n aspectRatio 1\n focalDistance {dist}\n height 300\n}}\n'
    E.SubElement(root,'Camera',settings=camera)
    tmp=p.with_suffix('.view.tmp')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():dst.writestr(copy.copy(info),src.read(info.filename))
        dst.writestr('GuiDocument.xml',E.tostring(root,encoding='utf-8',xml_declaration=True))
        for n,b in extra.items():dst.writestr(n,b)
    with zipfile.ZipFile(tmp) as chk:
        assert chk.testzip() is None
        assert all(chk.read(n)==src.read(n) for n in src.namelist())
tmp.replace(p)
print('Verified saved view metadata:',len(objects))
