// Prepares the hero model: "4-Tiered Wedding Cake (Scaniverse)" by JFN, CC BY 4.0
// https://sketchfab.com/3d-models/af8ae547cfb649b195ff3f8a595e9296  (modified: see steps below)
//
// Steps: drop the scanned tablecloth and petals around the cake board, centre the cake on the origin,
// strip the 9 unused UV sets, swap in the 8K source texture downsized to WebP, simplify and compress.
// Usage: node tools/prep-hero-cake.mjs <sketchfab.glb> <source-texture.jpeg> <out.glb>
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { prune, weld, simplify, reorder, quantize, textureCompress, dedup } from "@gltf-transform/functions";
import { MeshoptSimplifier, MeshoptEncoder } from "meshoptimizer";
import sharp from "sharp";
import fs from "node:fs";

const [src, texPath, out] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": MeshoptEncoder });
const doc = await io.read(src);
const prim = doc.getRoot().listMeshes()[0].listPrimitives()[0];

// 1. unused UV sets
for (let i = 1; i <= 9; i++) {
  const a = prim.getAttribute(`TEXCOORD_${i}`);
  if (a) { prim.setAttribute(`TEXCOORD_${i}`, null); a.dispose(); }
}

// 2. cut the tablecloth: triangles beyond the gold board's radius, near the floor
const pos = prim.getAttribute("POSITION").getArray();
let cx = 0, cz = 0; const n = pos.length / 3;
for (let i = 0; i < pos.length; i += 3) { cx += pos[i]; cz += pos[i + 2]; }
cx /= n; cz /= n;
const BOARD_R = 0.212, FLOOR_Y = 0.79;
const idx = prim.getIndices();
const ia = idx.getArray();
const keep = [];
for (let t = 0; t < ia.length; t += 3) {
  // drop the triangle if any corner lies on the cloth: beyond the board, or at floor level past its edge
  let cloth = false;
  for (let k = 0; k < 3; k++) {
    const v = ia[t + k] * 3;
    const r = Math.hypot(pos[v] - cx, pos[v + 2] - cz);
    if (r > BOARD_R + 0.006 || (pos[v + 1] < FLOOR_Y && r > BOARD_R - 0.012)) cloth = true;
  }
  if (cloth) continue;
  keep.push(ia[t], ia[t + 1], ia[t + 2]);
}
idx.setArray(new Uint32Array(keep));
console.log(`triangles ${ia.length / 3} -> ${keep.length / 3}`);

// 3. centre on the origin, board resting on y = 0, height normalised to 1 unit
let minY = Infinity, maxY = -Infinity;
for (let i = 0; i < pos.length; i += 3) { minY = Math.min(minY, pos[i + 1]); maxY = Math.max(maxY, pos[i + 1]); }
const s = 1 / (maxY - minY);
for (let i = 0; i < pos.length; i += 3) {
  pos[i] = (pos[i] - cx) * s; pos[i + 1] = (pos[i + 1] - minY) * s; pos[i + 2] = (pos[i + 2] - cz) * s;
}
prim.getAttribute("POSITION").setArray(pos);
for (const node of doc.getRoot().listNodes()) { node.setTranslation([0, 0, 0]); node.setRotation([0, 0, 0, 1]); node.setScale([1, 1, 1]); }

// 4. full-resolution texture in place of Sketchfab's 1024px copy
const tex = doc.getRoot().listTextures()[0];
// the FBX source atlas is stored upside down relative to the GLB UVs
tex.setImage(await sharp(texPath).flip().resize(2048, 2048).jpeg({ quality: 92 }).toBuffer()).setMimeType("image/jpeg");

await MeshoptSimplifier.ready;
await doc.transform(
  prune(), weld(),
  simplify({ simplifier: MeshoptSimplifier, ratio: 0.55, error: 0.0008 }),
  dedup(), prune(),
  textureCompress({ encoder: sharp, targetFormat: "webp", quality: 86 }),
  reorder({ encoder: MeshoptEncoder }),
  quantize(),
);
doc.createExtension((await import("@gltf-transform/extensions")).EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: "filter" });
await io.write(out, doc);
console.log(`${out}: ${(fs.statSync(out).size / 1024).toFixed(0)} KB, tris ${doc.getRoot().listMeshes()[0].listPrimitives()[0].getIndices().getCount() / 3}`);
