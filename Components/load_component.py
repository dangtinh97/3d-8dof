"""Stable FreeCAD API for projects to use the catalogue.

import sys
sys.path.insert(0, '/path/to/3d-8dof/Components')
from load_component import read_shapes, link_component, dimensions
# Servo and horn share the same joint placement.
"""
import json
from pathlib import Path
import FreeCAD as App
import Part
ROOT=Path(__file__).resolve().parent

def dimensions(ident):
    return json.loads((ROOT/'catalog.json').read_text())['components'][ident]

def _document(ident):
    dimensions(ident)  # reject unknown IDs
    p=(ROOT/'Models'/(ident+'.FCStd')).resolve()
    if not p.is_file():
        raise ValueError(f'{ident}: no measured/modelled geometry; check catalog')
    for d in App.listDocuments().values():
        if d.FileName and Path(d.FileName).resolve()==p:
            return d,False
    return App.openDocument(str(p)),True

def read_shapes(ident,roles=('body','hardware'),include=None):
    """Return independent local copies, indexed by stable part ID.
    Keepout/optional geometry is opt-in. For placeholder components explicitly
    pass roles=('keepout',). Never silently treat placeholder as solid PCB data.
    """
    doc,opened=_document(ident)
    try:
        return {o.Name:o.Shape.copy() for o in doc.Objects
                if o.TypeId=='Part::Feature'
                and ((include is None and o.MechanicalRole in roles)
                     or (include is not None and o.Name in include))}
    finally:
        if opened:App.closeDocument(doc.Name)

def servo_case():
    """Compatibility helper returning exact nominal body and case screws.
    Shaft, cable and passive horn are excluded; mount as needed separately.
    """
    s=read_shapes('RS306MD')
    body=Part.makeCompound([s[n] for n in ('MotorCase','OutputCover','RearCover','FrontRaised','RearRaised')])
    hardware=Part.makeCompound([s[n] for n in s if n.startswith('CoverScrew')])
    return body,hardware

def link_component(doc,ident,name=None,placement=None,lightweight=False):
    """Live native App::Link; save the target and library in stable paths.
    Linked library doc is deliberately left open. Hide unused proxy features
    in the external component document if desired.
    """
    if not doc.FileName:
        raise ValueError('Save the receiving FreeCAD document before creating external links')
    src,_=_document(ident)
    o=doc.addObject('App::Link',name or ident+'Link')
    target=src.getObject('CollisionEnvelope') if lightweight else src.getObject('Component')
    if target is None:raise ValueError('No lightweight envelope component available')
    o.setLink(target)
    if App.GuiUp:o.ViewObject.Visibility=True
    if placement is not None:o.LinkPlacement=placement
    doc.recompute()
    return o
