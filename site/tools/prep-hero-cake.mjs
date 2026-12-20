// Prepares the hero model: "Wedding Cake - Traditional" by Brian Trepanier, CC BY 4.0
// https://sketchfab.com/3d-models/f9cd869a896b402aab0cd10221fc08d3  (modified: see steps below)
//
// Steps: join the 7 mesh chunks, centre the cake with its base on y = 0 and height 1,
// render it unlit, swap Sketchfab's 1024px texture for the 2048px source texture (flipped if the atlas is stored upside down),
// simplify, then compress geometry (meshopt) and texture (WebP).
// Usage: node tools/prep-hero-cake.mjs <sketchfab.glb> <source-texture.jpeg> <out.glb> [triangle-ratio]
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMaterialsUnlit } from "@gltf-transform/extensions";
import { prune, weld, simplify, reorder, quantize, textureCompress, dedup, join, flatten, transformMesh } from "@gltf-transform/functions";
import { MeshoptSimplifier, MeshoptEncoder } from "meshoptimizer";
import sharp from "sharp";
import fs from "node:fs";

const [src, texPath, out, ratioArg] = process.argv.slice(2);
const ratio = Number(ratioArg || 0.12);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": MeshoptEncoder });
const doc = await io.read(src);
const root = doc.getRoot();

// One mesh, transforms baked in
await doc.transform(flatten());
for (const node of root.listNodes()) {
  const mesh = node.getMesh();
  if (mesh) transformMesh(mesh, node.getWorldMatrix());
}
for (const node of root.listNodes()) { node.setTranslation([0, 0, 0]).setRotation([0, 0, 0, 1]).setScale([1, 1, 1]); }
await doc.transform(join(), prune());

// Centre on the origin, base on y = 0, height 1
const prims = root.listMeshes().flatMap((m) => m.listPrimitives());
const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
for (const p of prims) {
  const a = p.getAttribute("POSITION").getArray();
  for (let i = 0; i < a.length; i += 3) for (let k = 0; k < 3; k++) { min[k] = Math.min(min[k], a[i + k]); max[k] = Math.max(max[k], a[i + k]); }
}
const cx = (min[0] + max[0]) / 2, cz = (min[2] + max[2]) / 2, s = 1 / (max[1] - min[1]);
for (const p of prims) {
  const pos = p.getAttribute("POSITION");
  const a = pos.getArray().slice();
  for (let i = 0; i < a.length; i += 3) { a[i] = (a[i] - cx) * s; a[i + 1] = (a[i + 1] - min[1]) * s; a[i + 2] = (a[i + 2] - cz) * s; }
  pos.setArray(a);
}

// Texture: the larger source image, oriented to match the GLB's own copy
const tex = root.listTextures()[0];
const small = async (input) => sharp(input).resize(128, 128).greyscale().raw().toBuffer();
const ref = await small(Buffer.from(tex.getImage()));
const diff = (a, b) => a.reduce((acc, v, i) => acc + Math.abs(v - b[i]), 0) / a.length;
const asIs = diff(ref, await small(texPath));
const flipped = diff(ref, await small(await sharp(texPath).flip().toBuffer()));
console.log(`texture match: as-is ${asIs.toFixed(1)}, flipped ${flipped.toFixed(1)}`);
const img = flipped < asIs ? sharp(texPath).flip() : sharp(texPath);
tex.setImage(await img.jpeg({ quality: 95 }).toBuffer()).setMimeType("image/jpeg");

// Render unlit: the texture carries the light, and the surface is too bumpy for real-time lighting
const unlit = doc.createExtension(KHRMaterialsUnlit);
for (const ext of root.listExtensionsUsed()) if (ext.extensionName === "KHR_materials_specular") ext.dispose();
for (const mat of root.listMaterials()) mat.setExtension("KHR_materials_unlit", unlit.createUnlit()).setMetallicFactor(0).setRoughnessFactor(1);

await MeshoptSimplifier.ready;
await doc.transform(
  weld(),
  simplify({ simplifier: MeshoptSimplifier, ratio, error: Number(process.env.SIMPLIFY_ERROR || 0.004), lockBorder: true }),
  dedup(), prune(),
  textureCompress({ encoder: sharp, targetFormat: "webp", quality: 82, resize: [2048, 2048] }),
  reorder({ encoder: MeshoptEncoder }),
  quantize(),
);
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(out, doc);
const tris = root.listMeshes().flatMap((m) => m.listPrimitives()).reduce((t, p) => t + p.getIndices().getCount() / 3, 0);
console.log(`${out}: ${(fs.statSync(out).size / 1024).toFixed(0)} KB, ${tris} triangles`);
