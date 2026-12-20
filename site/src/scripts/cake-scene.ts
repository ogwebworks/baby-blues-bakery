// Procedural three-tier cake for the hero.
// Built in code (no model download): every layer is its own mesh so the cake can open up on scroll.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { mergeVertices } from "three/addons/utils/BufferGeometryUtils.js";

export interface CakeController {
  /** 0 = assembled, 1 = fully opened into layers */
  setOpen(amount: number): void;
  /** screen positions (CSS px, relative to the container) of the label anchors */
  onLabels(cb: (pts: { id: string; x: number; y: number; visible: boolean }[]) => void): void;
  setActive(active: boolean): void;
  renderOnce(): void;
  dispose(): void;
}

interface Options {
  still?: boolean; // render a single frame (used to make the static fallback images)
  open?: number;
  angle?: number;
}

const COLORS = {
  sponge: 0xeccf96,
  spongeCrumb: 0xd9b373,
  filling: 0xc23a55,
  buttercream: 0xf9ead6,
  ganache: 0x3a1d12,
  berry: 0xc4233d,
  leaf: 0x4f8a35,
  blueFlower: 0xb9d4e8,
  pinkFlower: 0xf3b9c9,
  flowerHeart: 0xf4d27a,
  bead: 0xf7d6df,
  beadBlue: 0xd3e6f2,
  stand: 0xcfe2ee,
};

// Small deterministic noise so the buttercream looks hand-spread, not machined.
function hash(n: number) {
  const s = Math.sin(n * 127.1) * 43758.5453;
  return s - Math.floor(s);
}
function wobble(theta: number, y: number, seed: number) {
  return (
    Math.sin(theta * 7 + seed) * 0.35 +
    Math.sin(theta * 13 + y * 9 + seed * 2) * 0.25 +
    Math.sin(theta * 29 + y * 21 + seed * 3) * 0.12
  );
}

/** Half of a frosting shell: wall + rounded top edge + top, as a lathe over half a turn. */
function shellHalf(R: number, H: number, phiStart: number, seed: number) {
  const rr = 0.09;
  const pts: THREE.Vector2[] = [];
  pts.push(new THREE.Vector2(R, 0));
  const wallSteps = 14;
  for (let i = 1; i <= wallSteps; i++) pts.push(new THREE.Vector2(R, ((H - rr) * i) / wallSteps));
  for (let i = 1; i <= 8; i++) {
    const a = (i / 8) * (Math.PI / 2);
    pts.push(new THREE.Vector2(R - rr + Math.cos(a) * rr, H - rr + Math.sin(a) * rr));
  }
  for (let i = 1; i <= 6; i++) pts.push(new THREE.Vector2((R - rr) * (1 - i / 6) + 0.0001, H));
  const geo = new THREE.LatheGeometry(pts, 96, phiStart - 0.012, Math.PI + 0.024); // halves overlap: no seam
  const pos = geo.attributes.position as THREE.BufferAttribute;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const r = Math.hypot(v.x, v.z);
    if (r < 0.05) continue;
    const theta = Math.atan2(v.z, v.x);
    const k = 1 + 0.006 * wobble(theta, v.y, seed) * Math.min(1, r / R);
    v.x *= k;
    v.z *= k;
    if (v.y > H - 0.02) v.y += 0.008 * wobble(theta * 0.5, r, seed + 4);
    pos.setXYZ(i, v.x, v.y, v.z);
  }
  geo.computeVertexNormals();
  return geo;
}

/** Ganache drip skirt: an open cylinder whose bottom edge hangs in rounded drips. */
function dripSkirt(R: number, top: number, seed: number) {
  const radial = 220;
  const rows = 26;
  const maxLen = 0.5;
  const geo = new THREE.CylinderGeometry(R, R, maxLen, radial, rows, true);
  geo.translate(0, top - maxLen / 2, 0);
  const drips = Array.from({ length: 15 }, (_, i) => ({
    at: (i / 15) * Math.PI * 2 + (hash(seed + i) - 0.5) * 0.3,
    w: 0.1 + hash(seed + i * 3.1) * 0.1,
    len: 0.12 + hash(seed + i * 7.7) * 0.3,
  }));
  const lengthAt = (theta: number) => {
    let L = 0.07 + 0.015 * Math.sin(theta * 5 + seed);
    for (const d of drips) {
      const TAU = Math.PI * 2;
      let dt = (((theta - d.at) % TAU) + TAU) % TAU; // wrap to [0, 2π)
      dt = Math.min(dt, TAU - dt);
      const u = dt / d.w;
      if (u < 1) L = Math.max(L, 0.07 + d.len * Math.sqrt(1 - u * u)); // semicircle → rounded drip tip
    }
    return L;
  };
  const pos = geo.attributes.position as THREE.BufferAttribute;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const theta = Math.atan2(v.z, v.x);
    const t = (top - v.y) / maxLen; // 0 at top, 1 at bottom
    const L = lengthAt(theta);
    const y = top - t * L;
    const bulge = 1 + 0.012 + 0.02 * Math.pow(t, 3) * (L / 0.4); // drips thicken as they hang
    pos.setXYZ(i, v.x * bulge, y, v.z * bulge);
  }
  // weld the cylinder's seam so light flows smoothly across it
  geo.deleteAttribute("uv");
  geo.deleteAttribute("normal");
  const welded = mergeVertices(geo, 1e-4);
  welded.computeVertexNormals();
  return welded;
}

function strawberry(mat: THREE.Material, leafMat: THREE.Material) {
  const pts: THREE.Vector2[] = [];
  const n = 18;
  for (let i = 0; i <= n; i++) {
    const t = i / n; // 0 tip → 1 shoulder
    const r = Math.sin(Math.pow(t, 0.75) * Math.PI * 0.62) * 0.12 * (1 - Math.pow(Math.max(t - 0.86, 0) * 5, 2) * 0.7);
    pts.push(new THREE.Vector2(Math.max(r, 0.0005), t * 0.26));
  }
  pts.push(new THREE.Vector2(0.0005, 0.262));
  const body = new THREE.Mesh(new THREE.LatheGeometry(pts, 28), mat);
  const g = new THREE.Group();
  g.add(body);
  const leafGeo = new THREE.ConeGeometry(0.03, 0.11, 4);
  leafGeo.rotateZ(Math.PI / 2);
  leafGeo.translate(0.06, 0, 0);
  for (let i = 0; i < 6; i++) {
    const leaf = new THREE.Mesh(leafGeo, leafMat);
    leaf.position.y = 0.255;
    leaf.rotation.set(0, (i / 6) * Math.PI * 2, -0.35);
    leaf.scale.set(1, 0.35, 1);
    g.add(leaf);
  }
  return g;
}

function sugarFlower(petalMat: THREE.Material, heartMat: THREE.Material, size = 1) {
  const g = new THREE.Group();
  const petal = new THREE.SphereGeometry(1, 16, 10);
  for (let i = 0; i < 5; i++) {
    const m = new THREE.Mesh(petal, petalMat);
    const a = (i / 5) * Math.PI * 2;
    m.scale.set(0.075 * size, 0.045 * size, 0.022 * size);
    m.position.set(Math.cos(a) * 0.06 * size, Math.sin(a) * 0.06 * size, 0);
    m.rotation.z = a;
    g.add(m);
  }
  const heart = new THREE.Mesh(new THREE.SphereGeometry(0.03 * size, 12, 8), heartMat);
  heart.position.z = 0.015 * size;
  g.add(heart);
  return g;
}

export function createCake(container: HTMLElement, opts: Options = {}): CakeController {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: !!opts.still, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, opts.still ? 2 : 1.75));
  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.02;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.domElement.setAttribute("aria-hidden", "true");
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.32;

  const camera = new THREE.PerspectiveCamera(26, 1, 0.1, 60);
  camera.position.set(0, 3.6, 11.5);
  const target = new THREE.Vector3(0, 1.55, 0);
  camera.lookAt(target);

  // Light: warm key from upper left, cool fill, soft contact shadow on an invisible floor.
  const key = new THREE.DirectionalLight(0xfff0dc, 3.1);
  key.position.set(-6, 6.5, 3.5);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.left = -5; key.shadow.camera.right = 7;
  key.shadow.camera.top = 6; key.shadow.camera.bottom = -4;
  key.shadow.camera.near = 1; key.shadow.camera.far = 20;
  key.shadow.radius = 6;
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.02;
  scene.add(key);
  scene.add(new THREE.HemisphereLight(0xe8f1f8, 0xe9cfae, 0.55));
  const rim = new THREE.DirectionalLight(0xdbe9f5, 1.1);
  rim.position.set(5, 3, -4);
  scene.add(rim);

  const floor = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), new THREE.ShadowMaterial({ opacity: 0.16, color: 0x3d1d10 }));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  const mats = {
    sponge: new THREE.MeshStandardMaterial({ color: COLORS.sponge, roughness: 0.92 }),
    filling: new THREE.MeshPhysicalMaterial({ color: COLORS.filling, roughness: 0.32, clearcoat: 0.6, clearcoatRoughness: 0.25 }),
    cream: new THREE.MeshPhysicalMaterial({ color: COLORS.buttercream, roughness: 0.66, sheen: 0.3, sheenColor: new THREE.Color(0xffffff), side: THREE.DoubleSide }),
    creamLayer: new THREE.MeshStandardMaterial({ color: COLORS.buttercream, roughness: 0.6 }),
    ganache: new THREE.MeshPhysicalMaterial({ color: COLORS.ganache, roughness: 0.28, clearcoat: 0.8, clearcoatRoughness: 0.15 }),
    berry: new THREE.MeshPhysicalMaterial({ color: COLORS.berry, roughness: 0.3, clearcoat: 0.7, clearcoatRoughness: 0.2 }),
    leaf: new THREE.MeshStandardMaterial({ color: COLORS.leaf, roughness: 0.6 }),
    blue: new THREE.MeshStandardMaterial({ color: COLORS.blueFlower, roughness: 0.55 }),
    pink: new THREE.MeshStandardMaterial({ color: COLORS.pinkFlower, roughness: 0.55 }),
    heart: new THREE.MeshStandardMaterial({ color: COLORS.flowerHeart, roughness: 0.5 }),
    bead: new THREE.MeshStandardMaterial({ color: COLORS.bead, roughness: 0.5 }),
    beadBlue: new THREE.MeshStandardMaterial({ color: COLORS.beadBlue, roughness: 0.5 }),
    stand: new THREE.MeshPhysicalMaterial({ color: COLORS.stand, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.08 }),
  };

  const root = new THREE.Group(); // rotates
  scene.add(root);

  // Cake stand
  const standPts = [
    [0.0001, 0], [0.62, 0], [0.64, 0.03], [0.5, 0.07], [0.2, 0.14], [0.14, 0.32], [0.14, 0.42],
    [0.3, 0.47], [1.95, 0.5], [2.02, 0.55], [2.0, 0.59], [0.0001, 0.6],
  ].map(([x, y]) => new THREE.Vector2(x, y));
  const stand = new THREE.Mesh(new THREE.LatheGeometry(standPts, 96), mats.stand);
  stand.castShadow = true;
  stand.receiveShadow = true;
  root.add(stand);
  const base = 0.6;

  type Tier = {
    group: THREE.Group; // whole tier (spreads vertically)
    inner: THREE.Group; // stacked sponge / filling discs
    layers: THREE.Mesh[];
    halves: THREE.Mesh[];
    halfDirs: THREE.Vector3[];
    lift: number;
    H: number;
    R: number;
  };
  const tiers: Tier[] = [];
  const spec = [
    { R: 1.5, H: 0.95, seed: 1, beads: mats.bead },
    { R: 1.08, H: 0.85, seed: 2, beads: mats.beadBlue },
    { R: 0.7, H: 0.75, seed: 3, beads: null },
  ];
  let y = base;
  spec.forEach((s, ti) => {
    const group = new THREE.Group();
    group.position.y = y;
    root.add(group);

    // Inner layers: sponge / filling / sponge / filling / sponge, with a thin cream coat on top.
    const inner = new THREE.Group();
    group.add(inner);
    const layers: THREE.Mesh[] = [];
    const r = s.R - 0.035;
    const fill = 0.07;
    const sponge = (s.H - 0.06 - fill * 2) / 3;
    const stack: [number, THREE.Material][] = [
      [sponge, mats.sponge], [fill, mats.filling], [sponge, mats.sponge], [fill, mats.filling], [sponge, mats.sponge], [0.05, mats.creamLayer],
    ];
    let ly = 0;
    for (const [h, m] of stack) {
      const geo = new THREE.CylinderGeometry(r, r, h, 72, 1);
      geo.translate(0, h / 2, 0);
      const mesh = new THREE.Mesh(geo, m);
      mesh.position.y = ly;
      mesh.userData.baseY = ly;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      inner.add(mesh);
      layers.push(mesh);
      ly += h;
    }

    // Buttercream shell in two halves so it can open like a cutaway.
    const halves: THREE.Mesh[] = [];
    const halfDirs = [new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, 0, -1)];
    [0, Math.PI].forEach((phi, hi) => {
      const m = new THREE.Mesh(shellHalf(s.R, s.H, phi, s.seed + hi), mats.cream);
      m.castShadow = true;
      m.receiveShadow = true;
      group.add(m);
      halves.push(m);
    });
    // Lathe places x = r·sin(phi), z = r·cos(phi): phi 0→π is the +X half, π→2π the −X half.
    // The cut runs front to back, so when the halves part you look straight at the layers.
    halfDirs[0].set(1, 0, 0);
    halfDirs[1].set(-1, 0, 0);

    // Piped beads round the base of the tier
    if (s.beads) {
      const count = Math.round(s.R * 34);
      const beads = new THREE.InstancedMesh(new THREE.SphereGeometry(0.055, 14, 10), s.beads, count);
      const m4 = new THREE.Matrix4();
      for (let i = 0; i < count; i++) {
        const a = (i / count) * Math.PI * 2;
        m4.compose(
          new THREE.Vector3(Math.cos(a) * (s.R + 0.03), 0.05, Math.sin(a) * (s.R + 0.03)),
          new THREE.Quaternion(),
          new THREE.Vector3(1, 0.85, 1),
        );
        beads.setMatrixAt(i, m4);
      }
      beads.castShadow = true;
      inner.add(beads);
    }

    tiers.push({ group, inner, layers, halves, halfDirs, lift: 0, H: s.H, R: s.R });
    y += s.H;
    void ti;
  });

  // Ganache cap + drip on the top tier, with strawberries on top.
  const top = tiers[2];
  const cap = new THREE.Group();
  top.group.add(cap);
  const capDisc = new THREE.Mesh(new THREE.CylinderGeometry(top.R + 0.012, top.R + 0.012, 0.04, 96), mats.ganache);
  capDisc.position.y = top.H + 0.005;
  cap.add(capDisc);
  const drip = new THREE.Mesh(dripSkirt(top.R, top.H + 0.02, 5), mats.ganache);
  drip.castShadow = true;
  cap.add(drip);
  const berryPlaces = [
    [0.0, 0.0, 0.0, 0],
    [0.32, 0.12, 0.6, 1],
    [-0.28, 0.2, -0.5, 2],
    [0.05, -0.33, 0.4, 3],
  ];
  for (const [bx, bz, tilt, i] of berryPlaces) {
    const b = strawberry(mats.berry, mats.leaf);
    b.position.set(bx, top.H + 0.03, bz);
    b.rotation.set(Math.PI + tilt * 0.6, i * 1.7, tilt);
    b.position.y += 0.24; // lathe tip points down after the flip; lift so the shoulder rests on the cap
    b.traverse((o) => ((o as THREE.Mesh).castShadow = true));
    cap.add(b);
  }

  // Sugar flowers cascading down the front-right of the middle and bottom tiers (ride on half 0).
  const flowerSpots = [
    { tier: 1, a: 0.35, y: 0.62, s: 1.15, m: mats.blue },
    { tier: 1, a: 0.6, y: 0.35, s: 0.9, m: mats.pink },
    { tier: 0, a: 0.5, y: 0.78, s: 1.25, m: mats.pink },
    { tier: 0, a: 0.78, y: 0.5, s: 1.0, m: mats.blue },
    { tier: 0, a: 0.62, y: 0.24, s: 0.75, m: mats.blue },
    { tier: 2, a: 0.25, y: 0.42, s: 0.8, m: mats.blue },
  ];
  for (const f of flowerSpots) {
    const t = tiers[f.tier];
    const fl = sugarFlower(f.m, mats.heart, f.s);
    // angle measured from +X toward +Z (front of the cake faces the camera on +Z)
    const a = f.a;
    fl.position.set(Math.cos(a) * (t.R + 0.02), f.y, Math.sin(a) * (t.R + 0.02));
    fl.lookAt(new THREE.Vector3(Math.cos(a) * 5, f.y, Math.sin(a) * 5).add(t.group.position));
    fl.traverse((o) => ((o as THREE.Mesh).castShadow = true));
    t.halves[0].add(fl);
  }

  // Label anchors (local to the meshes they describe)
  const anchors = [
    { id: "ganache", obj: capDisc, local: new THREE.Vector3(top.R * 0.9, 0.02, 0) },
    { id: "buttercream", obj: tiers[1].halves[1], local: new THREE.Vector3(-tiers[1].R, tiers[1].H * 0.55, 0) },
    { id: "filling", obj: tiers[0].layers[3], local: new THREE.Vector3(-tiers[0].R + 0.05, 0.035, 0) },
    { id: "sponge", obj: tiers[0].layers[0], local: new THREE.Vector3(-tiers[0].R + 0.05, 0.12, 0) },
  ];

  // ---- state ----
  let open = opts.open ?? 0;
  let angle = opts.angle ?? -0.5;
  let active = false;
  let labelCb: Parameters<CakeController["onLabels"]>[0] | null = null;
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  const timer = new THREE.Timer();
  timer.connect(document);

  const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const v3 = new THREE.Vector3();

  function apply() {
    const e = ease(Math.min(Math.max(open, 0), 1));
    // Turn the cut toward the camera as the cake opens, so you look straight into the layers.
    root.rotation.y = angle * (1 - e) + 0 * e + pointer.x * 0.12;
    root.rotation.x = pointer.y * 0.05;
    tiers.forEach((t, i) => {
      t.group.position.y = base + spec.slice(0, i).reduce((acc, s) => acc + s.H, 0) + e * 0.32 * i;
      t.layers.forEach((l, j) => (l.position.y = l.userData.baseY + e * 0.05 * j));
      t.halves.forEach((h, hi) => {
        h.position.copy(t.halfDirs[hi]).multiplyScalar(e * (0.3 + t.R * 0.25));
        h.position.y = e * 0.04;
        h.rotation.y = (hi === 0 ? -1 : 1) * e * 0.22;
      });
    });
    cap.position.y = e * 0.3;
    // Look at the middle of the stack as it grows
    target.y = 1.55 + e * 0.45;
    camera.position.set(0, 3.6 + e * 0.6, 11.5 + e * 2.6);
    camera.lookAt(target);
  }

  function emitLabels() {
    if (!labelCb) return;
    const w = container.clientWidth, h = container.clientHeight;
    const e = Math.min(Math.max(open, 0), 1);
    labelCb(
      anchors.map((a) => {
        a.obj.updateWorldMatrix(true, false);
        v3.copy(a.local).applyMatrix4(a.obj.matrixWorld).project(camera);
        return { id: a.id, x: (v3.x * 0.5 + 0.5) * w, y: (-v3.y * 0.5 + 0.5) * h, visible: e > 0.55 };
      }),
    );
  }

  function resize() {
    const w = container.clientWidth, h = container.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    camera.aspect = w / h;
    // keep the whole opened cake in frame on narrow stages
    camera.fov = w / h < 0.9 ? 34 : 26;
    camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(() => { resize(); if (!active) renderOnce(); });
  ro.observe(container);
  resize();

  function frame() {
    timer.update();
    const dt = Math.min(timer.getDelta(), 0.05);
    const e = Math.min(Math.max(open, 0), 1);
    angle += dt * 0.18 * (1 - e); // slow turn, stops while the layers are open
    pointer.x += (pointer.tx - pointer.x) * Math.min(dt * 4, 1);
    pointer.y += (pointer.ty - pointer.y) * Math.min(dt * 4, 1);
    apply();
    renderer.render(scene, camera);
    emitLabels();
  }

  function renderOnce() {
    apply();
    renderer.render(scene, camera);
    emitLabels();
  }

  const onPointer = (ev: PointerEvent) => {
    const r = container.getBoundingClientRect();
    pointer.tx = ((ev.clientX - r.left) / r.width - 0.5) * 2;
    pointer.ty = ((ev.clientY - r.top) / r.height - 0.5) * 2;
  };
  if (!opts.still) window.addEventListener("pointermove", onPointer, { passive: true });

  if (opts.still) {
    (window as unknown as { __scene: THREE.Scene }).__scene = scene;
    renderOnce();
  }

  return {
    setOpen(a) { open = a; if (!active) renderOnce(); },
    onLabels(cb) { labelCb = cb; emitLabels(); },
    setActive(a) {
      if (a === active || opts.still) return;
      active = a;
      renderer.setAnimationLoop(a ? frame : null);
    },
    renderOnce,
    dispose() {
      renderer.setAnimationLoop(null);
      ro.disconnect();
      window.removeEventListener("pointermove", onPointer);
      timer.dispose();
      scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) { m.geometry.dispose(); }
      });
      Object.values(mats).forEach((m) => m.dispose());
      pmrem.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
