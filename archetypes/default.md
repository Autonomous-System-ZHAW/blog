---
title: "{{ replace .File.ContentBaseName "-" " " | title }}"
date: {{ .Date }}
draft: true
authors:
  - name: ""
description: ""
tags: []
images: []   # preview image for sharing, e.g. ["plot.png"] from this folder
---

Text goes here. Put images in the same folder and include them like this:

![Description](image.jpg)
