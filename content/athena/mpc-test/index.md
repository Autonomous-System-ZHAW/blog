---
title: "MPC auf Athena: Simulation und echtes Auto im Vergleich"
date: 2026-12-13
author: "kaey"
draft: false
description: "Der MPC fährt die Peanut-Strecke im Labor. Der Pfad passt gut zur Simulation, beim Beschleunigen hing die Simulation hinterher: Schuld war der Low-Pass-Filter."
tags: ["MPC", "Simulation", "Regelung"]
---

Wir haben den MPC auf Athena getestet, einmal in der Simulation und einmal mit dem
echten Auto im Labor. Beide fahren dieselbe Referenzstrecke, ein Oval mit Einschnürung
in der Mitte ("Peanut"). Die Frage: Verhält sich die Simulation so wie das echte Auto?

## Das echte Auto auf der Strecke

<video src="mpc-testing.mp4" controls muted playsinline preload="metadata" style="max-width:360px"></video>

## Pfad: Simulation und Realität liegen nah beieinander

{{< figure src="path-compare-sim-real.png" alt="Links der gefahrene Pfad von Simulation und echtem Auto über der Referenzstrecke, rechts der seitliche Abstand zur Referenz entlang der Runde" caption="Links: gefahrener Pfad in Runde 1 (grau die Referenz, blau Simulation, orange echtes Auto). Rechts: seitlicher Abstand zur Referenz entlang der Runde, positiv heisst links der Referenz." >}}

Beide Fahrten folgen der Referenz eng. Über die ganze Runde von rund 12 m bleibt die
Abweichung unter 20 cm:

- **Echtes Auto:** liegt fast durchgehend 5–12 cm links der Referenz, also eher aussen.
  Der grösste Wert, rund 17 cm, liegt kurz nach dem Start.
- **Simulation:** schwankt zwischen etwa −6 und +14 cm, das Maximum liegt ebenfalls
  direkt nach dem Start.

Die Kurven sind ähnlich geformt, aber nicht deckungsgleich. Die Simulation bildet das
Lenkverhalten also schon recht gut ab, ganz identisch ist es noch nicht.

## Geschwindigkeit: die Simulation beschleunigte viel zu langsam

Beim ersten Vergleich fiel sofort auf, dass die Simulation viel länger braucht, um auf
Tempo zu kommen.

{{< figure src="speed-plot-sim-real-old-low-pass.png" alt="Geschwindigkeit über der Zeit, oben Simulation mit altem Low-Pass-Filter, unten echtes Auto" caption="Vorher, alter Low-Pass-Filter. Links die Geschwindigkeit, oben Simulation, unten echtes Auto. Rechts das Verhältnis von Lokalisierung zu Ground Truth über der Krümmung." >}}

Das echte Auto (unten) ist nach rund zwei Sekunden auf etwa 1 m/s, schiesst kurz auf
1,15 m/s über und pendelt sich dann ein. Die Simulation (oben) springt zwar schnell auf
0,4 m/s, kriecht danach aber über rund 40 Sekunden hoch, bis sie bei 1 m/s ankommt.

**Die Ursache:** Der MPC gibt die Geschwindigkeit in kleinen Schritten vor. In der
Simulation lief dieser Vorgabe noch ein Low-Pass-Filter nach, der jeden dieser kleinen
Schritte zusätzlich in noch kleinere Schritte aufteilte. Zusammen ergab das eine sehr
träge Beschleunigung, die mit dem echten Auto nichts zu tun hatte.

Der Filter sitzt im Geschwindigkeitsmodell der Simulation. Dieses bildet nach, wie das
echte Auto auf einen Geschwindigkeitsbefehl reagiert: erst eine Totzeit, dann beim
Anfahren eine kurze Verzögerung (der Motor hat keinen Sensor), danach folgt die
Geschwindigkeit dem Befehl. Geändert haben wir nur diesen letzten Teil.

**Vorher** folgte die Geschwindigkeit dem Befehl beim Beschleunigen über einen
Tiefpass mit der Zeitkonstante `TAU_UP`:

```python
error = target - v
if error >= 0.0:
    v += error * (1.0 - math.exp(-dt / TAU_UP))
else:
    step = error * (1.0 - math.exp(-dt / TAU_DOWN))
    v += max(step, -DECEL_MAX * dt)  # coasting: never slower than the rolling friction allows
```

Jeder kleine Schritt des MPC wurde so nur langsam exponentiell angefahren. Bis der
Filter einen Schritt nachgeholt hatte, kam schon der nächste kleine Schritt.

**Nachher** folgt die Geschwindigkeit kleinen Änderungen schnell, mit einer gemeinsamen
Zeitkonstante `TAU_SPEED`, wie es der PID-Regler im VESC tut. Begrenzt wird die
Beschleunigung stattdessen wie beim echten Motor durch das Strom-Limit, also durch eine
maximale Beschleunigung `ACC_MAX`:

```python
error = target - v
step = error * (1.0 - math.exp(-dt / TAU_SPEED))   # fast follow of small changes (VESC PID)
if step >= 0.0:
    v += min(step, ACC_MAX * dt)     # current limit: at most ACC_MAX
else:
    v += max(step, -DECEL_MAX * dt)  # coasting: rolling friction only, no active braking
```

Das Ergebnis mit dem angepassten Modell:

{{< figure src="speed-plot-sim-real.png" alt="Geschwindigkeit über der Zeit, oben Simulation mit angepasstem Low-Pass-Filter, unten echtes Auto" caption="Nachher, angepasster Low-Pass-Filter. Gleicher Aufbau wie oben." >}}

Jetzt erreicht die Simulation 1 m/s nach rund 12 Sekunden statt nach 40. Das ist deutlich
näher am echten Auto, aber noch nicht gleich: Das echte Auto braucht dafür nur etwa zwei
Sekunden, und die Simulation kennt das kurze Überschwingen am Anfang nicht.

Nebenbei zeigen die rechten Plots, wie gut die Lokalisierung die Geschwindigkeit trifft.
In der Simulation liegt sie meist innerhalb von ±3 % der Ground Truth, beim echten
Auto innerhalb von etwa ±5 %, mit einzelnen Ausreissern in den Kurven.

## Wie es weitergeht

Der Pfad passt, die Beschleunigung ist besser, aber noch nicht dort, wo sie sein soll.
Als Nächstes muss die Simulation beim Anfahren noch näher an das echte Auto kommen.
