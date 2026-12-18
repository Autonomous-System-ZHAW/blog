---
title: "Athena & Nova"
linkTitle: "Athena & Nova"
weight: 20
description: "Two identical RC-based cars for autonomous racing in the lab, with a ROS 2 stack that runs unchanged on the car and in Isaac Sim."
images: ["athena.jpg"]
aliases: ["/athena/"]
---

{{< figure class="photo hero" src="athena.jpg" alt="Athena, a small-scale autonomous race car" >}}

| Key facts | |
|---|---|
| Cars | Athena (first car), Nova (second, being built) |
| Chassis | Absima ATC 3.4 V2, all-wheel drive, Ackermann steering |
| Wheelbase / track | 0.26 m / 0.17 m |
| Computer | Raspberry Pi 5, 16 GB |
| Lidar | LDROBOT STL-19P, 2D, up to 12 m |
| Motor control | VESC 6 (brushless motor and steering servo) |
| Battery | 2S LiPo, 7.4 V, 4000 mAh |
| Simulation | NVIDIA Isaac Sim |

{{< callout type="info" >}}
Full documentation: [athena-documentation on GitHub](https://github.com/Autonomous-System-ZHAW/athena-documentation)
{{< /callout >}}


Athena is a radio-controlled touring car turned into a small autonomous race car.
It drives laps in the lab on its own, with a model predictive controller (MPC) and a
simulation in Isaac Sim that mirrors the real car. Nova is the second car, built the same way.

## The car

The base is an Absima ATC 3.4 touring chassis with all-wheel drive and Ackermann steering,
the same steering geometry as a full-size car. With a wheelbase of 0.26 m and a track of
0.17 m it is small enough for a lab track, but behaves like a real vehicle: it has backlash
in the steering and needs a moment to pull away.

On top sit the Raspberry Pi 5, the 2D lidar and the VESC controller. The whole car exists as a
CAD model, which is also the basis for the simulation. The 360° view is rendered from it;
below, the same model can be turned and zoomed freely.

{{< turntable dir="turntable" alt="Athena, rendered from the CAD model" caption="Athena, rendered from the CAD model." >}}

{{< model src="athena.glb" poster="athena-3d-poster.webp" alt="3D model of Athena" caption="The CAD model in 3D, to zoom in on details." >}}

## Hardware

The hardware is kept simple and off the shelf. A Raspberry Pi 5 with 16 GB runs the whole
ROS 2 stack on the car: sensor drivers, localisation and control.

The LDROBOT STL-19P is a 2D lidar with a range of up to 12 m. It scans the surroundings
in a plane and is the car's only sensor for seeing the track. The VESC 6 drives the brushless
motor and the steering servo and talks to the Pi over USB. Its built-in PID controller keeps
the motor at the commanded speed. A 2S LiPo (7.4 V, 4000 mAh) powers everything; a DC-DC
converter supplies the Pi.

{{< figure src="athena-hardware.png" alt="Block diagram: LiPo battery, VESC controller, steering and drive motor, Raspberry Pi 5, lidar, DC-DC converter" caption="Hardware layout of the car." >}}

## Driving

Athena is controlled by an MPC. At every step it looks a short distance ahead along the
reference line, predicts how the car will move, and picks the steering angle and speed that
keep it closest to the line. In the lab the car drives the "peanut", an oval pinched in the
middle, with a lap of about 12 m at around 1 m/s.

On this track the real car stays within 20 cm of the reference over the whole lap, mostly
5 to 12 cm towards the outside. The details, with video and plots, are in the blog post
[MPC on Athena: simulation vs. the real car](/blog/mpc-test/).

## Simulation

The same autonomy software runs on the real car and in simulation in Isaac Sim. Both sides
use identical topic names, message types and TF frames, so a controller tested in the sim
can go onto the car without changes. Steering characteristic, backlash and dead times of the
real car are measured and modelled in the sim.

The speed model, for example, reproduces how the car responds to a speed command: first a
dead time, then a short delay when pulling away from standstill (the motor is sensorless),
after which the speed follows the command, limited by the motor current. Comparing sim and
real runs shows where the model is still off. The latest fix brought the simulated
acceleration much closer to the real car, but not all the way yet.

{{< figure src="athena-isaac-sim.jpg" alt="Athena rendered in Isaac Sim" caption="Athena in Isaac Sim." >}}
