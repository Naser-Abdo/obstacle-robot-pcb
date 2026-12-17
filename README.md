# Obstacle-Avoiding Robot with Custom Sensor-Interface PCB

A two-wheel mobile robot that drives forward, detects obstacles with an ultrasonic sensor, and turns toward the clearer side. The repo has the Arduino firmware, a custom ATmega328P sensor-interface PCB (Altium, with an Eagle version) and the mechanical CAD for the chassis.

![Sensor board 3D view](docs/images/pcb_3d.png)

## What the robot does

- Press the button to start or stop the robot.
- While running it drives forward at a speed set by the potentiometer.
- An HC-SR04 ultrasonic sensor on a servo measures the distance ahead. A 7-segment display shows it (one digit = 10 cm).
- When something is closer than 20 cm, the LED lights up and the robot avoids it.

## How the avoid logic works

`firmware/Obstacle_Robot/Obstacle_Robot.ino`:

1. Read the distance with the HC-SR04. No echo within 30 ms counts as "clear" (400 cm).
2. Distance > 20 cm: drive both motors forward at the pot speed (mapped to PWM 100–255 so the motors always turn).
3. Distance ≤ 20 cm:
   - stop, then reverse for 400 ms
   - turn the servo to 150° (left) and 30° (right) and measure each side
   - centre the servo and spin in place toward the side with more room for 400 ms
4. Repeat every ~60 ms.

`firmware/L293D_2motors/L293D_2motors.ino` is a standalone test sketch that runs the two DC motors through the L293D.

![Robot wiring](docs/images/tinkercad_robot_wiring.jpg)

## Pin map (Arduino UNO / ATmega328P)

| Function | Pins |
|---|---|
| Motor A (L293D) | EN1 = D11 (PWM), IN1 = D8, IN2 = D7 |
| Motor B (L293D) | EN2 = D3 (PWM), IN3 = D12, IN4 = D4 |
| HC-SR04 | Trig = D10, Echo = D9 |
| Servo (sensor scan) | Signal = D13 |
| 7-segment (common cathode) | a–e = A1–A5, f = D5, g = D6 (220 Ω to GND) |
| Speed potentiometer | Wiper = A0 |
| Obstacle LED | D1 → 220 Ω → LED → GND |
| Start/stop button | D2 → button → GND (internal pull-up) |

## Sensor-interface PCB

- ATmega328P-PU (socketed) with a 16 MHz crystal, reset button and LM7805 5 V regulator
- Reverse-polarity protection (1N5819), slide power switch, power LED
- Four analog IR sensor headers with RC filtering (1 kΩ + 100 nF) on A0–A3
- HC-SR04 ultrasonic header
- ICSP header (USBasp), serial header (CH340 cable) and I/O breakouts for D4–D13 and A4–A5
- 2-layer board designed in Altium Designer; DRC passes with 0 violations and 0 warnings
- Also recreated in Eagle (`hardware/sensor-board/eagle`)
- The schematic is shown below as an image (`docs/images/schematic.png`)

| Top | Bottom |
|---|---|
| ![PCB top](docs/images/pcb_top.png) | ![PCB bottom](docs/images/pcb_bottom.png) |

![Schematic](docs/images/schematic.png)

## Mechanical

`mechanical/` has the chassis base plate (STEP, STL, DXF for laser cutting), the full robot assembly (STEP) and the Python scripts used to generate the chassis model and renders.

![Chassis render](mechanical/render_iso.png)

## Folder layout

```
firmware/
  Obstacle_Robot/Obstacle_Robot.ino     robot firmware
  L293D_2motors/L293D_2motors.ino       motor driver test
hardware/
  sensor-board/altium/                  Altium PCB, libraries, BOM, DRC report, 3D models
  sensor-board/eagle/                   Eagle schematic and board
mechanical/                             chassis CAD (STEP, STL, DXF) and generator scripts
docs/images/                            schematics, PCB views and wiring diagrams
```

## Tools

Arduino IDE (C++), Altium Designer, Autodesk Eagle, Tinkercad Circuits, Python (CAD generation).
