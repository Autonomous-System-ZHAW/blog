# Blog · Autonomous Systems ZHAW

Published at **https://blog.aslz.ch/**. Built automatically by GitHub Actions on every
push to `main` (`.github/workflows/pages.yml`). The interactive demos live in a separate
repo and are published at https://demo.aslz.ch/.

## What goes where?

| What | Where |
|------|-------|
| Raw material (notes, photos, data), not published | `raw/<project>/<topic>/`, see `raw/README.md` |
| A project blog | `content/<project>/` with an `_index.md` (title, description) |
| A post (text + images, plots, CSV) | `content/<project>/<post>/index.md`, files next to it |
| Files used by several posts (PDFs, datasets) | `static/files/` → `/files/<file>` |
| Look and feel | `assets/css/blog.css`, `layouts/` |
| Preview image when a link is shared | `images: ["plot.png"]` in the post's front matter; default: `static/images/og-default.png` |
| Font (Schibsted Grotesk, self-hosted) | `static/fonts/` |
| Settings | `hugo.toml` |

## New project

Create a folder `content/<project>/` with an `_index.md` inside:

```yaml
---
title: "Athena"
description: "Our autonomous vehicle for Formula Student."
weight: 10        # order on the home page, lower = further up
---
```

It then shows up on the blog home page automatically and gets its own page at
`/<project>/`.

## New post

```sh
hugo new content/<project>/<post>/index.md
```

Or copy an existing post folder. Put images next to `index.md` and include them with a
relative path: `![Description](image.jpg)`.

Plots and wide images: use the figure shortcode. It is shown wider than the text and opens
at full size on click (`class="narrow"` keeps it at text width):

```
{{< figure src="plot.png" alt="What the plot shows" caption="Caption text." >}}
```

Videos: use the video shortcode with a still image that is shown before playing
(e.g. `ffmpeg -ss 8 -i clip.mp4 -frames:v 1 clip-poster.jpg`):

```
{{< video src="clip.mp4" poster="clip-poster.jpg" caption="Caption text." >}}
```

New posts start with `draft: true` and only go online once that is set to `false`.

## Local preview

```sh
hugo server -D
```

→ http://localhost:1313/ (`-D` also shows drafts).
