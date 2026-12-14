---
title: "Willkommen im Blog"
date: 2026-12-14
draft: false
description: "Worum es hier geht und wie ein Beitrag entsteht."
tags: ["Blog"]
---

Neben den [interaktiven Demos](https://demo.aslz.ch/) schreiben wir hier über das, was im Labor und
bei Formula Student passiert: Messungen, Fehlschläge, Erkenntnisse.

## So entsteht ein Beitrag

Jedes Projekt hat einen eigenen Ordner unter `content/`, jeder Beitrag einen Unterordner darin. Darin liegt eine
`index.md` mit dem Text und daneben alles, was dazugehört: Bilder, Plots, Videos, CSV-Dateien.

```text
content/allgemein/
└── willkommen/
    ├── index.md
    └── skizze.svg
```

Ein Bild aus demselben Ordner bindet man relativ ein:

![Skizze eines Lidar-Strahls](skizze.svg)

Code wird hervorgehoben:

```python
def time_of_flight(distance_m: float) -> float:
    return 2 * distance_m / 299_792_458
```
