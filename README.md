# Autonomous Systems ZHAW: vehicles, student work, blog

Published at **https://blog.aslz.ch/** (later possibly https://aslz.ch/). Built automatically
by GitHub Actions on every push to `main` (`.github/workflows/pages.yml`). The interactive
demos live in a separate repo and are published at https://demo.aslz.ch/.

The home page shows the **vehicles**, the **student work** done on them, the latest
**blog posts** and the **demos**. Student work and posts are assigned to a vehicle with
`vehicles: ["athena"]` in their front matter and then appear on that vehicle's page.

## What goes where?

| What | Where |
|------|-------|
| Raw material (notes, photos, data), not published | `raw/<vehicle>/<topic>/`, see `raw/README.md` |
| A vehicle (text, facts, photo) | `content/vehicles/<key>/_index.md`, images next to it |
| A piece of student work | `content/student-work/<name>/index.md` (`hugo new student-work/<name>/index.md`) |
| A blog post (text + images, plots, CSV) | `content/blog/<post>/index.md`, files next to it |
| Demos shown on the home and vehicle pages | `data/demos.yaml` |
| Files used by several pages (PDFs, datasets) | `static/files/` → `/files/<file>` |
| Look and feel | `assets/css/blog.css`, `layouts/` |
| Preview image when a link is shared | `images: ["plot.png"]` in the front matter; default: `static/images/og-default.png` |
| Font (Schibsted Grotesk, self-hosted) | `static/fonts/` |
| Settings | `hugo.toml` |

## New vehicle

Create `content/vehicles/<key>/_index.md` (see `nina` or `athena`): `title`, `tagline`,
`description`, `weight` (order), `images: ["photo.jpg"]`, `scale` (e.g. "full scale"), optional `tileImageHeight` (photo height in the tile, default "340px"),
`facts` (rows of the fact table) and `links`. The text below the front matter appears on the
vehicle page. `<key>` is what posts and student work use in `vehicles: [...]`.

## New student work

```sh
hugo new student-work/<name>/index.md
```

Fill in the front matter (year, kind, vehicles, description; students only with their
consent). It stays a draft until `draft: false`.

## New post

```sh
hugo new blog/<post>/index.md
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
