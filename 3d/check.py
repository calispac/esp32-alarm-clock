"""Rebuild the enclosure from its FreeCAD source and check it. Needs FreeCAD 1.0.

freecadcmd 3d/check.py             check that every part is valid and matches its exported file
EXPORT=1 freecadcmd 3d/check.py    write the exported files again
"""
import os
import sys
import traceback

import FreeCAD
import Mesh
import MeshPart

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = {"Body": "Body", "Body001": "Closing", "Body003": "Button"}  # name in FreeCAD: name of the file


def check():
    problems = []
    doc = FreeCAD.openDocument(os.path.join(HERE, "alarm-clock.FCStd"))
    for obj in doc.Objects:
        obj.touch()
    doc.recompute(None, True)
    for obj in doc.Objects:
        if "Invalid" in obj.State:
            problems.append(f"{obj.Label}: {obj.getStatusString()}")
    for name, label in PARTS.items():
        shape = doc.getObject(name).Shape
        if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1:
            problems.append(f"{label}: must be one valid solid")
            continue
        path = os.path.join(HERE, f"alarm-clock-{label}.3mf")
        if os.environ.get("EXPORT"):
            MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2).write(path)
            if name == "Body":
                shape.exportStep(path.replace(".3mf", ".step"))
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
