"""Render the assembly to PNG views (iso / top / side) with matplotlib - no CAD GUI needed."""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from robot_chassis import assy, OUT

def tris(shape, tol=0.4):
    v, t = shape.tessellate(tol)
    return [[(v[i].x, v[i].y, v[i].z) for i in tri] for tri in t]

items = []
for name, (shape, loc, color) in ((c.name, (c.obj, c.loc, c.color)) for c in assy.traverse_children() if c.obj is not None) if hasattr(assy, "traverse_children") else []:
    pass
def walk(a, loc=None):
    import cadquery as cq
    loc = loc * a.loc if loc else a.loc
    if a.obj is not None:
        sh = a.obj.val() if hasattr(a.obj, "val") else a.obj
        items.append((a.name, sh.moved(loc), a.color.toTuple() if a.color else (0.6, 0.6, 0.6, 1)))
    for ch in a.children: walk(ch, loc)
walk(assy)

views = {"iso": (28, -55), "top": (90, -90), "side": (0, -90), "front": (0, 0)}
for vname, (elev, azim) in views.items():
    fig = plt.figure(figsize=(8, 6), dpi=160); ax = fig.add_subplot(111, projection="3d")
    for name, sh, col in items:
        T = tris(sh)
        pc = Poly3DCollection(T, facecolor=col[:3], edgecolor="none", linewidths=0.1, alpha=max(col[3], 0.35) if len(col) > 3 else 1)
        ax.add_collection3d(pc)
    ax.set_xlim(-75, 75); ax.set_ylim(-75, 75); ax.set_zlim(-60, 40)
    ax.set_box_aspect((150, 150, 100)); ax.view_init(elev=elev, azim=azim)
    ax.set_xlabel("x (mm, forward)"); ax.set_ylabel("y (mm)"); ax.set_zlabel("z (mm)")
    if vname != "iso": ax.set_proj_type("ortho")
    plt.tight_layout(); plt.savefig(os.path.join(OUT, f"render_{vname}.png")); plt.close()
    print("saved", vname)
