---
title: "Athena"
weight: 20
tagline: "Small-scale race cars: Athena and Nova"
description: "Two identical RC-based cars for autonomous racing in the lab, with a ROS 2 stack that runs unchanged on the car and in Isaac Sim."
images: ["athena.jpg"]
scale: "small scale"
tileImageHeight: "230px"   # smaller than Nina in the tile (default 340px), to show the size difference
aliases: ["/athena/"]
facts:
  - ["Cars", "Athena (first car), Nova (second, being built)"]
  - ["Chassis", "Absima ATC 3.4 V2, all-wheel drive, Ackermann steering"]
  - ["Wheelbase / track", "0.26 m / 0.17 m"]
  - ["Computer", "Raspberry Pi 5, 16 GB"]
  - ["Lidar", "LDROBOT STL-19P, 2D, up to 12 m"]
  - ["Motor control", "VESC 6 (brushless motor and steering servo)"]
  - ["Battery", "2S LiPo, 7.4 V, 4000 mAh"]
  - ["Simulation", "NVIDIA Isaac Sim"]
links:
  - ["Documentation", "https://github.com/Autonomous-System-ZHAW/athena-documentation"]
---

Athena is a radio-controlled touring car turned into a small autonomous race car.
A Raspberry Pi 5 runs the ROS 2 stack, a 2D lidar sees the track, and a VESC controller
drives the brushless motor and the steering servo. Nova is the second car, built the same way.

The same autonomy software runs on the real car and in simulation in Isaac Sim. Both sides
use identical topic names, message types and TF frames, so a controller tested in the sim
can go onto the car without changes. Steering characteristic, backlash and dead times of the
real car are measured and modelled in the sim.

{{< figure class="narrow" src="athena-isaac-sim.jpg" alt="Athena rendered in Isaac Sim" caption="Athena in Isaac Sim." >}}

{{< figure class="narrow" src="athena-cad.jpg" alt="Top view of the chassis in CAD with joint markers" caption="The chassis in CAD, top view, as the basis for the simulation model." >}}

{{< figure class="narrow" src="athena-hardware.png" alt="Block diagram: LiPo battery, VESC controller, steering and drive motor, Raspberry Pi 5, lidar, DC-DC converter" caption="Hardware layout: the VESC drives both motors and talks to the Raspberry Pi over USB; a DC-DC converter supplies the Pi from the LiPo." >}}
