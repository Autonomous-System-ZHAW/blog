# blog.aslz.ch

Hugo blog of Autonomous Systems ZHAW. One folder per project in `content/<project>/`. Structure in `README.md`.
Language: English (British spelling). Style as demo.aslz.ch (separate repo): stone/black/brick red, Schibsted Grotesk.
Deployment: `.github/workflows/pages.yml` on push to `main`. Only GitHub's own actions, pinned to commit SHAs; do not introduce third-party actions.

## Creating a post from raw material

Raw material lives in `raw/<project>/<topic>/` (not published; the repo is public, though).
It becomes `content/<project>/<topic>/index.md`:
- Front matter as in `archetypes/default.md`, always `draft: true`.
- If `content/<project>/_index.md` is missing, create it.
- Only copy images/files into the post folder that the text uses; generate plots from CSV as SVG or PNG.
- Plots/images via `{{< figure >}}`, videos via `{{< video >}}` with a poster frame (ffmpeg); set `images: [...]` in front matter for the share preview.
- English, British spelling, factual tone. Don't invent anything that isn't in the raw material; report gaps to the person as questions.
- Then build with `hugo -D` and check the output.
