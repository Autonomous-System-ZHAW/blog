---
title: "Welcome to the blog"
date: 2026-12-14
draft: false
description: "What this blog is about and how a post comes together."
tags: ["Blog"]
aliases: ["/general/welcome/"]
---

Alongside the [interactive demos](https://demo.aslz.ch/), this is where we write about
what happens in the lab and on our research vehicles: measurements, failures, insights.

## How a post comes together

Each post has its own folder under `content/blog/`.
That subfolder holds an `index.md` with the text, plus everything that belongs to it:
images, plots, videos, CSV files.

```text
content/blog/
└── welcome/
    ├── index.md
    └── sketch.svg
```

An image from the same folder is included with a relative path:

![Sketch of a lidar beam](sketch.svg)

Code gets syntax highlighting:

```python
def time_of_flight(distance_m: float) -> float:
    return 2 * distance_m / 299_792_458
```
