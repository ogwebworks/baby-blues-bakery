// Shared building blocks for the bakery scene: piping sweeps, canvas textures, labels, materials.
// Units are metres throughout, so products sit at real-world sizes.
import * as THREE from "three";

export const TAU = Math.PI * 2;

export function rng(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

// ---------- materials (cached, so a shelf of the same item shares one material) ----------
const matCache = new Map<string, THREE.Material>();
export function mat(color: THREE.ColorRepresentation, rough = 0.6, metal = 0, extra: Partial<THREE.MeshStandardMaterialParameters> = {}) {
  const key = `${new THREE.Color(color).getHexString()}|${rough}|${metal}|${JSON.stringify(extra, (k, v) => (v && v.isTexture ? v.uuid : v))}`;
  let m = matCache.get(key);
  if (!m) {
    m = new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...extra });
    matCache.set(key, m);
  }
  return m as THREE.MeshStandardMaterial;
}
export const glossy = (c: THREE.ColorRepresentation) => mat(c, 0.22, 0);
export const plastic = () =>
  mat("#ffffff", 0.06, 0, { transparent: true, opacity: 0.16, depthWrite: false, envMapIntensity: 1.4 });
export const glass = () =>
  mat("#e8f2f5", 0.03, 0, { transparent: true, opacity: 0.1, depthWrite: false, envMapIntensity: 1.6 });
export const steel = () => mat("#c9ccd0", 0.32, 0.9);
export const foil = () => mat("#d4d6da", 0.22, 1);

export function mesh(g: THREE.BufferGeometry, m: THREE.Material, cast = true) {
  const o = new THREE.Mesh(g, m);
  o.castShadow = cast;
  o.receiveShadow = true;
  return o;
}

// ---------- canvas textures ----------
export function canvasTex(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, srgb = true) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

/** Soft noise used as a bump map for crumb, pastry and frosting surfaces */
const noiseCache = new Map<string, THREE.Texture>();
export function noiseTex(kind: "crumb" | "spatula" | "flaky" | "bubbly" | "crackle", seed = 1) {
  const key = kind + seed;
  const hit = noiseCache.get(key);
  if (hit) return hit;
  const rand = rng(seed);
  const t = canvasTex(512, 512, (g) => {
    g.fillStyle = "#808080";
    g.fillRect(0, 0, 512, 512);
    if (kind === "spatula") {
      g.filter = "blur(2px)";
      for (let i = 0; i < 160; i++) {
        g.fillStyle = rand() > 0.5 ? `rgba(255,255,255,${0.06 + rand() * 0.14})` : `rgba(0,0,0,${0.06 + rand() * 0.14})`;
        const y = rand() * 512, x = rand() * 512, w = 80 + rand() * 400;
        g.fillRect(x, y, w, 1 + rand() * 4);
        g.fillRect(x - 512, y, w, 1 + rand() * 4);
      }
    } else if (kind === "bubbly") {
      for (let i = 0; i < 900; i++) {
        const x = rand() * 512, y = rand() * 512, r = 2 + rand() * 9;
        const grd = g.createRadialGradient(x, y, 0, x, y, r);
        grd.addColorStop(0, "rgba(255,255,255,0.9)");
        grd.addColorStop(1, "rgba(255,255,255,0)");
        g.fillStyle = grd;
        g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill();
      }
    } else if (kind === "crackle") {
      g.strokeStyle = "rgba(0,0,0,0.55)";
      for (let i = 0; i < 70; i++) {
        let x = rand() * 512, y = rand() * 512;
        g.lineWidth = 1 + rand() * 2.5;
        g.beginPath(); g.moveTo(x, y);
        for (let k = 0; k < 6; k++) { x += (rand() - 0.5) * 60; y += (rand() - 0.5) * 60; g.lineTo(x, y); }
        g.stroke();
      }
      g.filter = "blur(1.5px)";
      g.drawImage(g.canvas, 0, 0);
    } else {
      const n = kind === "flaky" ? 2200 : 3200;
      for (let i = 0; i < n; i++) {
        const x = rand() * 512, y = rand() * 512;
        g.fillStyle = rand() > 0.5 ? `rgba(255,255,255,${rand() * 0.6})` : `rgba(0,0,0,${rand() * 0.6})`;
        if (kind === "flaky") g.fillRect(x, y, 6 + rand() * 30, 1 + rand() * 2);
        else { g.beginPath(); g.arc(x, y, 0.8 + rand() * 2.4, 0, TAU); g.fill(); }
      }
    }
  }, false);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  noiseCache.set(key, t);
  return t;
}

// ---------- labels and signs ----------
export const fonts = {
  label: '"Figtree Variable", "Figtree", Arial, sans-serif',
  hand: '"Caveat", "Segoe Print", cursive',
  serif: '"Young Serif", Georgia, serif',
};

function fitLines(g: CanvasRenderingContext2D, text: string, maxW: number, size: number, weight: string, family: string) {
  const words = text.split(" ");
  let s = size;
  for (; s > 10; s -= 2) {
    g.font = `${weight} ${s}px ${family}`;
    const lines: string[] = [];
    let cur = "";
    for (const w of words) {
      const t = cur ? cur + " " + w : w;
      if (g.measureText(t).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t;
    }
    lines.push(cur);
    if (lines.length <= 2 && lines.every((l) => g.measureText(l).width <= maxW)) return { lines, size: s };
  }
  return { lines: [text], size: s };
}

/** White printed product sticker, like the ones on trays and clamshells */
export function labelMesh(text: string, w = 0.1, h = 0.034, sub = "FRESH TODAY") {
  const W = 640, H = Math.round((640 * h) / w);
  const tex = canvasTex(W, H, (g) => {
    g.fillStyle = "#fbfbf8";
    g.beginPath(); g.roundRect(0, 0, W, H, 18); g.fill();
    g.fillStyle = "#1d1d1f";
    g.textAlign = "center";
    g.textBaseline = "middle";
    const { lines, size } = fitLines(g, text.toUpperCase(), W * 0.88, H * 0.36, "800", fonts.label);
    g.font = `800 ${size}px ${fonts.label}`;
    const lh = size * 1.02, top = H * 0.42 - ((lines.length - 1) * lh) / 2;
    lines.forEach((l, i) => g.fillText(l, W / 2, top + i * lh));
    if (sub) {
      g.font = `700 ${Math.round(size * 0.38)}px ${fonts.label}`;
      g.fillStyle = "#4a4a4d";
      g.fillText(sub, W / 2, Math.min(H - size * 0.32, top + lines.length * lh));
    }
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.5, transparent: true }));
  m.receiveShadow = true;
  return m;
}

/** Small chalkboard sign on a wooden easel stand */
export function chalkSign(text: string, w = 0.11, h = 0.08) {
  const g = new THREE.Group();
  const W = 512, H = Math.round((512 * h) / w);
  const tex = canvasTex(W, H, (c) => {
    c.fillStyle = "#e6d3b0"; // wooden scalloped frame
    c.beginPath(); c.roundRect(0, 0, W, H, 40); c.fill();
    c.fillStyle = "#1f2422";
    c.beginPath(); c.roundRect(18, 18, W - 36, H - 36, 30); c.fill();
    c.fillStyle = "rgba(255,255,255,0.05)";
    for (let i = 0; i < 40; i++) c.fillRect(Math.random() * W, Math.random() * H, 60, 2);
    c.fillStyle = "#f4f1ea";
    c.textAlign = "center";
    c.textBaseline = "middle";
    const { lines, size } = fitLines(c, text, W * 0.8, H * 0.34, "600", fonts.hand);
    c.font = `600 ${size}px ${fonts.hand}`;
    const lh = size * 0.95, top = H / 2 - ((lines.length - 1) * lh) / 2;
    lines.forEach((l, i) => c.fillText(l, W / 2, top + i * lh));
  });
  const board = mesh(new THREE.BoxGeometry(w, h, 0.004), [mat("#d9c29b", 0.7), mat("#d9c29b", 0.7), mat("#d9c29b", 0.7), mat("#d9c29b", 0.7), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.9 }), mat("#d9c29b", 0.7)] as unknown as THREE.Material);
  board.position.y = h / 2 + 0.012;
  board.rotation.x = -0.12;
  const foot = mesh(new THREE.BoxGeometry(w * 0.5, 0.014, 0.03), mat("#efe6d6", 0.7));
  foot.position.set(0, 0.007, 0.006);
  g.add(board, foot);
  return g;
}

// ---------- piping ----------
export interface Sample { p: THREE.Vector3; r: number; twist: number }

/** Sweep a star-tip (ridged) cross-section along a path of samples */
export function sweep(s: Sample[], ridges = 8, depth = 0.16, radial = 18, squash = 1): THREE.BufferGeometry {
  const n = s.length;
  const pos = new Float32Array(n * radial * 3);
  const up = v3(0, 1, 0);
  const T = v3(), N = v3(), B = v3(), prevT = v3();
  const q = new THREE.Quaternion();
  for (let i = 0; i < n; i++) {
    const a = s[Math.max(i - 1, 0)].p, b = s[Math.min(i + 1, n - 1)].p;
    T.subVectors(b, a).normalize();
    if (i === 0) {
      N.copy(up).addScaledVector(T, -T.dot(up));
      if (N.lengthSq() < 1e-6) N.set(1, 0, 0).addScaledVector(T, -T.x);
      N.normalize();
    } else {
      q.setFromUnitVectors(prevT, T);
      N.applyQuaternion(q).addScaledVector(T, -T.dot(N)).normalize();
    }
    B.crossVectors(T, N);
    prevT.copy(T);
    const { p, r, twist } = s[i];
    for (let j = 0; j < radial; j++) {
      const th = (j / radial) * TAU;
      const rr = r * (1 + depth * Math.cos(ridges * (th + twist)));
      const cx = Math.cos(th) * rr, cy = Math.sin(th) * rr * squash;
      const k = (i * radial + j) * 3;
      pos[k] = p.x + N.x * cy + B.x * cx;
      pos[k + 1] = p.y + N.y * cy + B.y * cx;
      pos[k + 2] = p.z + N.z * cy + B.z * cx;
    }
  }
  const idx: number[] = [];
  for (let i = 0; i < n - 1; i++)
    for (let j = 0; j < radial; j++) {
      const a = i * radial + j, b = i * radial + ((j + 1) % radial);
      idx.push(a, a + radial, b, b, a + radial, b + radial);
    }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** Star-tip rosette piped on a flat surface at height y */
export function rosette(cx: number, y: number, cz: number, size: number, start = 0) {
  const steps = 130, turns = 1.75, s: Sample[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const a = start + t * turns * TAU;
    const rho = size * (0.06 + 0.66 * Math.pow(t, 0.75));
    const ramp = Math.min(t / 0.06, 1), tail = 1 - Math.pow(Math.max((t - 0.8) / 0.2, 0), 1.6) * 0.92;
    const r = size * 0.4 * (0.35 + 0.65 * ramp) * tail;
    s.push({ p: v3(cx + Math.cos(a) * rho, y + r * 0.75 + (1 - t) * size * 0.32, cz + Math.sin(a) * rho), r, twist: t * 0.6 });
  }
  return sweep(s, 8, 0.26, 22);
}

/** Classic tall cupcake swirl: piped from the outside in, rising */
export function tallSwirl(R: number, y: number, rate = 1) {
  const steps = 200, turns = 2.6, s: Sample[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const a = t * turns * TAU;
    const rho = R * (0.78 * (1 - t) + 0.02);
    const tube = R * (0.36 - 0.22 * t) * Math.min(1, (1 - t) / 0.06 + 0.15) * Math.min(1, t / 0.03 + 0.5);
    s.push({ p: v3(Math.cos(a) * rho, y + tube * 0.85 + t * R * 1.05 * rate, Math.sin(a) * rho), r: tube, twist: t * 1.2 });
  }
  return sweep(s, 8, 0.2, 22);
}

/** Star drop ("kiss"): a single upright star-tip pull */
export function starDrop(x: number, y: number, z: number, size: number) {
  const s: Sample[] = [];
  for (let i = 0; i <= 24; i++) {
    const t = i / 24;
    const r = size * Math.pow(Math.sin(Math.PI * Math.min(0.5 + t * 0.5, 1)), 0.7) * (1 - t * 0.85) + size * 0.02;
    s.push({ p: v3(x, y + t * size * 1.5, z), r, twist: t * 1.2 });
  }
  return sweep(s, 7, 0.32, 21);
}

/** Border along a closed outline (points with outward normals): shell, bead or ruffle */
export interface EdgePt { x: number; z: number; nx: number; nz: number }
export function borderAlong(pts: EdgePt[], y: number, count: number, size: number, kind: "shell" | "bead", lift = 0) {
  const steps = count * (kind === "shell" ? 22 : 14);
  const s: Sample[] = [];
  const at = (t: number) => {
    const f = t * pts.length, i = Math.floor(f) % pts.length, j = (i + 1) % pts.length, k = f - Math.floor(f);
    const a = pts[i], b = pts[j];
    return { x: a.x + (b.x - a.x) * k, z: a.z + (b.z - a.z) * k, nx: a.nx + (b.nx - a.nx) * k, nz: a.nz + (b.nz - a.nz) * k };
  };
  for (let i = 0; i <= steps; i++) {
    const t = i / steps, f = i === steps ? 1 : (t * count) % 1;
    const shape = kind === "shell"
      ? Math.pow(Math.sin(Math.PI * Math.pow(f, 0.45)), 0.7)
      : Math.pow(Math.sin(Math.PI * f), 0.6);
    const r = size * ((kind === "shell" ? 0.28 : 0.18) + (kind === "shell" ? 0.72 : 0.82) * shape);
    const p = at(t);
    const out = kind === "shell" ? r * 0.25 : -size * 0.3;
    s.push({ p: v3(p.x + p.nx * out, y + (lift ? lift : r * 0.78), p.z + p.nz * out), r, twist: kind === "shell" ? f * 0.9 : 0 });
  }
  return kind === "shell" ? sweep(s, 7, 0.2) : sweep(s, 6, 0.05, 14);
}

/** Evenly spaced points around a 2D shape, mapped to the XZ plane (shape y → -z), with outward normals */
export function edgePoints(shape: THREE.Shape, n: number, inset = 0): EdgePt[] {
  const raw = shape.getSpacedPoints(n).slice(0, n);
  let cx = 0, cy = 0;
  raw.forEach((p) => { cx += p.x; cy += p.y; });
  cx /= n; cy /= n;
  return raw.map((p, i) => {
    const a = raw[(i - 1 + n) % n], b = raw[(i + 1) % n];
    let nx = b.y - a.y, ny = -(b.x - a.x);
    const l = Math.hypot(nx, ny) || 1;
    nx /= l; ny /= l;
    if (nx * (p.x - cx) + ny * (p.y - cy) < 0) { nx = -nx; ny = -ny; }
    return { x: p.x - nx * inset, z: -(p.y - ny * inset), nx, nz: -ny };
  });
}

/** Instanced scatter helper */
export function scatter(geo: THREE.BufferGeometry, m: THREE.Material, mats: THREE.Matrix4[], colors?: THREE.Color[]) {
  const inst = new THREE.InstancedMesh(geo, m, Math.max(mats.length, 1));
  inst.count = mats.length;
  mats.forEach((mm, i) => inst.setMatrixAt(i, mm));
  if (colors) colors.forEach((c, i) => inst.setColorAt(i, c));
  inst.castShadow = true;
  inst.receiveShadow = true;
  return inst;
}

export function disposeTree(o: THREE.Object3D) {
  o.traverse((c) => {
    const m = c as THREE.Mesh;
    if (m.isMesh) {
      m.geometry.dispose();
      const ms = Array.isArray(m.material) ? m.material : [m.material];
      for (const x of ms) {
        if (!matCache.size || ![...matCache.values()].includes(x)) {
          (x as THREE.MeshStandardMaterial).map?.dispose();
          x.dispose();
        }
      }
    }
  });
}
