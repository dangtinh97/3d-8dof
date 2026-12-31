"""Rebuild only user-measured horn OD, preserving other component files."""
import json
from pathlib import Path
from build_library import H,C,BUILD,verify,save_component
id='Horn_Aluminum_25T';c=C[id];data=BUILD[id](c);verify(id,c,data);entry,visual=save_component(id,c,data)
p=H/'verification.json';r=json.loads(p.read_text());r['components']=[entry if x['id']==id else x for x in r['components']];p.write_text(json.dumps(r,indent=2))
p=H/'preview_mesh.json';r=json.loads(p.read_text());r[id]=visual;p.write_text(json.dumps(r,separators=(',',':')))
print(entry,flush=True)
