# Autonomous Systems ZHAW: vehicles, student work, blog

Published at **https://blog.aslz.ch/** (later possibly https://aslz.ch/). Built automatically
by GitHub Actions on every push to `main` (`.github/workflows/pages.yml`). The interactive
demos live in a separate repo and are published at https://demo.aslz.ch/.

The site uses the Hugo theme [Hextra](https://github.com/imfing/hextra). The home page shows
the **vehicles**, **student work**, the **blog** and the **demos**. Vehicle pages only carry
the key facts; full documentation stays in the GitHub repos (e.g. athena-documentation).

## Cloning

The theme is a git submodule, so clone with:

```sh
git clone --recurse-submodules https://github.com/Autonomous-System-ZHAW/blog.git
# already cloned without it:
git submodule update --init
scripts/fetch-rerun-viewer.sh   # Rerun web viewer for the rerun shortcode (75 MB, not in git)
```

## What goes where?

| What | Where |
|------|-------|
| Raw material (notes, photos, data), not published | `raw/<vehicle>/<topic>/`, see `raw/README.md` |
| Home page (hero, vehicle cards, links) | `content/_index.md` (Hextra shortcodes) |
| A vehicle (key facts, photos, short text) | `content/vehicles/<key>/index.md`, images next to it |
| A piece of student work | `content/student-work/<name>/index.md` (`hugo new student-work/<name>/index.md`) |
| A blog post (text + images, plots, CSV) | `content/blog/<post>/index.md`, files next to it |
| Menu, search, theme settings | `hugo.toml` |
| Look and feel (colour, font, home cards, figures) | `assets/css/custom.css` |
| Footer | `layouts/_partials/custom/footer.html` |
| Own shortcodes (figure, video, model, turntable, rerun) | `layouts/_shortcodes/` |
| Files used by several pages (PDFs, datasets) | `static/files/` → `/files/<file>` |
| Preview image when a link is shared | `images: ["plot.png"]` in the front matter; default: `static/images/og-default.png` |
| Font (Schibsted Grotesk, self-hosted) | `static/fonts/` |
| Search library (FlexSearch, vendored so the build loads nothing from a CDN) | `assets/lib/flexsearch/` |
| Theme (do not edit, it is a submodule) | `themes/hextra/` |

## New vehicle

Copy `content/vehicles/nina/` to `content/vehicles/<key>/` and adapt it: `title`, `weight`
(order in the sidebar), `description`, `images: ["photo.jpg"]`. The page starts with the
photo (`{{< figure class="photo hero" ... >}}`), then a key-facts table, then a short text.
Add a card for it in `content/vehicles/_index.md` and, if it should be on the home page,
in `content/_index.md`.

## New student work

```sh
hugo new student-work/<name>/index.md
```

Fill in the front matter (year, kind, vehicle, description; students only with their
consent). It stays a draft until `draft: false`.

## New post

```sh
hugo new blog/<post>/index.md
```

Or copy an existing post folder. Put images next to `index.md` and include them with a
relative path: `![Description](image.jpg)`.

Plots and images: use the figure shortcode, it opens at full size on click.
`class="narrow"` keeps it at max. 640px; `class="photo"` is for cut-out photos on white
(shown on a stone panel):

```
{{< figure src="plot.png" alt="What the plot shows" caption="Caption text." >}}
```

Videos: use the video shortcode with a still image that is shown before playing
(e.g. `ffmpeg -ss 8 -i clip.mp4 -frames:v 1 clip-poster.jpg`):

```
{{< video src="clip.mp4" poster="clip-poster.jpg" caption="Caption text." >}}
```

Recordings (rosbags): convert them to a Rerun recording (`.rrd`) and show it with the rerun
shortcode; the viewer (about 20 MB) loads by itself when it comes near the screen. Examples and scripts: `raw/athena/mpc-test/`
(`make-replay.py`, then `make-rerun.py`) and `raw/athena/ViL-testing/make-rerun.py` (one step); both take the car
model from `raw/athena/rerun_car.py`. The rerun-sdk version must match `scripts/fetch-rerun-viewer.sh`.
The camera video is not in the `.rrd`: it plays as a normal video over Rerun's empty camera view and follows
Rerun's time (Rerun's own web video player flickered); `video_box` is that view's size in % as in the blueprint.

```
{{< rerun rrd="drive.rrd" video="drive.mp4" frames="drive-frames.json" video_box="60 70" poster="drive-poster.jpg" alt="…" caption="Caption text." >}}
```

New posts start with `draft: true` and only go online once that is set to `false`.

## Updating the theme

The submodule is pinned to a Hextra release tag. Dependabot opens a pull request when there
is a new one; or by hand:

```sh
cd themes/hextra && git fetch --tags && git checkout v0.X.Y && cd ../..
hugo server -D   # check home, vehicle pages, a post, search, dark mode
git add themes/hextra && git commit -m "theme: Hextra v0.X.Y"
```

Read the Hextra release notes first. If a new version uses a newer FlexSearch, copy its
bundle to `assets/lib/flexsearch/` (otherwise search keeps using the vendored one).

## Local preview

```sh
hugo server -D
```

→ http://localhost:1313/ (`-D` also shows drafts). Needs Hugo 0.146 or newer
(standard edition is enough, no Node or Sass).
