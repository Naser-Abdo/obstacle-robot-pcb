"""Mobile robot chassis (top view < 150 x 150 mm) - parametric CadQuery model.

Differential-drive layout modelled on a small factory AGV: two TT gear motors at mid-length,
a ball caster at the rear, the IR sensor board under the front edge and the HC-SR04 on a
front bracket. The 90 x 70 mm sensor-interface PCB sits on M3 standoffs above the battery.
Run:  python robot_chassis.py   -> writes STEP + STL files next to this script.
"""
import os
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))

# ---------------- parameters (mm) ----------------
BASE_L, BASE_W, BASE_T = 140.0, 110.0, 3.0      # acrylic base plate (x = forward)
CORNER_R = 8.0
WHEEL_D, WHEEL_W = 65.0, 26.0                   # TT motor wheel
MOTOR_L, MOTOR_W, MOTOR_H = 70.0, 22.5, 18.8    # TT gear motor body
AXLE_X = 10.0                                   # wheel axle position from base centre
PCB_L, PCB_W, PCB_T = 90.0, 70.0, 1.6
PCB_HOLES = [(6.875, 3.125), (86.875, 3.125), (6.875, 63.125), (86.875, 63.125)]   # from SensorBoard.brd
STANDOFF_H = 25.0
IR_BOARD = (20.0, 50.0, 1.6)                    # donut board with 4 x TCRT5000
IR_SPACING = [-15.0, -7.0, 7.0, 15.0]           # outer pair 30 mm, inner pair 14 mm (18 mm line)
BATT = (48.5, 26.5, 17.5)                       # 9 V battery
WHEEL_TRACK = BASE_W + 2 * 2.0                  # wheel centre plane offset

# ---------------- base plate ----------------
base = (cq.Workplane("XY").box(BASE_L, BASE_W, BASE_T).edges("|Z").fillet(CORNER_R))
# wheel cut-outs
for s in (1, -1):
    base = base.cut(cq.Workplane("XY").center(AXLE_X, s * (BASE_W / 2 - 12)).box(WHEEL_D + 6, 26, BASE_T + 2))
# PCB mounting holes (M3) - PCB centred on base, shifted 8 mm rearwards
PCB_OX, PCB_OY = -PCB_L / 2 - 8.0, -PCB_W / 2
pcb_hole_pts = [(PCB_OX + x, PCB_OY + y) for x, y in PCB_HOLES]
base = base.faces(">Z").workplane().pushPoints(pcb_hole_pts).hole(3.2)
# M3 holes for motor brackets, caster, IR board and ultrasonic bracket
extra = [(AXLE_X - 12, 30), (AXLE_X + 12, 30), (AXLE_X - 12, -30), (AXLE_X + 12, -30),   # motor brackets
         (-55, 12), (-55, -12),                                                        # caster
         (62, 15), (62, -15),                                                          # IR board
         (55, 22), (55, -22)]                                                          # HC-SR04 bracket
base = base.faces(">Z").workplane().pushPoints(extra).hole(3.2)
# wiring pass-through slot for the IR jumper wires
base = base.cut(cq.Workplane("XY").center(48, 0).slot2D(20, 6).extrude(10, both=True))

# ---------------- motors and wheels ----------------
def tt_motor(side):
    y = side * (BASE_W / 2 - 12 - MOTOR_W / 2 - 14)
    body = cq.Workplane("XY").box(MOTOR_L, MOTOR_W, MOTOR_H).translate((AXLE_X - 12, y, -BASE_T / 2 - MOTOR_H / 2))
    bracket = cq.Workplane("XY").box(30, 3, 22).translate((AXLE_X, y + side * (MOTOR_W / 2 + 1.5), -BASE_T / 2 - 11))
    shaft = cq.Workplane("XZ").circle(2.7).extrude(side * -20).translate((AXLE_X, y, -BASE_T / 2 - MOTOR_H / 2))
    return body.union(bracket).union(shaft)

def wheel(side):
    y = side * (BASE_W / 2 - 12 + 0)
    w_ = (cq.Workplane("XZ").circle(WHEEL_D / 2).circle(WHEEL_D / 2 - 5).extrude(WHEEL_W / 2, both=True)
          .union(cq.Workplane("XZ").circle(WHEEL_D / 2 - 5).circle(4).extrude(3, both=True)))
    return w_.translate((AXLE_X, y, -BASE_T / 2 - MOTOR_H / 2))

wheel_z = -BASE_T / 2 - MOTOR_H / 2
ground_z = wheel_z - WHEEL_D / 2

# ---------------- rear ball caster (height matched to wheel radius) ----------------
caster_h = (-BASE_T / 2) - ground_z
caster = (cq.Workplane("XY").circle(6).extrude(-(caster_h - 12)).translate((-55, 0, -BASE_T / 2))
          .union(cq.Workplane("XY").sphere(6).translate((-55, 0, ground_z + 6)))
          .union(cq.Workplane("XY").box(16, 34, 3).translate((-55, 0, -BASE_T / 2 - 1.5))))

# ---------------- IR sensor board (front, underside, sensor faces ~3 mm above the floor) ----------------
ir_z = ground_z + 10
ir = cq.Workplane("XY").box(*IR_BOARD).translate((62, 0, ir_z + IR_BOARD[2] / 2))
for y in IR_SPACING:
    ir = ir.union(cq.Workplane("XY").box(10.2, 5.8, 7).translate((62, y, ir_z - 3.5)))
ir_post = (cq.Workplane("XY").pushPoints([(62, 15), (62, -15)]).circle(2.5)
           .extrude(-((-BASE_T / 2) - (ir_z + IR_BOARD[2]))).translate((0, 0, -BASE_T / 2)))

# ---------------- HC-SR04 on a front bracket ----------------
us_bracket = cq.Workplane("XY").box(10, 50, 3).translate((55, 0, BASE_T / 2 + 1.5)).union(
    cq.Workplane("XY").box(3, 50, 25).translate((60, 0, BASE_T / 2 + 12.5)))
us_pcb = cq.Workplane("XY").box(1.6, 45, 20).translate((62.3, 0, BASE_T / 2 + 14))
us = us_pcb
for y in (-13, 13):
    us = us.union(cq.Workplane("YZ").circle(8).extrude(12).translate((63.1, y, BASE_T / 2 + 14)))

# ---------------- battery, standoffs, PCB ----------------
battery = cq.Workplane("XY").box(*BATT).translate((-20, 0, BASE_T / 2 + BATT[2] / 2))
standoffs = (cq.Workplane("XY").pushPoints(pcb_hole_pts).polygon(6, 5.5).circle(1.6)
             .extrude(STANDOFF_H).translate((0, 0, BASE_T / 2)))
pcb_z = BASE_T / 2 + STANDOFF_H
pcb = (cq.Workplane("XY").box(PCB_L, PCB_W, PCB_T).translate((PCB_OX + PCB_L / 2, PCB_OY + PCB_W / 2, pcb_z + PCB_T / 2))
       .faces(">Z").workplane().pushPoints([(PCB_OX + x - (PCB_OX + PCB_L / 2), PCB_OY + y - (PCB_OY + PCB_W / 2)) for x, y in PCB_HOLES]).hole(3.2))
# main through-hole parts as blocks (MCU socket, regulator, headers) for clearance checks
def on_pcb(x, y, l, w, h): return cq.Workplane("XY").box(l, w, h).translate((PCB_OX + x, PCB_OY + y, pcb_z + PCB_T + h / 2))
pcb_parts = (on_pcb(37, 39, 36, 10, 8)          # ATmega328P in socket
             .union(on_pcb(54, 12, 10, 4.5, 15))   # LM7805
             .union(on_pcb(17, 12, 11, 11, 10))    # battery terminal
             .union(on_pcb(70, 57, 2.5, 10, 8.5))  # HC-SR04 female header
             .union(on_pcb(28, 29, 12, 12, 7)))    # reset switch

# ---------------- assembly ----------------
C = cq.Color
assy = cq.Assembly(name="MobileRobot")
assy.add(base, name="base_plate", color=C(0.80, 0.85, 0.95, 1.0))
for i, s in enumerate((1, -1)):
    assy.add(tt_motor(s), name=f"tt_motor_{i}", color=C("yellow"))
    assy.add(wheel(s), name=f"wheel_{i}", color=C(0.1, 0.1, 0.1))
assy.add(caster, name="ball_caster", color=C(0.7, 0.7, 0.7))
assy.add(ir, name="ir_sensor_board", color=C(0.1, 0.4, 0.1))
assy.add(ir_post, name="ir_standoffs", color=C(0.8, 0.7, 0.3))
assy.add(us_bracket, name="ultrasonic_bracket", color=C(0.3, 0.3, 0.3))
assy.add(us, name="hc_sr04", color=C(0.1, 0.3, 0.7))
assy.add(battery, name="battery_9V", color=C(0.9, 0.3, 0.1))
assy.add(standoffs, name="m3_standoffs", color=C(0.8, 0.7, 0.3))
assy.add(pcb, name="sensor_interface_pcb", color=C(0.0, 0.45, 0.2))
assy.add(pcb_parts, name="pcb_components", color=C(0.15, 0.15, 0.15))

if __name__ == "__main__":
    assy.save(os.path.join(OUT, "MobileRobot_Assembly.step"))
    cq.exporters.export(base, os.path.join(OUT, "Base_Plate.step"))
    cq.exporters.export(base, os.path.join(OUT, "Base_Plate.stl"))
    cq.exporters.export(base.section(), os.path.join(OUT, "Base_Plate_cut.dxf"))
    whole = assy.toCompound()
    bb = whole.BoundingBox()
    print(f"assembly envelope: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm (L x W x H)")
    print(f"ground clearance of IR sensors: {ir_z - 7 - ground_z:.1f} mm")
