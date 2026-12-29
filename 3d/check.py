"""Rebuild the enclosure from its FreeCAD source and check it. Needs FreeCAD 1.0.

freecadcmd 3d/check.py             check that every part is valid and matches its exported file
EXPORT=1 freecadcmd 3d/check.py    write the exported files again
STL=folder freecadcmd 3d/check.py  also write one STL file per part, for the print services that refuse 3MF
"""
import os
import sys
import traceback

import FreeCAD
import Mesh
import MeshPart
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
CAPS = ["VolumeDown", "VolumeUp", "Previous", "PlayStop", "Next", "Set", "Brightness"]
# Name of the file: bodies in FreeCAD
PARTS = {"Body": ["Body"], "Closing": ["Body001"], "Caps": ["Cap" + name for name in CAPS] + ["SnoozeBar"],
         "SpeakerRing": ["SpeakerRing"], "SpeakerGrille": ["SpeakerGrille"]}


def to_mesh(shape):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2)


def check():
    problems = []
    doc = FreeCAD.openDocument(os.path.join(HERE, "alarm-clock.FCStd"))
    for obj in doc.Objects:
        obj.touch()
    doc.recompute(None, True)
    for obj in doc.Objects:
        if "Invalid" in obj.State:
            problems.append(f"{obj.Label}: {obj.getStatusString()}")
    for label, names in PARTS.items():
        shapes = [doc.getObject(name).Shape for name in names]
        if any(s.isNull() or not s.isValid() or len(s.Solids) != 1 for s in shapes):
            problems.append(f"{label}: each part must be one valid solid")
            continue
        if os.environ.get("STL"):
            for name, s in zip(names, shapes):
                to_mesh(s).write(os.path.join(os.environ["STL"], f"{label if len(names) == 1 else name}.stl"))
        shape = Part.makeCompound(shapes)
        # Turn the parts the way they are printed, without support: logos down, flat side of the ring and the grille down.
        angle = {"Caps": 180, "SpeakerRing": -90, "SpeakerGrille": -90}.get(label, 0)
        shape.rotate(FreeCAD.Vector(), FreeCAD.Vector(1, 0, 0), angle)
        path = os.path.join(HERE, f"alarm-clock-{label}.3mf")
        if os.environ.get("EXPORT"):
            to_mesh(shape).write(path)
        mesh = Mesh.Mesh(path)
        if not mesh.isSolid():
            problems.append(f"{label}: the 3MF file has holes in its surface")
        if abs(mesh.Volume / shape.Volume - 1) > 0.01:
            problems.append(f"{label}: the 3MF file does not match the FreeCAD model, export it again")
        print(f"{label}: {shape.Volume / 1000:.1f} cm3")
    return problems


try:
    found = check()
except Exception:
    found = [traceback.format_exc()]
print("\n".join(found) or "No problem found.")
sys.stdout.flush()
os._exit(1 if found else 0)  # freecadcmd ignores exceptions and sys.exit
