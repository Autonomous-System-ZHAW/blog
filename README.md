# Blog · Autonomous Systems ZHAW

Erscheint unter **https://blog.aslz.ch/**. Gebaut wird automatisch per GitHub Actions
bei jedem Push auf `main` (`.github/workflows/pages.yml`). Die interaktiven Demos liegen
in einem eigenen Repo und erscheinen unter https://demo.aslz.ch/.

## Wo kommt was hin?

| Was | Wohin |
|-----|-------|
| Rohmaterial (Notizen, Fotos, Daten), nicht öffentlich | `rohmaterial/<projekt>/<thema>/`, siehe `rohmaterial/README.md` |
| Ein Projekt-Blog | `content/<projekt>/` mit einer `_index.md` (Titel, Beschreibung) |
| Ein Beitrag (Text + Bilder, Plots, CSV) | `content/<projekt>/<beitrag>/index.md`, Dateien daneben |
| Dateien für mehrere Beiträge (PDFs, Datensätze) | `static/files/` → `/files/<datei>` |
| Aussehen | `assets/css/blog.css`, `layouts/` |
| Einstellungen | `hugo.toml` |

## Neues Projekt

Ordner `content/<projekt>/` anlegen und darin eine `_index.md`:

```yaml
---
title: "Athena"
description: "Unser autonomes Fahrzeug für Formula Student."
weight: 10        # Reihenfolge auf der Startseite, kleiner = weiter oben
---
```

## Neuer Beitrag

```sh
hugo new content/<projekt>/<beitrag>/index.md
```

Oder einen bestehenden Beitragsordner kopieren. Bilder neben die `index.md` legen und
relativ einbinden: `![Beschreibung](bild.jpg)`.

Neue Beiträge starten mit `draft: true` und erscheinen erst online, wenn das auf `false` steht.

## Lokal ansehen

```sh
hugo server -D
```

→ http://localhost:1313/ (`-D` zeigt auch Entwürfe).
