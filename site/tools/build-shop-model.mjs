// Packs the baked Blender exports into the files the shop tour loads.
//   node tools/build-shop-model.mjs <folder with the baked .glb files>
// The bakes come from blender/scripts/export_web.py.
import { NodeIO } from "@gltf-transform/core";
import { ALL_EXTENSIONS } from "@gltf-transform/extensions";
import { cloneDocument, compactPrimitive, dedup, mergeDocuments, meshopt, prune, textureCompress, unpartition, weld } from "@gltf-transform/functions";
import { MeshoptEncoder, MeshoptSimplifier } from "meshoptimizer";
import sharp from "sharp";
import { copyFileSync, existsSync, statSync } from "node:fs";

const src = process.argv[2];
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
/** Panelling behind the cabinet is never seen, and its edge-on sides can flicker through as thin lines */
function dropBehindCabinet(mesh, matrix) {
  const v = [0, 0, 0];
  for (const prim of mesh.listPrimitives()) {
    const pos = prim.getAttribute("POSITION"), ix = prim.getIndices(), keep = [];
    const hidden = (i) => {
      pos.getElement(i, v);
      const at = (r) => matrix[r] * v[0] + matrix[4 + r] * v[1] + matrix[8 + r] * v[2] + matrix[12 + r];
      return at(0) > -0.95 && at(0) < 1.55 && at(1) < 1.27 && at(2) < -3.17;
    };
    for (let t = 0; t < ix.getCount(); t += 3) {
      const tri = [0, 1, 2].map((k) => ix.getScalar(t + k));
      if (!tri.every(hidden)) keep.push(...tri);
    }
    console.log("back wall: dropped", (ix.getCount() - keep.length) / 3, "hidden triangles");
    ix.setArray(new Uint32Array(keep));
  }
}
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": MeshoptEncoder });

const parts = ["back", "sides", "floor", "menu", "sign", "case", "fridge", "counter", "props", "food", "scans", "glass", "cakes"];
let doc;
for (const p of parts) {
  const file = `${src}/${p}.glb`;
  if (!existsSync(file)) { console.warn("missing", p); continue; }
  const next = await io.read(file);
  if (p === "back") for (const n of next.getRoot().listNodes()) if (n.getMesh()) dropBehindCabinet(n.getMesh(), n.getWorldMatrix());
  if (doc) mergeDocuments(doc, next); else doc = next;
}
// one scene holding every part
const [scene, ...rest] = doc.getRoot().listScenes();
for (const s of rest) { for (const n of s.listChildren()) scene.addChild(n); s.dispose(); }
doc.getRoot().setDefaultScene(scene);
await doc.transform(dedup({ keepUniqueNames: true }), weld(), prune({ keepAttributes: false }));

async function pack(source, name, quality, size) {
  await source.transform(
    textureCompress({ encoder: sharp, targetFormat: "webp", quality, effort: 6, ...(size ? { resize: [size, size] } : {}) }),
    unpartition(),
    meshopt({ encoder: MeshoptEncoder, level: "high", quantizePosition: 16, quantizeNormal: 8, quantizeColor: 8, quantizeTexcoord: 14 }),
  );
  await io.write(`public/shop/${name}`, source);
}
// phones: the same shop with lighter food and smaller light maps. The light lives in the vertices,
// so a vertex may only go where the colour around it is even.
const lite = cloneDocument(doc);
for (const m of lite.getRoot().listMeshes()) for (const prim of m.listPrimitives()) {
  const col = prim.getAttribute("COLOR_0"), pos = prim.getAttribute("POSITION"), nor = prim.getAttribute("NORMAL"), ix = prim.getIndices();
  if (!col || !ix || ix.getCount() < 9000) continue;
  const n = pos.getCount(), xyz = new Float32Array(n * 3), extra = new Float32Array(n * 6), v = [];
  for (let i = 0; i < n; i++) {
    pos.getElement(i, v); xyz.set(v.slice(0, 3), i * 3);
    col.getElement(i, v); extra.set(v.slice(0, 3), i * 6);
    if (nor) { nor.getElement(i, v); extra.set(v.slice(0, 3), i * 6 + 3); }
  }
  const [out] = MeshoptSimplifier.simplifyWithAttributes(
    new Uint32Array(ix.getArray()), xyz, 3, extra, 6, [1.2, 1.2, 1.2, 0.25, 0.25, 0.25], null, Math.floor(ix.getCount() * 0.5 / 3) * 3, 0.02);
  ix.setArray(out);
  compactPrimitive(prim);
}
await lite.transform(prune({ keepAttributes: false }));
await pack(lite, "shop-lite.glb", 88, 1024);
await pack(doc, "shop.glb", 94);
copyFileSync(`${src}/room.hdr`, "public/shop/room.hdr");
for (const f of ["shop.glb", "shop-lite.glb", "room.hdr"]) console.log(f, (statSync(`public/shop/${f}`).size / 1e6).toFixed(2), "MB");
