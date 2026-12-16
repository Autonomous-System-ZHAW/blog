# blog.aslz.ch

Hugo site of Autonomous Systems ZHAW: vehicles (`content/vehicles/<key>/`, a taxonomy), student work (`content/student-work/`), blog posts (`content/blog/`), demos list (`data/demos.yaml`). Structure in `README.md`.
Language: English (British spelling). Style as demo.aslz.ch (separate repo): stone/black/brick red, Schibsted Grotesk.
Deployment: `.github/workflows/pages.yml` on push to `main`. Only GitHub's own actions, pinned to commit SHAs; do not introduce third-party actions.

## Creating a post from raw material

Raw material lives in `raw/<vehicle>/<topic>/` (not published; the repo is public, though).
It becomes `content/blog/<topic>/index.md` (or `content/student-work/<name>/index.md` for student work):
- Front matter as in `archetypes/default.md` or `archetypes/student-work.md`, always `draft: true`, with `vehicles: ["<key>"]`.
- Names of students only with their consent; ask.
- Only copy images/files into the post folder that the text uses; generate plots from CSV as SVG or PNG.
- Plots/images via `{{< figure >}}`, videos via `{{< video >}}` with a poster frame (ffmpeg); set `images: [...]` in front matter for the share preview.
- English, British spelling, factual tone. Don't invent anything that isn't in the raw material; report gaps to the person as questions.
- Then build with `hugo -D` and check the output.
