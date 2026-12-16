---
# Student work. Create with:  hugo new student-work/<short-name>/index.md
title: "{{ replace .File.ContentBaseName "-" " " | title }}"
date: {{ .Date }}          # used for sorting; the year shown comes from "year"
draft: true
year: 2026
kind: "Project thesis"     # Project thesis (PA), Bachelor thesis (BA), Master thesis (MA) …
vehicle: ""                # e.g. "Athena" or "Nina"
description: ""            # one or two sentences, shown in lists
students: []               # only with the students' consent
supervisors: []
links: []                  # e.g. [["Report (PDF)", "report.pdf"], ["Code", "https://github.com/…"]]
---

## Goal

What was the task?

## Approach

How was it solved? Which methods, which hardware, which software?

## Results

What works, with numbers and plots where possible.

## Open points

What is left for a follow-up project?
