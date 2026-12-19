---
title: "Vehicle-in-the-loop: follow the gap on an empty floor"
date: 2026-12-19
authors:
  - name: "kaey"
draft: false
description: "Athena drives on the empty lab floor and avoids obstacles that exist only in Isaac Sim. Compared with pure simulation runs, the path of the real car deviates by up to 23 cm."
tags: ["Vehicle-in-the-loop", "Follow the gap", "Simulation"]
images: ["drive-poster.jpg"]
---

In a vehicle-in-the-loop (ViL) test the real car drives, but what it sees comes from the
simulation. Vicon measures Athena's pose on the lab floor, Isaac Sim puts the simulated car
at the same pose in a virtual track and simulates the lidar there. The follow-the-gap
controller drives on that simulated scan, and its commands go to the real car.
The floor stays empty: walls and obstacles exist only in the simulation.

## The drive

On 19 December we recorded the ViL runs in rosbags: the lab camera, Vicon, the simulated
scan and the car's commands. Below is run 5 in [Rerun](https://rerun.io): the lab camera
on the left, and on the right the virtual track as the lidar sees it, with the current
scan, the goal and the arc that follow the gap steers along, and Athena's CAD model at the
simulated pose. Below are speed and steering command.
Press play or drag along the time bar at the bottom; drag in the 3D view to turn it.

{{< rerun rrd="drive.rrd" video="drive.mp4" frames="drive-frames.json" video_box="60 70" poster="drive-poster.jpg" alt="Lab camera view of Athena at the start on the empty floor, while the viewer loads" caption="Run 5 on 19 December, 18 s; follow the gap drives from 3 s to 13 s. The cyan line in the video is the trail from Vicon, drawn into the camera image. In the 3D view: grey the virtual walls (every spot the simulated lidar hit repeatedly), green the current scan, orange goal and steering arc of follow the gap; red the path from Vicon, blue the simulated car." >}}

The virtual track is a straight corridor with two boxes as obstacles, one on each side:

{{< figure src="isaac-sim-track.jpg" alt="Isaac Sim: a straight corridor with white walls, two grey boxes on opposite sides and Athena at the red start line" caption="The virtual track in Isaac Sim, with Athena at the start line." >}}

In run 5, follow the gap drives for 10 seconds and covers about 5.7 m, swerving around
both boxes. The commanded speed is a constant 0.6 m/s, and Vicon measures a median of
0.6 m/s while driving. The steering command swings between −14.3° and +14.3°
(±0.25 rad); about a third of the commands sit at one of these limits.

## ViL and pure simulation

For comparison, follow the gap drove the same track five times in pure simulation, without
the real car. Four ViL runs (1, 2, 4 and 5) are compared with them:

{{< figure src="path-sim-and-real-plot.png" alt="Top view of the corridor with the two boxes: five blue simulation paths lying on top of each other, four orange ViL paths that swing wider after the second box" caption="Paths of the five simulation runs (blue, from the simulated odometry) and the four ViL runs (orange, from Vicon). Crosses: first steering. Outlines: the car where it comes closest to a box (Würfel 1 and 2). Grey: the walls as the lidar sees them." >}}

The simulation runs are practically identical: across the five of them the paths scatter
by a median of 0.25 cm, at most 2.1 cm. The ViL runs are not:

| Runs | Deviation of the path, RMS | Largest deviation |
|---|---|---|
| Simulation (5 runs) | 0.1–1.2 cm | 0.3–3.7 cm |
| ViL (4 runs) | 5.3–10.9 cm | 15–23 cm |

The ViL runs pass the first box within a few centimetres of the simulation (−4.4 to
+3.4 cm), but at the second box they are 6–17 cm off, and the gap keeps growing after it.
Their steering differs from the simulation by 0.05–0.11 rad RMS (3–6°), the simulation runs
among themselves by about 0.01 rad.

## The loop in between

How quickly the loop runs:

- **Vicon to Isaac Sim:** the simulated car is placed at the Vicon pose a median of
  52–62 ms later, 95–104 ms for the slowest 10 %.
- **Standing still,** the simulated and the real pose agree to within 0.4–6.4 mm.
- **Follow the gap** reacts to a new scan within a median of 8 ms (10–11 ms for the slowest 10 %).

So the simulated car, and with it the scan, follows the real car with a delay of about 60 ms.

Isaac Sim ran at real time: its real-time factor has a median of 1.0 over the whole
recording. The single values scatter, between about 0.5 and 2.2 for 80 % of them.
