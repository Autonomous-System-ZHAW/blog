---
title: "MPC on Athena: simulation vs. the real car"
date: 2026-12-13
authors:
  - name: "kaey"
draft: false
description: "The MPC drives the peanut track in the lab. The path matches the simulation well, but the simulation lagged behind when accelerating: the low-pass filter was to blame."
tags: ["MPC", "Simulation", "Control"]
aliases: ["/athena/mpc-test/"]
images: ["path-compare-sim-real.png"]
---

We tested the MPC on Athena, once in simulation and once with the real car in the lab.
Both drive the same reference track, an oval pinched in the middle (the "peanut").
The question: does the simulation behave like the real car?

## The real car on the track

On 19 December we recorded a drive with everything in one rosbag: the lab camera,
Vicon and the car's own data. Below it is in [Rerun](https://rerun.io), a viewer for
robot data: the camera on the left with speed and steering below it, and on the right
a 3D view of the lab with the reference path, the path driven so far and Athena's
CAD model at the position Vicon measured. Press play or drag along the time bar at
the bottom; drag in the 3D view to turn it.

{{< rerun rrd="drive.rrd" video="drive.mp4" frames="drive-frames.json" video_box="60 70" poster="drive-poster.jpg" alt="Lab camera view of Athena on the track, while the viewer loads" caption="Drive on 19 December, 57 s; the MPC drives from about 15 s to 55 s. The cyan line in the video is the trail from Vicon, drawn into the camera image. Red: path from Vicon, blue: the car's localisation." >}}

In this drive the MPC covers about 37 m, roughly three laps of the 12 m reference.
Measured with Vicon, the car stays within 16 cm of the reference, with a median of
7 cm. The commanded speed goes up to 1 m/s and the steering command stays within ±15°.
The car's own localisation is a median of 3 cm away from Vicon, and its speed matches
Vicon's to within a few cm/s.

## Path: simulation and reality are close

{{< figure src="path-compare-sim-real.png" alt="Left: the path driven by the simulation and the real car over the reference track. Right: lateral distance to the reference along the lap" caption="Left: driven path in lap 1 (grey the reference, blue simulation, orange real car). Right: lateral distance to the reference along the lap, positive means left of the reference." >}}

Both runs follow the reference closely. Over the whole lap of about 12 m the deviation
stays below 20 cm:

- **Real car:** almost always 5–12 cm left of the reference, i.e. towards the outside.
  The largest value, about 17 cm, comes shortly after the start.
- **Simulation:** varies between about −6 and +14 cm, with its maximum also right
  after the start.

The curves have a similar shape but don't line up exactly. So the simulation already
models the steering behaviour quite well, but not perfectly yet.

## Speed: the simulation accelerated far too slowly

The first comparison showed straight away that the simulation takes much longer to
get up to speed.

{{< figure src="speed-plot-sim-real-old-low-pass.png" alt="Speed over time, top: simulation with the old low-pass filter, bottom: real car" caption="Before, old low-pass filter. Left: speed, top simulation, bottom real car. Right: ratio of localisation to ground truth over curvature." >}}

The real car (bottom) reaches about 1 m/s within roughly two seconds, briefly overshoots
to 1.15 m/s and then settles. The simulation (top) jumps to 0.4 m/s quickly, but then
creeps up over about 40 seconds before it reaches 1 m/s.

**The cause:** the MPC commands the speed in small steps. In the simulation, a low-pass
filter followed that command and split each of those small steps into even smaller ones.
Together this gave a very sluggish acceleration that had nothing to do with the real car.

The filter sits in the simulation's speed model. The model reproduces how the real car
responds to a speed command: first a dead time, then a short delay when starting from
standstill (the motor is sensorless), after which the speed follows the command.
We only changed that last part.

**Before**, when accelerating, the speed followed the command through a low-pass
filter with the time constant `TAU_UP`:

```python
error = target - v
if error >= 0.0:
    v += error * (1.0 - math.exp(-dt / TAU_UP))
else:
    step = error * (1.0 - math.exp(-dt / TAU_DOWN))
    v += max(step, -DECEL_MAX * dt)  # coasting: never slower than the rolling friction allows
```

Each small MPC step was approached only slowly and exponentially. By the time the filter
had caught up with one step, the next small step had already arrived.

**After**, the speed follows small changes quickly, with a single time constant
`TAU_SPEED`, the way the PID controller in the VESC does. Instead, acceleration is
limited the way it is on the real motor, by the current limit, i.e. a maximum
acceleration `ACC_MAX`:

```python
error = target - v
step = error * (1.0 - math.exp(-dt / TAU_SPEED))   # fast follow of small changes (VESC PID)
if step >= 0.0:
    v += min(step, ACC_MAX * dt)     # current limit: at most ACC_MAX
else:
    v += max(step, -DECEL_MAX * dt)  # coasting: rolling friction only, no active braking
```

The result with the adjusted model:

{{< figure src="speed-plot-sim-real.png" alt="Speed over time, top: simulation with the adjusted low-pass filter, bottom: real car" caption="After, adjusted low-pass filter. Same layout as above." >}}

The simulation now reaches 1 m/s after about 12 seconds instead of 40. That is much
closer to the real car, but not the same yet: the real car only needs about two
seconds, and the simulation doesn't show the short overshoot at the start.

As a side note, the plots on the right show how well the localisation estimates the
speed. In simulation it is mostly within ±3 % of ground truth, on the real car within
about ±5 %, with a few outliers in the curves.

## What's next

The path matches, the acceleration is better, but not where it should be yet.
Next, the simulation needs to get closer to the real car when pulling away.
