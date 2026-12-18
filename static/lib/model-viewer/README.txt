Vendored so the site loads nothing from a CDN (used by layouts/_shortcodes/model.html).

model-viewer.min.js   @google/model-viewer 4.4.0 (npm), Apache-2.0, see LICENSE-model-viewer.txt;
                      bundles three.js (MIT, see LICENSE-three.txt)
draco/                Draco glTF decoder from three 0.183.2 examples/jsm/libs/draco/gltf/,
                      Apache-2.0 (https://github.com/google/draco)

The shortcode points model-viewer at draco/ instead of www.gstatic.com.
To update: npm install @google/model-viewer@<version> in an empty folder, copy dist/model-viewer.min.js
and node_modules/three/examples/jsm/libs/draco/gltf/draco_{decoder.wasm,wasm_wrapper.js}.

env/studio_small_08_1k.hdr   studio lighting for the 3D models: "Studio Small 08" by Poly Haven
                             (https://polyhaven.com/a/studio_small_08), CC0, 1k HDR.
