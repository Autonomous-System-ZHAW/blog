# Rohmaterial für Blog-Beiträge

Hier landet alles, woraus später ein Beitrag wird: Notizen, Fotos, Messdaten, Plots,
Screenshots, Logs, Links. **Dieser Ordner wird nicht veröffentlicht**: Hugo ignoriert ihn,
und der Workflow kopiert ihn nicht auf die Seite.

## Aufbau

```
rohmaterial/
└── <projekt>/            gleicher Name wie der Projektordner in content/, z. B. athena
    └── <thema>/          ein Ordner pro geplantem Beitrag
        ├── notizen.md    Stichworte reichen (Vorlage: _vorlage/notizen.md)
        ├── foto1.jpg
        └── messung.csv
```

## Daraus einen Beitrag machen

Claude Code fragen, z. B.:

> Mach aus `rohmaterial/athena/lidar-test` einen Blog-Beitrag.

Daraus entsteht `content/athena/lidar-test/index.md` mit `draft: true`. Passende Bilder
und Daten werden in den Beitragsordner kopiert, Plots aus CSV-Dateien bei Bedarf erzeugt.
Danach lesen, anpassen und auf `draft: false` setzen.

## Hinweis zur Grösse

Alles hier landet im Git-Repo. Sehr grosse Dateien (Rosbags, Rohvideos, Punktwolken
über ~50 MB) besser woanders ablegen und in `notizen.md` nur verlinken.
