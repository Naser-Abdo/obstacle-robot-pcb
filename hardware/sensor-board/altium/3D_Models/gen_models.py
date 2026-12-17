"""Generate a coloured STEP model for every component of SensorBoard.PcbDoc.
Each model is built at the component's real pad positions (board coordinates in mm, z = 0 on the top surface),
so Altium can attach it to the footprint with no offset. Usage: python gen_models.py <pad_dump.txt>
(pad dump lines: PAD <tab> designator <tab> pad <tab> net <tab> x <tab> y ...)"""
import math, os, sys, collections
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))
PADS = collections.defaultdict(dict)
for line in open(sys.argv[1]):
    f = line.rstrip("\n").split("\t")
    if f[0] == "PAD": PADS[f[1]][f[2]] = (float(f[4]), float(f[5]))

C = {"lead": (0.75, 0.75, 0.78), "gold": (0.85, 0.68, 0.2), "black": (0.08, 0.08, 0.08), "body_r": (0.85, 0.76, 0.58),
     "blue": (0.15, 0.35, 0.8), "orange": (0.9, 0.55, 0.15), "ecap": (0.1, 0.16, 0.42), "stripe": (0.8, 0.8, 0.82),
     "silver": (0.78, 0.78, 0.8), "red_led": (0.95, 0.1, 0.1), "green": (0.18, 0.55, 0.34), "grey": (0.3, 0.3, 0.32),
     "socket": (0.12, 0.12, 0.12)}
BAND = {0: (0.05, 0.05, 0.05), 1: (0.45, 0.25, 0.1), 2: (0.85, 0.1, 0.1), 3: (0.95, 0.5, 0.05), "gold": (0.83, 0.69, 0.22)}
R_BANDS = {"1k": (1, 0, 2), "10k": (1, 0, 3), "330": (3, 3, 1)}       # digit, digit, multiplier
VALUES = {"R1": "330", "R2": "10k", "R3": "1k", "R4": "1k", "R5": "1k", "R6": "1k"}

def col(c): return cq.Color(*c)
def cyl_between(p, q, d):
    """cylinder of diameter d from 3D point p to q"""
    p, q = cq.Vector(*p), cq.Vector(*q)
    v = q - p
    return cq.Solid.makeCylinder(d / 2, v.Length, p, v.normalized())
def box(cx, cy, z0, sx, sy, sz):
    return cq.Workplane("XY").box(sx, sy, sz).translate((cx, cy, z0 + sz / 2))
def leads_axial(a, b, z, d=0.6):
    """bent leads of an axial part from body ends at height z down through the board"""
    out = []
    for p in (a, b):
        out.append(cyl_between((p[0], p[1], -1.6), (p[0], p[1], z), d))
    out.append(cyl_between((a[0], a[1], z), (b[0], b[1], z), d))
    return out
def save(name, parts):
    assy = cq.Assembly()
    for i, (shape, c) in enumerate(parts):
        assy.add(shape, name=f"{name}_{i}", color=col(c))
    assy.save(os.path.join(OUT, name + ".step"), exportType="STEP")

def axial(des, body_len, body_d, body_c, bands, lead_d=0.6):
    a, b = PADS[des]["1"], PADS[des]["2"]
    z = body_d / 2 + 0.4
    u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    pt = lambda s: (m[0] + u[0] * s, m[1] + u[1] * s, z)
    parts = [(s, C["lead"]) for s in leads_axial(a, b, z, lead_d)]
    parts.append((cyl_between(pt(-body_len / 2), pt(body_len / 2), body_d), body_c))
    for s, w, c in bands:
        parts.append((cyl_between(pt(s - w / 2), pt(s + w / 2), body_d + 0.08), c))
    save(des, parts)

def resistor(des):
    d1, d2, mul = R_BANDS[VALUES[des]]
    bands = [(-2.0, 0.55, BAND[d1]), (-1.1, 0.55, BAND[d2]), (-0.2, 0.55, BAND[mul]), (2.0, 0.55, BAND["gold"])]
    axial(des, 6.3, 2.5, C["body_r"], bands)

def diode(des):            # DO-41, pad 1 = cathode: silver band on the pad-1 end
    axial(des, 5.2, 2.7, C["black"], [(-2.05, 0.7, C["silver"])], 0.8)

def radial_cap(des, color, w, t, h):
    a, b = PADS[des]["1"], PADS[des]["2"]
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    body = (cq.Workplane("XY").box(w, t, h).edges("|Z").fillet(t / 2 - 0.05).edges(">Z").fillet(0.5)
            .rotate((0, 0, 0), (0, 0, 1), ang).translate((m[0], m[1], 1.5 + h / 2)))
    parts = [(body, color)]
    for p in (a, b): parts.append((cyl_between((p[0], p[1], -1.6), (p[0], p[1], 1.8), 0.5), C["lead"]))
    save(des, parts)

def electrolytic(des, d=6.3, h=11.0):
    a, b = PADS[des]["1"], PADS[des]["2"]
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    can = cq.Solid.makeCylinder(d / 2, h, cq.Vector(m[0], m[1], 0.3))
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)     # stripe on the minus (pad 2) side
    stripe = (cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2 + 0.05, h - 0.4, cq.Vector(m[0], m[1], 0.5)))
              .intersect(box(m[0] + ux * d * 0.42, m[1] + uy * d * 0.42, 0.5, abs(ux) * 1.6 + abs(uy) * d + 0.3,
                             abs(uy) * 1.6 + abs(ux) * d + 0.3, h - 0.4)))
    top = cq.Solid.makeCylinder(d / 2 - 0.3, 0.1, cq.Vector(m[0], m[1], h + 0.3))
    parts = [(cq.Workplane("XY").add(can).cut(stripe), C["ecap"]), (stripe, C["stripe"]), (top, C["silver"])]
    for p in (a, b): parts.append((cyl_between((p[0], p[1], -1.6), (p[0], p[1], 0.5), 0.5), C["lead"]))
    save(des, parts)

def led(des):
    a, b = PADS[des]["1"], PADS[des]["2"]
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    flange = cq.Solid.makeCylinder(1.9, 1.0, cq.Vector(m[0], m[1], 1.0))
    body = cq.Solid.makeCylinder(1.5, 3.3, cq.Vector(m[0], m[1], 2.0))
    dome = cq.Solid.makeSphere(1.5, cq.Vector(m[0], m[1], 5.3), angleDegrees1=0, angleDegrees2=90)
    parts = [(cq.Workplane("XY").add(flange).union(cq.Workplane("XY").add(body)).union(cq.Workplane("XY").add(dome)), C["red_led"])]
    for p in (a, b): parts.append((cyl_between((p[0], p[1], -1.6), (p[0], p[1], 1.2), 0.5), C["lead"]))
    save(des, parts)

def crystal(des):
    a, b = PADS[des]["1"], PADS[des]["2"]
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    can = cq.Workplane("XY").slot2D(11.0, 4.6).extrude(3.5).translate((m[0], m[1], 0.4))
    base = cq.Workplane("XY").slot2D(11.6, 5.0).extrude(0.4).translate((m[0], m[1], 0.0))
    parts = [(can, C["silver"]), (base, C["grey"])]
    for p in (a, b): parts.append((cyl_between((p[0], p[1], -1.6), (p[0], p[1], 0.3), 0.45), C["lead"]))
    save(des, parts)

def dip28(des):           # 28-pin socket XU1 with the ATmega328P-PU fitted
    p1, p14, p15 = PADS[des]["1"], PADS[des]["14"], PADS[des]["15"]
    cx, cy = (p1[0] + p14[0]) / 2, (p1[1] + p15[1]) / 2
    L = p14[0] - p1[0] + 2.54
    sock = box(cx, cy, 0, L + 0.6, 10.1, 4.0).cut(box(cx, cy, 1.5, L - 4.5, 3.0, 3.0))
    ic = (box(cx, cy, 4.3, L - 0.4, 6.6, 3.3)
          .cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(0.9, 2.0, cq.Vector(cx - (L - 0.4) / 2, cy, 6.6))))
          .cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(0.5, 0.3, cq.Vector(p1[0] + 1.5, p1[1] + 1.6, 7.35)))))
    parts = [(sock, C["socket"]), (ic, C["black"])]
    for n in range(1, 29):
        x, y = PADS[des][str(n)]
        s = 1 if y > cy else -1
        parts.append((box(x, cy + s * 3.55, 4.0, 0.5, 0.5, 1.6), C["lead"]))           # legs into the socket
        parts.append((box(x, y, 1.0, 0.45, 0.8, 3.0), C["gold"]))                       # socket contacts
        parts.append((box(x, y, -1.6, 0.4, 0.3, 1.6), C["gold"]))
    save(des, parts)

def to220(des):
    p1, p3 = PADS[des]["1"], PADS[des]["3"]
    cx, y = (p1[0] + p3[0]) / 2, p1[1]
    body = box(cx, y + 1.4, 3.0, 10.0, 4.4, 9.0)
    tab = box(cx, y + 3.0, 3.0, 10.0, 1.3, 15.5).cut(
        cq.Workplane("XZ").center(cx, 15.0).circle(1.8).extrude(-10).translate((0, y, 0)))
    parts = [(body, C["black"]), (tab, C["silver"])]
    for n in "123":
        x, yy = PADS[des][n]
        parts.append((box(x, yy, -1.6, 0.8, 0.5, 4.6), C["lead"]))
    save(des, parts)

def male_header(des, pin_len=8.5):
    parts = []
    for p in PADS[des].values():
        parts.append((box(p[0], p[1], 0, 2.5, 2.5, 2.5).edges("|Z").chamfer(0.3), C["black"]))
        parts.append((box(p[0], p[1], -3.0, 0.64, 0.64, 3.0 + pin_len).faces(">Z").chamfer(0.2), C["gold"]))
    save(des, parts)

def female_header(des):
    parts = []
    for p in PADS[des].values():
        parts.append((box(p[0], p[1], 0, 2.5, 2.5, 8.5).cut(box(p[0], p[1], 6.5, 1.0, 1.0, 2.1)), C["black"]))
        parts.append((box(p[0], p[1], -3.0, 0.64, 0.64, 3.2), C["gold"]))
    save(des, parts)

def terminal_block(des):
    a, b = PADS[des]["1"], PADS[des]["2"]
    cx, cy = (a[0] + b[0]) / 2, a[1]
    blk = (box(cx, cy, 0, 10.0, 7.6, 10.0)
           .cut(box(a[0], cy - 3.2, 1.5, 3.4, 2.0, 3.6)).cut(box(b[0], cy - 3.2, 1.5, 3.4, 2.0, 3.6)))
    parts = [(blk, C["green"])]
    for p in (a, b):
        head = cq.Workplane("XY").add(cq.Solid.makeCylinder(1.6, 0.6, cq.Vector(p[0], p[1] + 0.8, 9.6))).cut(box(p[0], p[1] + 0.8, 9.9, 3.4, 0.5, 0.5))
        parts.append((head, C["silver"]))
        parts.append((box(p[0], p[1], -1.6, 1.0, 1.0, 1.8), C["lead"]))
    save(des, parts)

def slide_switch(des):
    p2 = PADS[des]["2"]
    parts = [(box(p2[0], p2[1], 0, 8.6, 3.6, 3.8), C["silver"]), (box(p2[0] - 0.75, p2[1], 3.8, 1.5, 1.4, 2.8), C["black"])]
    for n in ("1", "2", "3", "MP1", "MP2"):
        x, y = PADS[des][n]
        parts.append((box(x, y, -1.6, 0.6 if n[0] != "M" else 1.2, 0.3, 1.8), C["lead"]))
    save(des, parts)

def tactile(des):
    xs = [p[0] for p in PADS[des].values()]; ys = [p[1] for p in PADS[des].values()]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    parts = [(box(cx, cy, 0, 12.0, 12.0, 3.6), C["black"]), (box(cx, cy, 3.6, 12.0, 12.0, 0.3), C["silver"]),
             (cq.Workplane("XY").add(cq.Solid.makeCylinder(3.4, 3.4, cq.Vector(cx, cy, 3.9))), C["grey"])]
    for p in PADS[des].values(): parts.append((box(p[0], p[1], -1.6, 0.7, 0.4, 2.0), C["lead"]))
    save(des, parts)

for r in VALUES: resistor(r)
diode("D1"); led("D2"); crystal("Y1"); dip28("U1"); to220("U2"); electrolytic("C3")
for c in ("C1", "C2", "C4", "C7", "C8", "C9", "C10", "C11", "C12"): radial_cap(c, C["blue"], 5.8, 2.6, 5.0)
for c in ("C5", "C6"): radial_cap(c, C["orange"], 4.5, 2.2, 4.0)
for j in ("J2", "J3", "J4", "J5", "J7", "J8", "J9", "J10", "J11"): male_header(j)
female_header("J6"); terminal_block("J1"); slide_switch("SW1"); tactile("SW2")
print("models written to", OUT)
