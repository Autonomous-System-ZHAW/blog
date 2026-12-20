# Raw material for blog posts

Everything that will later become a post goes here: notes, photos, measurements, plots,
screenshots, logs, links. **This folder is not published**: Hugo ignores it and it is
not part of the site build.

## Layout

```
raw/
└── <vehicle>/            same key as in content/vehicles/, e.g. athena or nina
    └── <topic>/          one folder per planned post
        ├── notes.md      bullet points are enough (template: _template/notes.md)
        ├── photo1.jpg
        └── measurement.csv
```

## Turning it into a post

Ask Claude Code, for example:

> Turn `raw/athena/lidar-test` into a blog post.

This creates `content/blog/lidar-test/index.md` with `draft: true`. Matching images
and data are copied into the post folder, and plots are generated from CSV files where
useful. Then read it, adjust it and set `draft: false`.

After that, the post folder holds the published version of each image. To change an
image, replace it in `content/blog/<topic>/` and delete the copy here, so there is only
one file to keep up to date. Scripts that generate plots write straight into the post
folder.

## Note on size

Everything here ends up in the Git repo, and the repo is public. Store very large files
(rosbags, raw videos, point clouds over ~50 MB) elsewhere and only link them in
`notes.md`. Don't put anything here that must not be public.
