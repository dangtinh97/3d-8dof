"""Restore saved GUI metadata in headless-generated EmoDuck FCStd archives.
Only adds GUI metadata; never changes a Document.xml or BRep entry.
A native desktop macro RestoreV2View.FCMacro is provided as a fallback.
"""
from pathlib import Path
import copy,math,os,shutil,struct,zipfile,xml.etree.ElementTree as E

HERE=Path(__file__).resolve().parent
template=HERE.parent/'components/RS306MD/RS306MD_Reference_RevB.FCStd'
colors={'body':(.12,.13,.15),'structure':(.52,.66,.76),'hardware':(.65,.67,.70),
        'shaft':(.65,.67,.70),'axle':(.12,.13,.15),'cable':(.07,.09,.11),
        'electronics':(.08,.39,.24),'pad':(.07,.09,.11),'strap':(.07,.09,.11),
        'display':(.1,.7,.8),'horn':(.18,.46,.74)}

def parts(z):
    d=E.fromstring(z.read('Document.xml'))
    roles={}
    for obj in d.find('ObjectData'):
        p=obj.find("Properties/Property[@name='RGB']/String")
        if p is not None:roles[obj.get('name')]=p.get('value')
    return [x for x in d.find('Objects') if x.get('type')],roles

def rgb_for(name,roles):
    return tuple(float(v) for v in roles.get(name,'0.72,0.77,0.79').split(','))
def prop(p,name,typ,tag,value):
    el=E.SubElement(p,'Property',name=name,type=typ,status='1')
    E.SubElement(el,tag,value=str(value))
    return el

def restore(path,roles):
    with zipfile.ZipFile(path) as src,zipfile.ZipFile(template) as ref:
        if 'GuiDocument.xml' in src.namelist():
            print('Already has GUI metadata:',path.name);return
        objects,r=parts(src);roles={**roles,**r}
        material_template=ref.read('ShapeAppearance')
        # The reference uses version 3, one material, little-endian RGBA.
        assert len(material_template)==40 and material_template[:4]==struct.pack('<I',1)
        root=E.Element('Document',SchemaVersion='1',HasExpansion='1')
        providers=E.SubElement(root,'ViewProviderData',Count=str(len(objects)))
        extra={}
        for obj in objects:
            n=obj.get('name');t=obj.get('type')
            vp=E.SubElement(providers,'ViewProvider',name=n,expanded='0',treeRank='-1')
            props=E.SubElement(vp,'Properties',Count='0',TransientCount='0')
            visible=t in ('Part::Feature','App::Part','App::DocumentObjectGroup')
            prop(props,'Visibility','App::PropertyBool','Bool','true' if visible else 'false')
            if t=='Part::Feature':
                prop(props,'DisplayMode','App::PropertyEnumeration','Integer',1)
                app=E.SubElement(props,'Property',name='ShapeAppearance',type='App::PropertyMaterialList',status='1')
                fn='Duck_Material_'+n
                E.SubElement(app,'MaterialList',file=fn,version='3')
                r,g,b=[round(255*v) for v in rgb_for(n,roles)]
                blob=bytearray(material_template);blob[8:12]=bytes([255,b,g,r])
                extra[fn]=bytes(blob)
            props.set('Count',str(len(props)))
        # Fit a 281 mm tall assembly in an orthographic 3/4 view.
        # Rotation from the working reference Robot8DOF FreeCAD camera.
        # Center the camera on z=140.
        axis=(.94040018,-.19988827,-.27512252); angle=1.3129092
        x,y,z=axis;c=math.cos(angle);s=math.sin(angle)
        direction=(y*s+x*z*(1-c),-x*s+y*z*(1-c),c+z*z*(1-c))
        dist=400
        pos=' '.join(str(round(v,6)) for v in (dist*direction[0],dist*direction[1],165+dist*direction[2]))
        camera=f'OrthographicCamera {{\n  viewportMapping ADJUST_CAMERA\n  position {pos}\n  orientation {x} {y} {z} {angle}\n  nearDistance 1\n  farDistance 900\n  aspectRatio 1\n  focalDistance {dist}\n  height 420\n}}\n'
        E.SubElement(root,'Camera',settings=camera)
        tmp=path.with_suffix('.view.tmp')
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as dst:
            for info in src.infolist():dst.writestr(copy.copy(info),src.read(info.filename))
            dst.writestr('GuiDocument.xml',E.tostring(root,encoding='utf-8',xml_declaration=True))
            for n,b in extra.items():dst.writestr(n,b)
        with zipfile.ZipFile(tmp) as check:
            assert check.testzip() is None
            assert all(check.read(n)==src.read(n) for n in src.namelist())
        
    os.replace(tmp,path)
    print('Restored',path.name,len(objects),'view providers; geometry unchanged.')

if __name__=='__main__':
    for n in ('EmoDuck_RS306_10DOF.FCStd','EmoDuck_RS306_10DOF_Lower.FCStd'):
        p=HERE/n
        with zipfile.ZipFile(p) as z:_,roles=parts(z)
        restore(p,roles)
