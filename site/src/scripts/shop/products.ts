// Procedural bakery products at real sizes (metres). Every builder takes options, so the
// configurator can rebuild an item the moment an option changes.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import {
  TAU, rng, v3, mat, glossy, plastic, foil, mesh, canvasTex, noiseTex, labelMesh, sweep, rosette, tallSwirl,
  starDrop, borderAlong, edgePoints, scatter, type Sample, type EdgePt,
} from "./kit";

const IN = 0.0254;
const dummy = new THREE.Object3D();
const M = (x: number, y: number, z: number, rx = 0, ry = 0, rz = 0, s = 1) => {
  dummy.position.set(x, y, z);
  dummy.rotation.set(rx, ry, rz);
  dummy.scale.setScalar(s);
  dummy.updateMatrix();
  return dummy.matrix.clone();
};

export const colors = {
  sponge: { vanilla: "#efd29a", chocolate: "#5a3826", "red-velvet": "#982236", lemon: "#f2da7a", strawberry: "#f0b2bc", funfetti: "#f3dfae" },
  filling: { buttercream: "#fbf6ec", strawberry: "#c42d4d", ganache: "#3a2115", "cream-cheese": "#f6efdf", lemon: "#f1d23a", raspberry: "#a8233f" },
};

// ===================================================================== CAKES
export interface CakeOpts {
  shape: "round" | "square" | "heart" | "sheet";
  tiers: number;
  size: number; // inches, bottom tier
  frosting: string;
  finish: "smooth" | "rustic" | "drip" | "ombre";
  drip: string;
  border: "shell" | "bead" | "rosette" | "none";
  accent: string;
  accent2: string;
  decor: "crescent" | "berries" | "sprinkles" | "dots" | "stars" | "flowers" | "none";
  message: string;
  candles: number;
  sponge: keyof typeof colors.sponge;
  filling: keyof typeof colors.filling;
  slice: boolean;
}

export const defaultCake: CakeOpts = {
  shape: "round", tiers: 1, size: 8, frosting: "#fbf6ec", finish: "smooth", drip: "#3a2115", border: "shell",
  accent: "#e87a9a", accent2: "#f4d675", decor: "crescent", message: "Happy Birthday", candles: 0,
  sponge: "vanilla", filling: "strawberry", slice: true,
};

function heartShape(w: number) {
  const s = new THREE.Shape();
  const pts: THREE.Vector2[] = [];
  for (let i = 0; i < 160; i++) {
    const t = (i / 160) * TAU;
    pts.push(new THREE.Vector2(16 * Math.pow(Math.sin(t), 3), 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)));
  }
  const box = new THREE.Box2().setFromPoints(pts), c = box.getCenter(new THREE.Vector2()), k = w / (box.max.x - box.min.x);
  // smooth the cusp a little so the base border doesn't kink
  s.setFromPoints(pts.map((p) => new THREE.Vector2((p.x - c.x) * k, (p.y - c.y) * k)));
  return s;
}

function roundedRect(w: number, d: number, r: number) {
  const s = new THREE.Shape(), x = -w / 2, y = -d / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + d - r); s.quadraticCurveTo(x + w, y + d, x + w - r, y + d);
  s.lineTo(x + r, y + d); s.quadraticCurveTo(x, y + d, x, y + d - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

function cakeShape(shape: CakeOpts["shape"], dia: number) {
  if (shape === "round") { const s = new THREE.Shape(); s.absarc(0, 0, dia / 2, 0, TAU, false); return s; }
  if (shape === "square") return roundedRect(dia * 0.92, dia * 0.92, 0.012);
  if (shape === "heart") return heartShape(dia * 1.08);
  return roundedRect(dia * 1.55, dia * 1.08, 0.01);
}

function inside(pts: EdgePt[], x: number, z: number) {
  let c = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const a = pts[i], b = pts[j];
    if (a.z > z !== b.z > z && x < ((b.x - a.x) * (z - a.z)) / (b.z - a.z) + a.x) c = !c;
  }
  return c;
}

/** The inside of a cake, for the slice: sponge layers, filling, crumb, frosting skin */
function cutTexture(sponge: string, filling: string, frosting: string) {
  const rand = rng(11), S = 512;
  return canvasTex(S, S, (g) => {
    const v = (y: number) => S - y * S;
    g.fillStyle = sponge; g.fillRect(0, 0, S, S);
    for (let i = 0; i < 2600; i++) {
      g.fillStyle = rand() > 0.55 ? "rgba(90,55,20,0.22)" : "rgba(255,245,215,0.35)";
      g.beginPath(); g.arc(rand() * S, rand() * S, 0.6 + rand() * 1.8, 0, TAU); g.fill();
    }
    for (const [a, b] of [[0.29, 0.38], [0.59, 0.68]]) {
      g.fillStyle = frosting === filling ? "#fbf6ec" : "#fbf6ec";
      g.fillRect(0, v(b), S, v(a) - v(b));
      g.fillStyle = filling;
      g.beginPath();
      const mid = (a + b) / 2;
      g.moveTo(0, v(mid) - 8);
      for (let x = 0; x <= S; x += 16) g.lineTo(x, v(mid) - 8 + Math.sin(x * 0.05) * 2 + rand() * 2);
      for (let x = S; x >= 0; x -= 16) g.lineTo(x, v(mid) + 8 + Math.sin(x * 0.04) * 2 + rand() * 2);
      g.fill();
    }
    g.fillStyle = frosting;
    g.fillRect(S - 20, 0, 20, S);
    g.fillRect(0, 0, S, 26);
  });
}

function strawberryGeo() {
  const pts: THREE.Vector2[] = [];
  for (let i = 0; i <= 16; i++) {
    const t = i / 16; // tip → shoulder
    pts.push(new THREE.Vector2(Math.sin(Math.PI * 0.5 * Math.pow(t, 0.75)) * (1 - Math.pow(Math.max(t - 0.85, 0) / 0.15, 2) * 0.6), t * 1.35));
  }
  const g = new THREE.LatheGeometry(pts, 20);
  g.scale(0.012, 0.012, 0.012);
  return g;
}
/** A strawberry standing on its cut end, dipped in chocolate from the tip down to a wavy line */
function dippedBerries() {
  const S = 0.0245, lathe = (pts: number[][], wave: number) => {
    const g = new THREE.LatheGeometry(pts.map(([r, h]) => new THREE.Vector2(r * S, h * S)), 32);
    const p = g.attributes.position as THREE.BufferAttribute;
    if (wave) for (let i = 0; i < p.count; i++) {
      const low = Math.max(0, 1 - (p.getY(i) / S - 0.36) / 0.14);
      p.setY(i, p.getY(i) + low * wave * Math.sin(Math.atan2(p.getZ(i), p.getX(i)) * 5));
    }
    g.computeVertexNormals();
    return g;
  };
  const g = new THREE.Group();
  g.add(
    mesh(lathe([[0.33, 0], [0.44, 0.1], [0.47, 0.25], [0.44, 0.42], [0.36, 0.6]], 0), strawberryMat()),
    mesh(lathe([[0.45, 0.36], [0.488, 0.4], [0.458, 0.47], [0.388, 0.62], [0.27, 0.8], [0.135, 0.95], [0.05, 1.0], [0, 1.01]], 0.0016), new THREE.MeshPhysicalMaterial({ color: "#3a1c10", roughness: 0.32, clearcoat: 0.5, clearcoatRoughness: 0.2, side: THREE.DoubleSide })),
  );
  return g;
}
function strawberryMat() {
  const t = canvasTex(256, 256, (g) => {
    g.fillStyle = "#c7192e"; g.fillRect(0, 0, 256, 256);
    const r = rng(5);
    for (let i = 0; i < 90; i++) { g.fillStyle = "#f3d36b"; g.fillRect(r() * 256, r() * 256, 3, 4); }
  });
  return new THREE.MeshStandardMaterial({ map: t, roughness: 0.28 });
}

function moonShape(r: number) {
  const s = new THREE.Shape();
  s.absarc(0, 0, r, Math.PI * 0.25, Math.PI * 1.75, false);
  s.absarc(r * 0.45, 0, r * 0.82, Math.PI * 1.62, Math.PI * 0.38, true);
  return s;
}
function starShape(r: number) {
  const s = new THREE.Shape();
  for (let i = 0; i < 10; i++) {
    const a = Math.PI / 2 + (i / 10) * TAU, rr = i % 2 ? r * 0.45 : r;
    i ? s.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : s.moveTo(Math.cos(a) * rr, Math.sin(a) * rr);
  }
  return s;
}

function dropFlower(color: string, centre: string) {
  const petals: THREE.BufferGeometry[] = [];
  for (let k = 0; k < 5; k++) {
    const g = new THREE.SphereGeometry(1, 12, 8);
    g.scale(0.46, 0.2, 0.3); g.translate(0.42, 0.12, 0); g.rotateZ(0.18); g.rotateY((k / 5) * TAU);
    petals.push(g);
  }
  const grp = new THREE.Group();
  grp.add(mesh(mergeGeometries(petals), mat(color, 0.55)), mesh(new THREE.SphereGeometry(0.2, 10, 8).translate(0, 0.24, 0), mat(centre, 0.4)));
  return grp;
}

function leafGeo() {
  const g = new THREE.SphereGeometry(1, 14, 8);
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    p.setZ(i, p.getZ(i) * 0.36 * (1 - Math.pow(Math.abs(x), 1.6) * 0.85));
    p.setY(i, p.getY(i) * 0.13 + (1 - x * x) * 0.06 - Math.abs(p.getZ(i)) * 0.25);
  }
  g.translate(0.8, 0, 0);
  g.computeVertexNormals();
  return g;
}

function messageMesh(text: string, color: string, width: number) {
  const W = 1024, H = 384;
  const tex = canvasTex(W, H, (g) => {
    g.clearRect(0, 0, W, H);
    g.textAlign = "center"; g.textBaseline = "middle";
    let size = 200;
    g.font = `700 ${size}px "Caveat", cursive`;
    while (g.measureText(text).width > W * 0.92 && size > 60) { size -= 8; g.font = `700 ${size}px "Caveat", cursive`; }
    g.lineJoin = "round";
    g.strokeStyle = "rgba(0,0,0,0.18)"; g.lineWidth = size * 0.1; g.strokeText(text, W / 2 + 3, H / 2 + 5); // a hint of piped depth
    g.fillStyle = color; g.fillText(text, W / 2, H / 2);
  });
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(width, (width * H) / W),
    new THREE.MeshStandardMaterial({ map: tex, transparent: true, roughness: 0.45, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }),
  );
  m.rotation.x = -Math.PI / 2;
  return m;
}

function candle(color: string) {
  const g = new THREE.Group();
  const stripes = canvasTex(64, 256, (c) => {
    c.fillStyle = "#ffffff"; c.fillRect(0, 0, 64, 256);
    c.fillStyle = color;
    for (let i = -4; i < 12; i++) { c.save(); c.translate(0, i * 32); c.rotate(-0.5); c.fillRect(-40, 0, 160, 12); c.restore(); }
  });
  const body = mesh(new THREE.CylinderGeometry(0.0032, 0.0032, 0.06, 12), new THREE.MeshStandardMaterial({ map: stripes, roughness: 0.4 }));
  body.position.y = 0.03;
  const wick = mesh(new THREE.CylinderGeometry(0.0005, 0.0005, 0.006, 4), mat("#222", 0.8), false);
  wick.position.y = 0.063;
  const flame = new THREE.Mesh(new THREE.SphereGeometry(0.0042, 12, 8).scale(1, 2.2, 1), new THREE.MeshBasicMaterial({ color: "#ffd36b" }));
  flame.position.y = 0.073;
  flame.userData.flame = true;
  g.add(body, wick, flame);
  return g;
}

export function buildCake(o: CakeOpts) {
  const root = new THREE.Group();
  const rand = rng(7);
  const shapeKind = o.shape;
  const tiers = shapeKind === "sheet" || shapeKind === "heart" ? 1 : Math.max(1, Math.min(3, o.tiers));
  const dia0 = o.size * IN;
  const tierH = shapeKind === "sheet" ? 0.07 : 0.1;
  const bevel = 0.007;
  const frostBump = noiseTex("spatula", 3);
  frostBump.repeat.set(7, 7);
  const ombre = o.finish === "ombre";
  const frostMat = new THREE.MeshPhysicalMaterial({
    color: ombre ? "#ffffff" : o.frosting, roughness: o.finish === "rustic" ? 0.72 : 0.55,
    bumpMap: frostBump, bumpScale: o.finish === "rustic" ? 3.2 : 0.7, sheen: 0.4, sheenRoughness: 0.5,
    sheenColor: new THREE.Color("#ffffff"), vertexColors: ombre,
  });
  const accent = mat(o.accent, 0.5), accent2 = mat(o.accent2, 0.5), white = mat("#fbf6ec", 0.55);
  let y = 0;
  let topShape: THREE.Shape = cakeShape(shapeKind, dia0);
  let topY = 0;
  const scales = [1, 0.7, 0.48];
  let extent = 0;

  for (let t = 0; t < tiers; t++) {
    const dia = dia0 * scales[t];
    const shape = cakeShape(shapeKind, dia);
    const geo = new THREE.ExtrudeGeometry(shape, {
      depth: tierH - bevel * 2, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel,
      bevelSegments: 5, curveSegments: shapeKind === "round" ? 96 : 48,
    });
    geo.rotateX(-Math.PI / 2);
    geo.translate(0, y + bevel, 0);
    if (ombre) {
      const p = geo.attributes.position as THREE.BufferAttribute;
      const col = new Float32Array(p.count * 3), c0 = new THREE.Color(o.frosting), c1 = new THREE.Color(o.frosting).lerp(new THREE.Color("#ffffff"), 0.78), c = new THREE.Color();
      for (let i = 0; i < p.count; i++) {
        const k = THREE.MathUtils.clamp((p.getY(i) - y) / tierH, 0, 1);
        c.copy(c0).lerp(c1, Math.pow(k, 0.8));
        col.set([c.r, c.g, c.b], i * 3);
      }
      geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
    }
    root.add(mesh(geo, frostMat, false));

    const len = shape.getLength();
    const pts = edgePoints(shape, 240);
    if (t === 0) extent = Math.max(...pts.map((p) => Math.max(Math.abs(p.x), Math.abs(p.z))));
    const top = y + tierH;

    // drip
    if (o.finish === "drip") {
      const glaze = new THREE.ExtrudeGeometry(shape, { depth: 0.002, bevelEnabled: true, bevelThickness: 0.002, bevelSize: 0.003, bevelOffset: -0.001, bevelSegments: 3, curveSegments: 64 });
      glaze.rotateX(-Math.PI / 2); glaze.translate(0, top - 0.001, 0);
      root.add(mesh(glaze, glossy(o.drip), false));
      const drops: THREE.BufferGeometry[] = [];
      const n = Math.round(len / 0.016);
      const ep = edgePoints(shape, n);
      ep.forEach((p) => {
        const L = 0.008 + Math.pow(rand(), 1.6) * 0.045;
        const c = new THREE.CapsuleGeometry(0.0052, L, 4, 10);
        c.translate(p.x + p.nx * 0.0012, top - L / 2 - 0.002, p.z + p.nz * 0.0012);
        drops.push(c);
      });
      root.add(mesh(mergeGeometries(drops), glossy(o.drip)));
    }

    // borders
    const shellSize = 0.0085 * (t === 0 ? 1 : 0.85);
    if (o.border !== "none") {
      const baseKind = o.border === "bead" ? "bead" : "shell";
      root.add(mesh(borderAlong(pts, y, Math.round(len / (baseKind === "shell" ? 0.017 : 0.011)), baseKind === "shell" ? shellSize : 0.0062, baseKind, baseKind === "bead" ? 0.004 : 0), t % 2 ? accent : (o.border === "rosette" ? accent : white)));
      if (o.border === "rosette") {
        const rs = 0.019 * (t === 0 ? 1 : 0.85);
        const ring = edgePoints(shape, Math.max(8, Math.round(len / (rs * 2.05))), rs * 1.02);
        ring.forEach((p, i) => root.add(mesh(rosette(p.x, top, p.z, rs, i * 1.7), i % 3 === 2 ? accent2 : accent)));
      } else if (o.finish !== "drip") {
        root.add(mesh(borderAlong(edgePoints(shape, 240, 0.004), top - 0.002, Math.round(len / 0.011), 0.0058, "bead"), o.border === "bead" ? accent : accent));
      }
    }

    // polka dots on the sides
    if (o.decor === "dots") {
      const n = Math.round(len / 0.05);
      edgePoints(shape, n).forEach((p, i) => {
        const r = 0.006 + rand() * 0.012;
        const d = mesh(new THREE.CylinderGeometry(r, r, 0.003, 28), mat(o.accent, 0.5));
        d.position.set(p.x + p.nx * 0.0015, y + 0.025 + rand() * (tierH - 0.045), p.z + p.nz * 0.0015);
        d.lookAt(d.position.x + p.nx, d.position.y, d.position.z + p.nz);
        d.rotateX(Math.PI / 2);
        root.add(d);
        void i;
      });
    }

    topShape = shape;
    topY = o.finish === "drip" ? top + 0.003 : top; // on the glaze, not under it
    y = top;
  }

  // ---- top decoration on the top tier
  const tp = edgePoints(topShape, 120);
  const e = Math.max(...tp.map((p) => Math.max(Math.abs(p.x), Math.abs(p.z))));
  const occupied: { x: number; z: number; r: number }[] = [];
  const topPts = (inset: number, n = 120) => edgePoints(topShape, n, inset);
  let msgOffset = { x: 0, z: 0 };
  if (o.decor === "crescent") {
    const ring = topPts(e * 0.3, 60);
    const step = Math.max(3, Math.round(ring.length * 0.07)), from = Math.round(ring.length * 0.5), count = 5;
    for (let i = 0; i < count; i++) {
      const p = ring[(from + i * step) % ring.length];
      const s = 0.02 + (i % 2) * 0.003;
      root.add(mesh(rosette(p.x, topY, p.z, s, i * 2.1), i % 2 ? accent2 : accent));
      occupied.push({ x: p.x, z: p.z, r: s * 1.3 });
      const lf = mesh(leafGeo(), mat("#5f9a40", 0.5));
      lf.scale.setScalar(0.013); lf.position.set(p.x + p.nx * s * 1.1, topY + 0.006, p.z + p.nz * s * 1.1);
      lf.rotation.y = Math.atan2(-p.nz, p.nx); lf.rotation.z = 0.25;
      root.add(lf);
    }
    for (let i = 0; i < count - 1; i++) {
      const p = ring[(from + Math.round(step / 2) + i * step) % ring.length];
      const f = dropFlower("#ffffff", o.accent2);
      f.scale.setScalar(0.011); f.position.set(p.x - p.nx * 0.02, topY + 0.004, p.z - p.nz * 0.02);
      root.add(f);
    }
    const mid = ring[(from + step * 2) % ring.length];
    msgOffset = { x: -mid.x * 0.45, z: -mid.z * 0.45 };
  } else if (o.decor === "berries") {
    // standing just inside the border; the front is left open when there is writing to read
    const inset = e * 0.14 + (o.border === "rosette" ? 0.024 : 0.012);
    const line = topPts(inset, 160), berries = dippedBerries();
    const placed: EdgePt[] = [];
    for (const p of line) {
      if (o.message.trim() && p.z > e * 0.12) continue;
      if (placed.some((q) => Math.hypot(q.x - p.x, q.z - p.z) < 0.029)) continue;
      placed.push(p);
      const b = berries.clone();
      b.position.set(p.x, topY, p.z); b.rotation.y = placed.length * 2.4; b.scale.setScalar(0.94 + (placed.length % 3) * 0.05);
      root.add(b);
      occupied.push({ x: p.x, z: p.z, r: 0.014 });
    }
    if (o.message.trim()) msgOffset = { x: 0, z: o.shape === "heart" ? 0 : e * 0.12 };
  } else if (o.decor === "stars") {
    const gold = mat("#d4af37", 0.28, 1);
    const moon = mesh(new THREE.ExtrudeGeometry(moonShape(e * 0.32), { depth: 0.003, bevelEnabled: true, bevelSize: 0.0012, bevelThickness: 0.0012, bevelSegments: 2 }), gold);
    moon.rotation.x = -Math.PI / 2; moon.position.set(-e * 0.42, topY + 0.001, 0);
    root.add(moon);
    occupied.push({ x: -e * 0.42, z: 0, r: e * 0.32 });
    for (let i = 0; i < 9; i++) {
      const r = 0.006 + rand() * 0.008;
      const a = rand() * TAU, d = e * (0.35 + rand() * 0.5);
      const x = Math.cos(a) * d, z = Math.sin(a) * d;
      if (!inside(tp, x, z) || x < -e * 0.1) continue;
      const st = mesh(new THREE.ExtrudeGeometry(starShape(r), { depth: 0.002, bevelEnabled: true, bevelSize: 0.0008, bevelThickness: 0.0008, bevelSegments: 1 }), gold);
      st.rotation.x = -Math.PI / 2; st.rotation.z = rand(); st.position.set(x, topY + 0.001, z);
      root.add(st);
    }
    msgOffset = { x: e * 0.18, z: 0 };
  } else if (o.decor === "flowers") {
    for (let i = 0; i < 7; i++) {
      const a = -0.9 + i * 0.3, d = e * (0.55 + (i % 2) * 0.12);
      const x = Math.cos(a + Math.PI) * d, z = Math.sin(a + Math.PI) * d;
      const f = dropFlower(i % 2 ? o.accent : "#ffffff", o.accent2);
      f.scale.setScalar(0.016); f.position.set(x, topY + 0.004, z); f.rotation.y = i;
      root.add(f);
      occupied.push({ x, z, r: 0.016 });
    }
    msgOffset = { x: e * 0.15, z: 0 };
  }
  if (o.decor === "sprinkles" || o.decor === "dots") {
    const isDots = o.decor === "dots";
    const geo = isDots ? new THREE.CylinderGeometry(1, 1, 0.003, 24) : new THREE.CapsuleGeometry(0.0018, 0.006, 2, 5);
    const ms: THREE.Matrix4[] = [], cs: THREE.Color[] = [];
    const pal = ["#e94f6a", "#f4c542", "#4fb0e4", "#7ccf73", "#b07be0", "#ffffff"];
    for (let i = 0, tries = 0; i < (isDots ? 22 : 260) && tries < 5000; tries++) {
      const x = (rand() * 2 - 1) * e, z = (rand() * 2 - 1) * e;
      if (!inside(topPts(isDots ? 0.018 : 0.014, 120), x, z)) continue;
      if (Math.hypot(x - msgOffset.x, z - msgOffset.z) < (o.message ? e * 0.28 : 0)) continue;
      if (isDots) {
        const r = 0.005 + rand() * 0.012;
        dummy.position.set(x, topY + 0.0015, z); dummy.rotation.set(0, 0, 0); dummy.scale.set(r, 1, r); dummy.updateMatrix();
        ms.push(dummy.matrix.clone());
      } else {
        ms.push(M(x, topY + 0.0018, z, Math.PI / 2, 0, rand() * TAU));
        cs.push(new THREE.Color(pal[i % pal.length]));
      }
      i++;
    }
    root.add(scatter(geo, isDots ? mat(o.accent, 0.5) : mat("#ffffff", 0.45), ms, isDots ? undefined : cs));
  }

  if (o.message.trim()) {
    const m = messageMesh(o.message.trim().slice(0, 32), o.decor === "stars" ? "#e8c45a" : o.accent, e * (o.decor === "crescent" ? 1.05 : o.decor === "berries" ? 0.95 : 1.35));
    m.position.set(msgOffset.x, topY + 0.0012, msgOffset.z);
    root.add(m);
  }

  if (o.candles > 0) {
    const n = Math.min(o.candles, 12);
    const ring = topPts(e * 0.3, n);
    ring.forEach((p, i) => {
      const c = candle(i % 2 ? o.accent : o.accent2);
      c.position.set(p.x, topY, p.z);
      root.add(c);
    });
  }

  // board
  const boardGeo = shapeKind === "round" || shapeKind === "heart"
    ? new THREE.CylinderGeometry(extent + 0.03, extent + 0.03, 0.012, 96)
    : new THREE.BoxGeometry(extent * 2 + 0.06, 0.012, (shapeKind === "sheet" ? dia0 * 1.08 : dia0 * 0.92) + 0.06);
  // the cake sits on its board; nothing may share the shelf's plane, or it z-fights
  const BOARD = 0.012;
  const board = mesh(boardGeo, mat("#f7f7f4", 0.35), false);
  board.position.y = BOARD / 2;
  const outer = new THREE.Group();
  root.position.y = BOARD;
  outer.add(root, board);

  // a slice on a plate shows the inside: sponge and filling
  if (o.slice) {
    const sl = new THREE.Group();
    const R = 0.085, H = 0.1, ang = 0.62;
    const prof: THREE.Vector2[] = [new THREE.Vector2(R, 0), new THREE.Vector2(R, H - 0.006), new THREE.Vector2(R - 0.006, H), new THREE.Vector2(0, H)];
    const frost = mesh(new THREE.LatheGeometry(prof, 16, -ang / 2, ang), new THREE.MeshPhysicalMaterial({ color: o.frosting, roughness: 0.55, sheen: 0.4 }));
    const tex = cutTexture(colors.sponge[o.sponge], colors.filling[o.filling], o.frosting);
    const faceMat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.85, side: THREE.DoubleSide });
    for (const phi of [-ang / 2, ang / 2]) {
      const sh = new THREE.Shape([new THREE.Vector2(0, 0), ...prof]);
      const fg = new THREE.ShapeGeometry(sh);
      const p = fg.attributes.position as THREE.BufferAttribute, uv = fg.attributes.uv as THREE.BufferAttribute;
      for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / R, p.getY(i) / H);
      const f = mesh(fg, faceMat, false);
      f.rotation.y = phi - Math.PI / 2;
      sl.add(f);
    }
    sl.add(frost);
    sl.add(mesh(rosette(0, H, R * 0.7, 0.014, 1), mat(o.accent, 0.5)));
    sl.rotation.y = Math.PI / 2 + 0.55;
    sl.position.set(-Math.sin(sl.rotation.y) * R * 0.45, 0.0125, -Math.cos(sl.rotation.y) * R * 0.45);
    const plate = new THREE.Group();
    const pl = mesh(new THREE.CylinderGeometry(0.095, 0.075, 0.012, 64), mat("#ffffff", 0.18), false);
    pl.position.y = 0.006;
    plate.add(pl, sl);
    const fs = new THREE.Shape();
    fs.moveTo(-0.062, -0.0045); fs.quadraticCurveTo(-0.066, 0, -0.062, 0.0045);
    fs.lineTo(0.02, 0.002); fs.quadraticCurveTo(0.028, 0.0095, 0.036, 0.0095);
    for (let i = 0; i < 4; i++) { // four tines
      const y = 0.0095 - i * 0.0053;
      fs.lineTo(0.064, y - 0.0004); fs.lineTo(0.064, y - 0.0024); fs.lineTo(0.04, y - 0.0031);
      if (i < 3) fs.lineTo(0.04, y - 0.0053);
    }
    fs.lineTo(0.036, -0.0095); fs.quadraticCurveTo(0.028, -0.0095, 0.02, -0.002); fs.closePath();
    const forkGeo = new THREE.ExtrudeGeometry(fs, { depth: 0.0012, bevelThickness: 0.0004, bevelSize: 0.0003, bevelSegments: 2 });
    forkGeo.rotateX(-Math.PI / 2);
    const fork = mesh(forkGeo, mat("#cfd2d6", 0.25, 1));
    fork.position.set(0.002, 0.0126, 0.066); fork.rotation.y = 0.12;
    plate.add(fork);
    plate.name = "slice-plate"; // the scene may move this off the stand onto the counter
    plate.position.set(extent + 0.13, 0, extent * 0.35);
    outer.add(plate);
  }

  outer.userData.extent = extent + 0.03 + (o.slice ? 0.2 : 0);
  outer.userData.height = BOARD + topY + (o.candles ? 0.08 : 0.04);
  return outer;
}

// ===================================================================== CUPCAKES
export interface CupcakeOpts {
  count: number; cake: keyof typeof colors.sponge; frosting: string; style: "swirl" | "rose" | "dollop";
  topping: "none" | "sprinkles" | "pecans" | "crumbs" | "pearls" | "berry"; liner: string;
}
export const defaultCupcakes: CupcakeOpts = { count: 6, cake: "vanilla", frosting: "#f8f1e2", style: "swirl", topping: "sprinkles", liner: "#f4f1ea" };

export function buildCupcake(o: Omit<CupcakeOpts, "count">, seed = 1) {
  const g = new THREE.Group();
  const rand = rng(seed);
  const linerGeo = new THREE.CylinderGeometry(0.031, 0.024, 0.036, 96, 1, true);
  const p = linerGeo.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 + 0.045 * Math.abs(Math.sin(a * 24));
    p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k);
  }
  linerGeo.computeVertexNormals();
  const liner = mesh(linerGeo, mat(o.liner, o.liner === "#d4af37" ? 0.3 : 0.75, o.liner === "#d4af37" ? 1 : 0, { side: THREE.DoubleSide }));
  liner.position.y = 0.018;
  const base = mesh(new THREE.CylinderGeometry(0.024, 0.024, 0.002, 32), mat(o.liner, 0.75));
  base.position.y = 0.001;
  const top = mesh(new THREE.SphereGeometry(0.033, 32, 12, 0, TAU, 0, Math.PI / 2).scale(1, 0.45, 1), mat(colors.sponge[o.cake], 0.85, 0, { bumpMap: noiseTex("crumb", 2), bumpScale: 2 }));
  top.position.y = 0.035;
  g.add(liner, base, top);
  const fm = new THREE.MeshPhysicalMaterial({ color: o.frosting, roughness: 0.5, sheen: 0.4, sheenRoughness: 0.5 });
  let peak = 0.05;
  if (o.style === "swirl") { g.add(mesh(tallSwirl(0.033, 0.036), fm)); peak = 0.036 + 0.033 * 1.25; }
  else if (o.style === "rose") { g.add(mesh(rosette(0, 0.04, 0, 0.032, seed), fm)); peak = 0.06; }
  else {
    const d = mesh(new THREE.SphereGeometry(0.03, 32, 16, 0, TAU, 0, Math.PI / 2).scale(1, 0.75, 1), fm);
    d.position.y = 0.038; g.add(d); peak = 0.062;
    g.add(mesh(starDrop(0, 0.058, 0, 0.007), fm));
  }
  if (o.topping === "sprinkles" || o.topping === "pearls" || o.topping === "crumbs") {
    // rest each piece on the highest bit of frosting beneath it
    const piped = g.children.filter((c) => (c as THREE.Mesh).material === fm) as THREE.Mesh[];
    const surface = (x: number, z: number) => {
      let y = 0;
      for (const m of piped) {
        const v = m.geometry.attributes.position;
        for (let i = 0; i < v.count; i++) if (Math.hypot(v.getX(i) - x, v.getZ(i) - z) < 0.0026) y = Math.max(y, v.getY(i) + m.position.y);
      }
      return y;
    };
    const geo = o.topping === "sprinkles" ? new THREE.CapsuleGeometry(0.0012, 0.004, 2, 5) : o.topping === "pearls" ? new THREE.SphereGeometry(0.0022, 10, 8) : new THREE.DodecahedronGeometry(0.002);
    const pal = o.topping === "sprinkles" ? ["#e94f6a", "#f4c542", "#4fb0e4", "#7ccf73", "#b07be0"] : o.topping === "pearls" ? ["#f6efe2", "#e6c56a"] : ["#c98b4b", "#b5793c"];
    const ms: THREE.Matrix4[] = [], cs: THREE.Color[] = [];
    for (let i = 0; i < (o.topping === "sprinkles" ? 60 : 30); i++) {
      const a = rand() * TAU, r = Math.sqrt(rand()) * 0.028;
      const x = Math.cos(a) * r, z = Math.sin(a) * r, h = surface(x, z);
      if (!h) continue;
      ms.push(M(x, h + 0.0004, z, Math.PI / 2 + (rand() - 0.5) * 0.7, 0, rand() * TAU));
      cs.push(new THREE.Color(pal[i % pal.length]));
    }
    g.add(scatter(geo, mat("#ffffff", o.topping === "pearls" ? 0.25 : 0.5, o.topping === "pearls" ? 0.3 : 0), ms, cs));
  } else if (o.topping === "pecans") {
    for (let i = 0; i < 2; i++) {
      const pc = mesh(new THREE.SphereGeometry(1, 16, 10).scale(0.011, 0.004, 0.006), mat("#7a4a26", 0.55, 0, { bumpMap: noiseTex("crackle", 4), bumpScale: 3 }));
      pc.position.set(i * 0.006 - 0.003, peak + 0.002 - i * 0.004, i * 0.004);
      pc.rotation.set(0.3, i * 1.3, 0.2);
      g.add(pc);
    }
  } else if (o.topping === "berry") {
    const b = mesh(strawberryGeo(), strawberryMat());
    b.scale.setScalar(0.9); b.rotation.set(Math.PI + 0.25, 0, 0); b.position.y = peak + 0.013;
    g.add(b);
  }
  return g;
}

export function bakeryBox(w: number, d: number, open = true) {
  const g = new THREE.Group();
  const card = mat("#f6f2ea", 0.8);
  const h = 0.06, t = 0.002;
  const floor = mesh(new THREE.BoxGeometry(w, t, d), card); floor.position.y = t / 2;
  g.add(floor);
  // front wall is short, like a window box with the front flap folded down
  for (const [x, z, ww, dd, hh] of [[0, d / 2, w, t, 0.018], [0, -d / 2, w, t, h], [w / 2, 0, t, d, 0.03], [-w / 2, 0, t, d, 0.03]] as const) {
    const s = mesh(new THREE.BoxGeometry(ww, hh, dd), card); s.position.set(x, hh / 2, z); g.add(s);
  }
  if (open) {
    const lid = new THREE.Group();
    const top = mesh(new THREE.BoxGeometry(w, t, d * 0.98), card); top.position.set(0, 0, -d / 2 * 0.98);
    lid.add(top);
    lid.position.set(0, h, -d / 2);
    lid.rotation.x = 1.25; // stands up behind the box, leaning back a little
    g.add(lid);
  }
  return g;
}

export function buildCupcakeBox(o: CupcakeOpts) {
  const root = new THREE.Group();
  const cols = o.count === 12 ? 4 : o.count === 4 ? 2 : 3, rows = Math.ceil(o.count / cols), pitch = 0.075;
  const w = cols * pitch + 0.02, d = rows * pitch + 0.02;
  root.add(bakeryBox(w, d));
  for (let i = 0; i < o.count; i++) {
    const c = buildCupcake(o, i + 1);
    c.position.set((i % cols - (cols - 1) / 2) * pitch, 0.002, (Math.floor(i / cols) - (rows - 1) / 2) * pitch);
    c.rotation.y = i * 1.1;
    root.add(c);
  }
  root.userData.extent = Math.max(w, d) / 2 + 0.03;
  root.userData.height = 0.14;
  return root;
}

// ===================================================================== PIES & CHEESECAKES
export interface PieOpts {
  kind: "cheesecake" | "cream";
  topping: "cherry" | "blueberry" | "strawberry" | "pb-drizzle" | "coconut" | "cookies" | "crumb" | "lime" | "plain";
  crust: "graham" | "chocolate";
  whipped: boolean;
  lid?: boolean;
  label?: string;
}
export const defaultPie: PieOpts = { kind: "cheesecake", topping: "cherry", crust: "graham", whipped: false };

function pieTopTexture(o: PieOpts) {
  const rand = rng(o.topping.length * 7 + (o.kind === "cream" ? 1 : 0));
  const S = 512;
  return canvasTex(S, S, (g) => {
    const base = o.topping === "lime" ? "#e6eaa6" : o.kind === "cream" ? "#fbfaf6" : "#f4ead2";
    g.fillStyle = base; g.fillRect(0, 0, S, S);
    // whipped / smoothed texture
    for (let i = 0; i < 60; i++) {
      g.strokeStyle = `rgba(${o.kind === "cream" ? "200,200,195" : "214,196,160"},${0.15 + rand() * 0.2})`;
      g.lineWidth = 2 + rand() * 6;
      g.beginPath(); const x = rand() * S, y = rand() * S; g.arc(x, y, 20 + rand() * 80, rand() * 6, rand() * 6 + 1.2); g.stroke();
    }
    const glaze = (col: string, hi: string, cover: number) => {
      for (let i = 0; i < 26 * cover; i++) {
        const x = S / 2 + (rand() - 0.5) * S * 0.8 * cover, y = S / 2 + (rand() - 0.5) * S * 0.8 * cover;
        g.fillStyle = col;
        g.beginPath(); g.ellipse(x, y, 30 + rand() * 70, 20 + rand() * 50, rand() * 3, 0, TAU); g.fill();
      }
      for (let i = 0; i < 30; i++) { g.fillStyle = hi; g.beginPath(); g.ellipse(rand() * S, rand() * S, 4 + rand() * 10, 2 + rand() * 4, rand() * 3, 0, TAU); g.fill(); }
    };
    if (o.topping === "cherry") glaze("rgba(160,18,40,0.85)", "rgba(255,190,200,0.5)", 0.7);
    if (o.topping === "strawberry") glaze("rgba(205,40,60,0.85)", "rgba(255,200,205,0.55)", 0.85);
    if (o.topping === "blueberry") { g.fillStyle = "#2d1b3d"; g.beginPath(); g.arc(S / 2, S / 2, S * 0.47, 0, TAU); g.fill(); glaze("rgba(70,40,110,0.8)", "rgba(200,180,255,0.4)", 1); }
    if (o.topping === "pb-drizzle") {
      g.strokeStyle = "#2a1209"; g.lineCap = "round";
      for (let i = 0; i < 5; i++) {
        g.lineWidth = 9 + rand() * 6;
        g.beginPath(); g.moveTo(90 + i * 75, 80); g.bezierCurveTo(60 + i * 80, 300, 140 + i * 70, 300, 100 + i * 75, 440); g.stroke();
      }
    }
    if (o.topping === "crumb") {
      g.fillStyle = "#b9824a"; g.fillRect(0, 0, S, S);
      for (let i = 0; i < 900; i++) { g.fillStyle = rand() > 0.5 ? "#8e5a2b" : "#d4a46a"; g.beginPath(); g.arc(rand() * S, rand() * S, 3 + rand() * 9, 0, TAU); g.fill(); }
    }
    if (o.topping === "cookies") for (let i = 0; i < 260; i++) { g.fillStyle = "#2a1d18"; g.beginPath(); g.arc(rand() * S, rand() * S, 2 + rand() * 6, 0, TAU); g.fill(); }
  });
}

export function buildPie(o: PieOpts) {
  const root = new THREE.Group();
  const rand = rng(o.topping.length * 13);
  const R = 0.115;
  // foil pan with fluted walls
  const pan = new THREE.CylinderGeometry(R, R - 0.02, 0.03, 160, 1, true);
  const p = pan.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 + 0.018 * Math.sin(a * 80);
    p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k);
  }
  pan.computeVertexNormals();
  const panM = mesh(pan, foil()); panM.position.y = 0.015;
  const rim = mesh(new THREE.TorusGeometry(R + 0.004, 0.0025, 6, 120), foil()); rim.rotation.x = Math.PI / 2; rim.position.y = 0.03;
  root.add(panM, rim);
  // crust edge: crumbly ring
  const crustCol = o.crust === "chocolate" ? "#2d1d17" : "#c79158";
  const crust = mesh(new THREE.TorusGeometry(R - 0.006, 0.008, 10, 120), mat(crustCol, 0.95, 0, { bumpMap: noiseTex("crumb", 6), bumpScale: 4 }));
  crust.rotation.x = Math.PI / 2; crust.position.y = 0.031; crust.scale.set(1, 1, 0.75);
  root.add(crust);
  const top = mesh(new THREE.CircleGeometry(R - 0.011, 96), new THREE.MeshStandardMaterial({
    map: pieTopTexture(o), roughness: ["cherry", "strawberry", "blueberry"].includes(o.topping) ? 0.3 : 0.75,
    bumpMap: noiseTex(o.topping === "crumb" ? "crumb" : "spatula", 8), bumpScale: o.topping === "crumb" ? 4 : 1,
  }), false);
  top.rotation.x = -Math.PI / 2; top.position.y = 0.033;
  // a slight dome
  root.add(top);
  const topY = 0.034;
  if (o.topping === "pb-drizzle") {
    for (let i = 0; i < 9; i++) {
      const a = (i / 9) * TAU + rand() * 0.4, d = 0.04 + rand() * 0.045;
      const cup = new THREE.CylinderGeometry(0.009, 0.0075, 0.007, 20);
      const cp = cup.attributes.position as THREE.BufferAttribute;
      for (let j = 0; j < cp.count; j++) { const aa = Math.atan2(cp.getZ(j), cp.getX(j)), k = 1 + 0.05 * Math.sin(aa * 14); cp.setX(j, cp.getX(j) * k); cp.setZ(j, cp.getZ(j) * k); }
      cup.computeVertexNormals();
      const c = mesh(cup, mat("#4a2a1a", 0.55)); c.position.set(Math.cos(a) * d, topY + 0.0035, Math.sin(a) * d);
      root.add(c);
    }
  }
  if (o.topping === "cookies") {
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * TAU;
      const ck = mesh(new THREE.CylinderGeometry(0.013, 0.013, 0.006, 28), mat("#211714", 0.7, 0, { bumpMap: noiseTex("crackle", 9), bumpScale: 2 }));
      ck.position.set(Math.cos(a) * 0.072, topY + 0.008, Math.sin(a) * 0.072);
      ck.rotation.set(0.9, -a, 0);
      root.add(ck);
    }
  }
  if (o.topping === "coconut") {
    const ms: THREE.Matrix4[] = [], cs: THREE.Color[] = [];
    for (let i = 0; i < 160; i++) {
      const a = rand() * TAU, r = Math.sqrt(rand()) * 0.09;
      ms.push(M(Math.cos(a) * r, topY + 0.002, Math.sin(a) * r, rand() * 0.6, rand() * 3, rand() * 0.6));
      cs.push(new THREE.Color(rand() > 0.6 ? "#c88a3c" : rand() > 0.5 ? "#e5b26a" : "#f6efe0"));
    }
    root.add(scatter(new THREE.BoxGeometry(0.008, 0.0012, 0.003), mat("#ffffff", 0.7), ms, cs));
  }
  if (["cherry", "blueberry", "strawberry"].includes(o.topping)) {
    const col = o.topping === "blueberry" ? "#3b2556" : o.topping === "cherry" ? "#8f0f25" : "#c41f33";
    const ms: THREE.Matrix4[] = [];
    for (let i = 0; i < (o.topping === "blueberry" ? 70 : 22); i++) {
      const a = rand() * TAU, r = Math.sqrt(rand()) * (o.topping === "blueberry" ? 0.095 : 0.07);
      ms.push(M(Math.cos(a) * r, topY + 0.002, Math.sin(a) * r, 0, rand() * 3, 0, o.topping === "blueberry" ? 0.0055 : 0.0085));
    }
    root.add(scatter(new THREE.SphereGeometry(1, 14, 10).scale(1, 0.7, 1), glossy(col), ms));
  }
  if (o.topping === "crumb") {
    const ms: THREE.Matrix4[] = [], cs: THREE.Color[] = [];
    for (let i = 0; i < 140; i++) {
      const a = rand() * TAU, r = Math.sqrt(rand()) * 0.1;
      ms.push(M(Math.cos(a) * r, topY + 0.002, Math.sin(a) * r, rand() * 3, rand() * 3, rand() * 3, 0.003 + rand() * 0.004));
      cs.push(new THREE.Color(rand() > 0.5 ? "#a26c37" : "#c9955a"));
    }
    root.add(scatter(new THREE.DodecahedronGeometry(1), mat("#ffffff", 0.95), ms, cs));
  }
  if (o.whipped || o.topping === "lime") {
    const n = 22;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU;
      root.add(mesh(starDrop(Math.cos(a) * (R - 0.022), topY, Math.sin(a) * (R - 0.022), 0.008), mat("#fdfcf8", 0.5)));
    }
  }
  if (o.lid) {
    const lidGeo = new THREE.CylinderGeometry(R + 0.006, R + 0.014, 0.05, 160, 1, true);
    const lp = lidGeo.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < lp.count; i++) { const a = Math.atan2(lp.getZ(i), lp.getX(i)), k = 1 + 0.02 * Math.abs(Math.cos(a * 48)); lp.setX(i, lp.getX(i) * k); lp.setZ(i, lp.getZ(i) * k); }
    lidGeo.computeVertexNormals();
    const lid = mesh(lidGeo, plastic(), false); lid.position.y = 0.035;
    const lidTop = mesh(new THREE.CylinderGeometry(R + 0.004, R + 0.006, 0.006, 96), plastic(), false); lidTop.position.y = 0.062;
    const tray = mesh(new THREE.BoxGeometry(R * 2 + 0.04, 0.004, R * 2 + 0.04), plastic(), false); tray.position.y = 0.002;
    root.add(lid, lidTop, tray);
    if (o.label) { const l = labelMesh(o.label, 0.11, 0.035); l.rotation.x = -Math.PI / 2; l.position.y = 0.066; root.add(l); }
  }
  root.userData.extent = R + 0.03;
  root.userData.height = 0.07;
  return root;
}

// ===================================================================== CUP DESSERTS
export function buildCup(layers: string[], label: string, drizzle = "#2a1209") {
  const root = new THREE.Group();
  const h = 0.095, rb = 0.034, rt = 0.045;
  const rTop = (y: number) => rb + (rt - rb) * (y / h);
  let y = 0.003;
  const each = (h - 0.02) / layers.length;
  layers.forEach((c, i) => {
    const l = mesh(new THREE.CylinderGeometry(rTop(y + each) - 0.002, rTop(y) - 0.002, each, 40), mat(c, i === 0 ? 0.95 : 0.7, 0, { bumpMap: noiseTex(i === 0 ? "crumb" : "spatula", 10 + i), bumpScale: 2 }), false);
    l.position.y = y + each / 2;
    root.add(l);
    y += each;
  });
  const cream = mesh(new THREE.SphereGeometry(rTop(y) - 0.003, 32, 12, 0, TAU, 0, Math.PI / 2).scale(1, 0.35, 1), mat("#fbfaf6", 0.55), false);
  cream.position.y = y;
  root.add(cream);
  const s: Sample[] = [];
  for (let i = 0; i <= 80; i++) { const t = i / 80; s.push({ p: v3((t - 0.5) * 0.06, y + 0.011 + Math.sin(t * 30) * 0.0005, Math.sin(t * 18) * 0.02), r: 0.0018, twist: 0 }); }
  root.add(mesh(sweep(s, 1, 0, 8), glossy(drizzle)));
  const cup = mesh(new THREE.CylinderGeometry(rt, rb, h, 48, 1, true), plastic(), false); cup.position.y = h / 2;
  const dome = mesh(new THREE.SphereGeometry(rt + 0.002, 40, 12, 0, TAU, 0, Math.PI / 2).scale(1, 0.55, 1), plastic(), false); dome.position.y = h;
  root.add(cup, dome);
  const l = labelMesh(label, 0.085, 0.028); l.position.set(0, h + 0.006, rt + 0.004); l.rotation.x = -0.35;
  root.add(l);
  return root;
}

// ===================================================================== PASTRIES
export function cannoli(seed = 1) {
  const g = new THREE.Group();
  const rand = rng(seed);
  const L = 0.13;
  const prof: THREE.Vector2[] = [];
  for (let i = 0; i <= 20; i++) { const y = (i / 20 - 0.5) * L; prof.push(new THREE.Vector2(0.016 + 0.005 * Math.pow(Math.abs(y) / (L / 2), 2), y)); }
  const shellTex = canvasTex(256, 256, (c) => {
    c.fillStyle = "#d59a58"; c.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 400; i++) { c.fillStyle = rand() > 0.5 ? "rgba(140,80,30,0.35)" : "rgba(255,250,240,0.6)"; c.beginPath(); c.arc(rand() * 256, rand() * 256, 1 + rand() * 3, 0, TAU); c.fill(); }
  });
  const shell = mesh(new THREE.LatheGeometry(prof, 36), new THREE.MeshStandardMaterial({ map: shellTex, roughness: 0.6, bumpMap: noiseTex("bubbly", 3), bumpScale: 3, side: THREE.DoubleSide }));
  shell.rotation.z = Math.PI / 2;
  g.add(shell);
  for (const sgn of [-1, 1]) {
    const c = mesh(new THREE.SphereGeometry(1, 20, 14).scale(0.012, 0.0185, 0.0185), mat("#f7f1e3", 0.6, 0, { bumpMap: noiseTex("crumb", 4), bumpScale: 2 }));
    c.position.x = sgn * (L / 2 + 0.001);
    g.add(c);
    const ms: THREE.Matrix4[] = [];
    for (let i = 0; i < 8; i++) { const a = rand() * TAU; ms.push(M(sgn * (L / 2 + 0.008), Math.cos(a) * 0.013, Math.sin(a) * 0.013, rand(), rand(), rand(), 0.0022)); }
    g.add(scatter(new THREE.BoxGeometry(1, 1, 1), mat("#2a160c", 0.6), ms));
  }
  g.position.y = 0.021;
  return g;
}

export function eclair(seed = 1) {
  const g = new THREE.Group();
  const body = mesh(new THREE.CapsuleGeometry(0.019, 0.07, 8, 20).rotateZ(Math.PI / 2).scale(1, 0.85, 1), mat("#b8783a", 0.7, 0, { bumpMap: noiseTex("crackle", seed), bumpScale: 3 }));
  body.position.y = 0.017;
  const glaze = mesh(new THREE.CapsuleGeometry(0.0165, 0.064, 8, 20).rotateZ(Math.PI / 2).scale(1, 0.5, 0.9), glossy("#2a150c"));
  glaze.position.y = 0.024;
  g.add(body, glaze);
  return g;
}

export function creamPuff(seed = 1) {
  const g = new THREE.Group();
  const rand = rng(seed);
  const choux = mat("#d9a45a", 0.75, 0, { bumpMap: noiseTex("crackle", 5), bumpScale: 4 });
  const bottom = mesh(new THREE.SphereGeometry(0.042, 28, 14, 0, TAU, 0, Math.PI / 2).scale(1, 0.55, 1), choux);
  bottom.rotation.x = Math.PI; bottom.position.y = 0.022;
  const cream = mesh(rosette(0, 0.016, 0, 0.044, seed), mat("#fbf7ec", 0.5));
  // powdered-sugar dusting on a golden choux cap
  const dust = canvasTex(256, 256, (c) => {
    c.fillStyle = "#d6a35c"; c.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 1400; i++) { c.fillStyle = `rgba(255,255,255,${0.4 + rand() * 0.5})`; c.fillRect(rand() * 256, rand() * 140, 2, 2); }
  });
  const cap = mesh(new THREE.SphereGeometry(0.04, 28, 14, 0, TAU, 0, Math.PI / 2).scale(1, 0.6, 1), new THREE.MeshStandardMaterial({ map: dust, roughness: 0.8, bumpMap: noiseTex("crackle", 6), bumpScale: 4 }));
  cap.position.set(0.006, 0.05, 0); cap.rotation.z = -0.25;
  g.add(bottom, cream, cap);
  return g;
}

export function cinnamonRoll(seed = 1) {
  const g = new THREE.Group();
  const s: Sample[] = [];
  const turns = 2.6;
  for (let i = 0; i <= 220; i++) {
    const t = i / 220, a = t * turns * TAU + seed;
    const rho = 0.006 + t * 0.036;
    s.push({ p: v3(Math.cos(a) * rho, 0.016, Math.sin(a) * rho), r: 0.0085 * Math.min(1, t * 8 + 0.4) * (1 - Math.max(0, t - 0.95) * 8), twist: 0 });
  }
  g.add(mesh(sweep(s, 1, 0, 14, 1.9), mat("#d29b58", 0.7, 0, { bumpMap: noiseTex("crumb", 7), bumpScale: 2 })));
  const ic = rng(seed);
  for (let k = 0; k < 5; k++) {
    const d: Sample[] = [];
    const z0 = (k - 2) * 0.014;
    for (let i = 0; i <= 40; i++) { const t = i / 40; d.push({ p: v3((t - 0.5) * 0.085, 0.033 - Math.abs(t - 0.5) * 0.012, z0 + Math.sin(t * 9 + ic()) * 0.006), r: 0.0022, twist: 0 }); }
    g.add(mesh(sweep(d, 1, 0, 8), mat("#fbf8f0", 0.35)));
  }
  return g;
}

export function turnover(filling: string, seed = 1) {
  const g = new THREE.Group();
  const tri = new THREE.Shape([new THREE.Vector2(-0.045, -0.03), new THREE.Vector2(0.045, -0.03), new THREE.Vector2(0, 0.045)]);
  const geo = new THREE.ExtrudeGeometry(tri, { depth: 0.006, bevelEnabled: true, bevelThickness: 0.011, bevelSize: 0.01, bevelSegments: 5 });
  geo.rotateX(-Math.PI / 2);
  const body = mesh(geo, mat("#d6a05a", 0.75, 0, { bumpMap: noiseTex("flaky", seed), bumpScale: 4 }));
  body.position.y = 0.012;
  const fill = mesh(new THREE.SphereGeometry(0.016, 16, 10).scale(1.4, 0.5, 0.8), glossy(filling));
  fill.position.set(0, 0.024, 0.02);
  g.add(body, fill);
  for (let k = 0; k < 3; k++) {
    const d: Sample[] = [];
    for (let i = 0; i <= 30; i++) { const t = i / 30; d.push({ p: v3((t - 0.5) * 0.07, 0.031, -0.01 + k * 0.012 + Math.sin(t * 8) * 0.004), r: 0.0016, twist: 0 }); }
    g.add(mesh(sweep(d, 1, 0, 8), mat("#fbf8f0", 0.35)));
  }
  return g;
}

export type CookieKind = "chocolate-chip" | "peanut-butter" | "snickerdoodle" | "oatmeal" | "thumbprint" | "sugar";
export function cookie(kind: CookieKind, seed = 1) {
  const rand = rng(seed * 31 + kind.length);
  const R = 0.04;
  const prof: THREE.Vector2[] = [];
  for (let i = 0; i <= 10; i++) { const t = i / 10; prof.push(new THREE.Vector2(R * Math.sin((Math.PI / 2) * (1 - t)) + 0.0001, 0.011 * Math.pow(t, 0.5))); }
  prof.unshift(new THREE.Vector2(0.0001, 0), new THREE.Vector2(R * 0.98, 0));
  prof.sort((a, b) => a.y - b.y || b.x - a.x);
  const geo = new THREE.LatheGeometry(prof.reverse().reverse(), 48);
  const p = geo.attributes.position as THREE.BufferAttribute, uv = geo.attributes.uv as THREE.BufferAttribute;
  const wob: number[] = []; for (let k = 0; k < 9; k++) wob.push(rand());
  for (let i = 0; i < p.count; i++) {
    const a = Math.atan2(p.getZ(i), p.getX(i));
    let w = 1; for (let k = 0; k < 4; k++) w += Math.sin(a * (k + 2) + wob[k] * 6) * 0.025 * wob[k + 4];
    p.setX(i, p.getX(i) * w); p.setZ(i, p.getZ(i) * w);
    p.setY(i, p.getY(i) * (1 + Math.sin(a * 3 + wob[8] * 5) * 0.08));
    uv.setXY(i, p.getX(i) / (2 * R) + 0.5, p.getZ(i) / (2 * R) + 0.5);
  }
  geo.computeVertexNormals();
  const base = { "chocolate-chip": "#c98b4b", "peanut-butter": "#c9894a", snickerdoodle: "#e2bb80", oatmeal: "#b88350", thumbprint: "#f0d9ab", sugar: "#ecd49a" }[kind];
  const tex = canvasTex(256, 256, (c) => {
    c.fillStyle = base; c.fillRect(0, 0, 256, 256);
    const grd = c.createRadialGradient(128, 128, 40, 128, 128, 130);
    grd.addColorStop(0, "rgba(255,240,210,0.0)"); grd.addColorStop(1, "rgba(120,60,20,0.45)");
    c.fillStyle = grd; c.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 300; i++) { c.fillStyle = rand() > 0.5 ? "rgba(120,70,30,0.25)" : "rgba(255,240,200,0.3)"; c.beginPath(); c.arc(rand() * 256, rand() * 256, 1 + rand() * 4, 0, TAU); c.fill(); }
    if (kind === "peanut-butter") {
      c.strokeStyle = "rgba(110,60,25,0.6)"; c.lineWidth = 5;
      for (let i = -3; i <= 3; i++) { c.beginPath(); c.moveTo(40, 128 + i * 16); c.lineTo(216, 128 + i * 16); c.stroke(); c.beginPath(); c.moveTo(128 + i * 16, 40); c.lineTo(128 + i * 16, 216); c.stroke(); }
    }
    if (kind === "snickerdoodle") for (let i = 0; i < 900; i++) { c.fillStyle = "rgba(140,70,25,0.45)"; c.fillRect(rand() * 256, rand() * 256, 2, 2); }
    if (kind === "oatmeal") for (let i = 0; i < 70; i++) { c.fillStyle = "rgba(235,215,170,0.8)"; c.beginPath(); c.ellipse(rand() * 256, rand() * 256, 6, 3, rand() * 3, 0, TAU); c.fill(); }
    if (kind === "thumbprint") {
      c.strokeStyle = "rgba(255,255,255,0.9)"; c.lineWidth = 4;
      for (let i = 0; i < 4; i++) { c.beginPath(); c.moveTo(50, 70 + i * 40); c.bezierCurveTo(110, 40 + i * 40, 150, 110 + i * 40, 210, 80 + i * 40); c.stroke(); }
    }
  });
  const g = new THREE.Group();
  g.add(mesh(geo, new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8, bumpMap: noiseTex(kind === "snickerdoodle" || kind === "peanut-butter" ? "crackle" : "crumb", seed), bumpScale: 3 })));
  if (kind === "chocolate-chip" || kind === "oatmeal") {
    const ms: THREE.Matrix4[] = [];
    for (let i = 0; i < (kind === "oatmeal" ? 5 : 11); i++) { const a = rand() * TAU, r = Math.sqrt(rand()) * R * 0.8; ms.push(M(Math.cos(a) * r, 0.0095 - (r / R) * 0.006, Math.sin(a) * r, rand(), rand() * 3, rand(), 0.0045)); }
    g.add(scatter(new THREE.ConeGeometry(1, 1, 6), mat(kind === "oatmeal" ? "#6b3d1d" : "#2c160b", 0.45), ms));
  }
  if (kind === "thumbprint") {
    const jam = mesh(new THREE.SphereGeometry(0.013, 20, 10, 0, TAU, 0, Math.PI / 2).scale(1, 0.4, 1), glossy("#b5203d"));
    jam.position.y = 0.009; g.add(jam);
  }
  return g;
}

export function sheetPan(w = 0.33, d = 0.24, label?: string) {
  const g = new THREE.Group();
  const al = mat("#c7c9cc", 0.35, 0.85);
  const floor = mesh(new THREE.BoxGeometry(w, 0.002, d), al); floor.position.y = 0.001;
  g.add(floor);
  for (const [x, z, ww, dd] of [[0, d / 2, w, 0.002], [0, -d / 2, w, 0.002], [w / 2, 0, 0.002, d], [-w / 2, 0, 0.002, d]] as const) {
    const s = mesh(new THREE.BoxGeometry(ww, 0.02, dd), al); s.position.set(x, 0.01, z); g.add(s);
    const r = mesh(new THREE.CylinderGeometry(0.003, 0.003, Math.max(ww, dd), 8), al);
    r.position.set(x, 0.02, z); r.rotation.set(ww > dd ? 0 : Math.PI / 2, 0, ww > dd ? Math.PI / 2 : 0);
    if (ww > dd) r.rotation.set(0, 0, Math.PI / 2); else r.rotation.set(Math.PI / 2, 0, 0);
    g.add(r);
  }
  const paper = new THREE.PlaneGeometry(w * 0.92, d * 0.9, 12, 10);
  const pp = paper.attributes.position as THREE.BufferAttribute, rr = rng(Math.round(w * 1000));
  for (let i = 0; i < pp.count; i++) pp.setZ(i, rr() * 0.0015);
  paper.computeVertexNormals();
  const pm = mesh(paper, mat("#f4f1ea", 0.9), false); pm.rotation.x = -Math.PI / 2; pm.position.y = 0.0035;
  g.add(pm);
  if (label) {
    const l = labelMesh(label, 0.12, 0.038); l.position.set(0, 0.03, d / 2 + 0.004); l.rotation.x = -0.25;
    g.add(l);
  }
  return g;
}

function loafGeo(w: number, h: number, d: number, dome: number) {
  const g = new RoundedBoxGeometry(w, h, d, 4, Math.min(h, d) * 0.22);
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    if (y > 0) p.setY(i, y + dome * (1 - Math.pow((2 * z) / d, 2)) * (1 - Math.pow((2 * x) / w, 6)) * (y / (h / 2)));
    const flare = 1 - ((h / 2 - y) / h) * 0.08; // pans are narrower at the bottom
    p.setX(i, x * flare); p.setZ(i, z * flare);
  }
  g.computeVertexNormals();
  g.translate(0, h / 2, 0);
  return g;
}

export function poundCake(glaze: string, label?: string) {
  const g = new THREE.Group();
  g.add(mesh(loafGeo(0.2, 0.06, 0.085, 0.018), mat("#c98a43", 0.6, 0, { bumpMap: noiseTex("crumb", 12), bumpScale: 2 })));
  // glaze: a thin shell over the domed top with drips down the long sides
  const gl = loafGeo(0.192, 0.02, 0.089, 0.018);
  gl.translate(0, 0.0435, 0);
  g.add(mesh(gl, glossy(glaze), false));
  const r = rng(glaze.length + 3), drips: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 18; i++) {
    const x = -0.088 + (i / 17) * 0.176, side = i % 2 ? 1 : -1, L = 0.006 + r() * 0.022;
    const c = new THREE.CapsuleGeometry(0.004, L, 3, 8);
    c.translate(x + (r() - 0.5) * 0.006, 0.052 - L / 2, side * 0.0445);
    drips.push(c);
  }
  g.add(mesh(mergeGeometries(drips), glossy(glaze)));
  const box = mesh(new RoundedBoxGeometry(0.23, 0.1, 0.115, 2, 0.01), plastic(), false); box.position.y = 0.05;
  g.add(box);
  if (label) { const l = labelMesh(label, 0.1, 0.032); l.rotation.x = -Math.PI / 2; l.position.y = 0.101; g.add(l); }
  return g;
}

export function breadLoaf(color = "#c98a43") {
  const g = new THREE.Group();
  g.add(mesh(loafGeo(0.21, 0.075, 0.11, 0.035), mat(color, 0.55, 0, { bumpMap: noiseTex("crumb", 14), bumpScale: 2 })));
  // slashes on top
  for (let k = 0; k < 3; k++) {
    const s = mesh(new THREE.CapsuleGeometry(0.004, 0.06, 3, 8).rotateZ(Math.PI / 2).rotateY(0.6), mat("#e8c48a", 0.8), false);
    s.position.set(-0.06 + k * 0.06, 0.106, 0); s.scale.y = 0.4;
    g.add(s);
  }
  // bakery bag
  const bag = mesh(new RoundedBoxGeometry(0.24, 0.13, 0.14, 2, 0.02), plastic(), false); bag.position.y = 0.065;
  g.add(bag);
  return g;
}

export function fudgeBar(layers: string[], seed = 1) {
  const g = new THREE.Group();
  const r = rng(seed);
  let y = 0;
  layers.forEach((c, i) => {
    const h = i === 0 ? 0.02 : 0.013;
    const b = mesh(new THREE.BoxGeometry(0.042, h, 0.04), mat(c, i === layers.length - 1 ? 0.3 : 0.7, 0, { bumpMap: noiseTex("crumb", seed + i), bumpScale: 1 }));
    b.position.y = y + h / 2; y += h; g.add(b);
  });
  g.rotation.y = r() * 0.4;
  return g;
}

export type PastryKind = "cinnamon-roll" | "cannoli" | "eclair" | "cream-puff" | "cherry-turnover" | "blueberry-turnover";
export interface PastryOpts { kinds: PastryKind[]; count: number }
export const defaultPastry: PastryOpts = { kinds: ["cinnamon-roll", "cannoli", "eclair"], count: 6 };
export function pastry(kind: PastryKind, seed = 1) {
  if (kind === "cinnamon-roll") return cinnamonRoll(seed);
  if (kind === "cannoli") return cannoli(seed);
  if (kind === "eclair") return eclair(seed);
  if (kind === "cream-puff") return creamPuff(seed);
  return turnover(kind === "cherry-turnover" ? "#a3132f" : "#3e2a63", seed);
}
export function buildPastryBox(o: PastryOpts) {
  const root = new THREE.Group();
  const kinds = o.kinds.length ? o.kinds : defaultPastry.kinds;
  const cols = o.count === 12 ? 4 : 3, rows = Math.ceil(o.count / cols), pitch = 0.1;
  const w = cols * pitch + 0.02, d = rows * pitch * 0.95 + 0.02;
  root.add(bakeryBox(w, d));
  const paper = mesh(new THREE.PlaneGeometry(w * 0.95, d * 0.95), mat("#f4f1ea", 0.9), false);
  paper.rotation.x = -Math.PI / 2; paper.position.y = 0.0025; root.add(paper);
  for (let i = 0; i < o.count; i++) {
    const k = kinds[i % kinds.length];
    const p = pastry(k, i + 1);
    p.position.set((i % cols - (cols - 1) / 2) * pitch, 0.003, (Math.floor(i / cols) - (rows - 1) / 2) * pitch * 0.95);
    p.rotation.y = k === "cannoli" || k === "eclair" ? 0.5 + i * 0.2 : i;
    if (k === "cannoli" || k === "eclair") p.scale.setScalar(0.85);
    root.add(p);
  }
  root.userData.extent = Math.max(w, d) / 2 + 0.03;
  root.userData.height = 0.1;
  return root;
}

export interface CookieOpts { kinds: CookieKind[]; count: number }
export const defaultCookies: CookieOpts = { kinds: ["chocolate-chip", "peanut-butter", "snickerdoodle"], count: 12 };
export function buildCookieBox(o: CookieOpts) {
  const root = new THREE.Group();
  const kinds = o.kinds.length ? o.kinds : defaultCookies.kinds;
  const cols = o.count === 12 ? 4 : 3, rows = Math.ceil(o.count / cols / 1.5), pitch = 0.085;
  const w = cols * pitch + 0.02, d = Math.max(rows, 2) * pitch + 0.02;
  root.add(bakeryBox(w, d));
  for (let i = 0; i < o.count; i++) {
    const c = cookie(kinds[i % kinds.length], i + 3);
    const col = i % cols, row = Math.floor(i / cols);
    c.position.set((col - (cols - 1) / 2) * pitch, 0.003 + (row % 2) * 0.008 + Math.floor(row / 2) * 0.012, ((row % 2 ? 0.5 : -0.5) * pitch * 0.55) + (Math.floor(row / 2) - 0.5) * pitch * 0.4);
    c.rotation.set(-0.12 * (row % 2 ? -1 : 1), i, 0);
    root.add(c);
  }
  root.userData.extent = Math.max(w, d) / 2 + 0.03;
  root.userData.height = 0.08;
  return root;
}
