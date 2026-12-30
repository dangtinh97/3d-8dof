"""Convert CAD-derived mesh to a self-contained glTF binary (meters, +Y up)."""
import array, json, math, struct, sys
from pathlib import Path
H=Path(__file__).resolve().parent
M=json.loads((H/'mesh_preview.json').read_text())
target=H/(H.name+'.glb')
buf=bytearray();views=[];access=[];materials=[];mesh=[];nodes=[];mats={}
def add(data,target):
    while len(buf)%4:buf.append(0)
    v=len(views);off=len(buf);buf.extend(data)
    views.append(dict(buffer=0,byteOffset=off,byteLength=len(data),target=target));return v
def accessor(v,ctype,count,typ,bounds=None):
    a=dict(bufferView=v,componentType=ctype,count=count,type=typ)
    if bounds:a.update(min=bounds[0],max=bounds[1])
    access.append(a);return len(access)-1
def material(m):
    # FreeCAD RGB is display/sRGB, glTF base color factors are linear.
    rgb=tuple(m['color']);k=(rgb,m.get('role'))
    if k in mats:return mats[k]
    def linear(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    metal=.65 if m['role'] in ('horn','shaft','hardware') else 0
    a=dict(name=m['role'],pbrMetallicRoughness=dict(baseColorFactor=[*(linear(c) for c in rgb),1.0],metallicFactor=metal,roughnessFactor=.40 if metal else .67),doubleSided=False)
    mats[k]=len(materials);materials.append(a);return mats[k]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sub(a,b):return [a[i]-b[i] for i in range(3)]
def packed(typ,seq):
    d=array.array(typ,seq)
    if sys.byteorder!='little':d.byteswap()
    return d.tobytes()
for m in M:
    # x forward, y up, z right, preserving handedness.
    p=[(x/1000,z/1000,-y/1000) for x,y,z in m['v']]
    n=[[0.,0.,0.] for _ in p];indices=[]
    for a,b,c in m['f']:
        cr=cross(sub(p[b],p[a]),sub(p[c],p[a]))
        if sum(x*x for x in cr)<1e-26:continue
        indices.extend((a,b,c))
        for idx in (a,b,c):
            for k in range(3):n[idx][k]+=cr[k]
    for i,v in enumerate(n):
        norm=math.sqrt(sum(x*x for x in v));n[i]=[x/norm for x in v] if norm else [0,1,0]
    mins=[min(v[i] for v in p) for i in range(3)];maxs=[max(v[i] for v in p) for i in range(3)]
    pos=accessor(add(packed('f',(x for v in p for x in v)),34962),5126,len(p),'VEC3',(mins,maxs))
    normal=accessor(add(packed('f',(x for v in n for x in v)),34962),5126,len(p),'VEC3')
    ix=accessor(add(packed('I',indices),34963),5125,len(indices),'SCALAR',( [min(indices)], [max(indices)] ))
    mesh.append(dict(name=m['name'],primitives=[dict(attributes=dict(POSITION=pos,NORMAL=normal),indices=ix,material=material(m),mode=4)]))
    nodes.append(dict(name=m['name'],mesh=len(mesh)-1,extras=dict(label=m['label'],role=m['role'])))
doc=dict(asset=dict(version='2.0',generator='FreeCAD tessellation / OpenDuck RS306'),scene=0,scenes=[dict(name=H.name,nodes=list(range(len(nodes))))],nodes=nodes,meshes=mesh,materials=materials,buffers=[dict(byteLength=len(buf))],bufferViews=views,accessors=access)
js=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
js+=b' '*((-len(js))%4);buf.extend(b'\0'*((-len(buf))%4))
total=12+8+len(js)+8+len(buf)
target.write_bytes(struct.pack('<4sII',b'glTF',2,total)+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
# Validate file layout and all accessor bounds.
raw=target.read_bytes();magic,ver,extent=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and ver==2 and extent==len(raw)
for a in access:
    v=views[a['bufferView']];assert v['byteOffset']+v['byteLength']<=len(buf)
    assert a['count']*(12 if a['type']=='VEC3' else 4)==v['byteLength']
assert len(nodes)==len(M) and len([m for m in M if m['role']=='servo'])==10
print(target.name, len(nodes),'nodes',len(raw),'bytes')
