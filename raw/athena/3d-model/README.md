# Athena 3D model

`athena.blend` stays local (ignored by git, see `.gitignore`); only the exported
`content/vehicles/athena/athena.glb` is published.

Export for the web (drops collision meshes, fixes the material colours, reduces polygons, Draco compression):

```sh
blender -b --factory-startup --disable-autoexec athena.blend --python export-glb.py -- athena.glb 0.5 0.6 1 16 12
```

Arguments after `--`: output file, decimate ratio for meshes over 100k faces, ratio for the rest,
planar-dissolve angle in degrees (merges only coplanar faces), Draco position bits, normal bits.
With these values: about 570k triangles, 4 MB.
Set `BLENDER_USER_EXTENSIONS` to an empty folder first: a factory-settings run of Blender
once removed the Python packages of the installed extensions (Blender should reinstall them from the extensions on the next normal start).

## 360° turntable

`content/vehicles/athena/turntable/` holds 72 frames rendered with Cycles (one every 5°):

```sh
blender -b --factory-startup --disable-autoexec athena.blend --python turntable.py -- OUTDIR studio_small_08_1k.hdr 72 128 1600 1000
```

Arguments after `--`: output folder for the PNG frames, HDRI file (Poly Haven, CC0; a copy is in
`static/lib/model-viewer/env/`), number of frames, samples, width, height.
Then convert each PNG to WebP, 1400 px wide with alpha, e.g.
`ffmpeg -i f000.png -vf scale=1400:-1 -c:v libwebp -quality 80 f000.webp`.
