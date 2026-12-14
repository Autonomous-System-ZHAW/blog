# blog.aslz.ch

Hugo-Blog von Autonomous Systems ZHAW. Ein Ordner pro Projekt in `content/<projekt>/`. Aufbau in `README.md`.
Stil wie demo.aslz.ch (eigenes Repo): Deutsch, Stein/Schwarz/Ziegelrot, Schibsted Grotesk.
Deployment: `.github/workflows/pages.yml` bei Push auf `main`. Actions nur von GitHub, auf Commit-SHA festgelegt; keine Drittanbieter-Actions einführen.

## Beitrag aus Rohmaterial erstellen

Rohmaterial liegt in `rohmaterial/<projekt>/<thema>/` (wird nicht veröffentlicht).
Daraus wird `content/<projekt>/<thema>/index.md`:
- Front Matter wie `archetypes/default.md`, immer `draft: true`.
- Fehlt `content/<projekt>/_index.md`, anlegen.
- Nur Bilder/Dateien in den Beitragsordner kopieren, die im Text vorkommen; Plots aus CSV als SVG oder PNG erzeugen.
- Sprache Deutsch (Schweizer Schreibung, kein ß), sachlich; Fachbegriffe englisch lassen. Nichts erfinden, was nicht im Rohmaterial steht; Lücken als Frage an die Person melden.
- Danach `hugo -D` bauen und prüfen.
