---
title: "{{ replace .File.ContentBaseName "-" " " | title }}"
date: {{ .Date }}
draft: true
author: ""
description: ""
vehicles: []   # e.g. ["athena"] or ["nina"]
tags: []
images: []   # preview image for sharing, e.g. ["plot.png"] from this folder
---

Text goes here. Put images in the same folder and include them like this:

![Description](image.jpg)
