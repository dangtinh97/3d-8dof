"""Export the working Draft GLB without overwriting the archive GLB."""
from pathlib import Path
H=Path(__file__).resolve().parent
source=(H/'export_glb.py').read_text().replace("'mesh_preview.json'","'Draft_mesh.json'").replace("H/(H.name+'.glb')","H/'Draft.glb'")
exec(compile(source,str(H/'export_glb.py'),'exec'),{'__file__':str(H/'export_glb.py')})
