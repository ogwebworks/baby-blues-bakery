// Hero scene: an original, procedurally built celebration cake.
// Style brief: a hometown bakery's everyday custom cake. An 8" round single tier in smooth white
// buttercream, a crescent of piped star-tip rosettes with drop flowers and leaves, a shell border
// at the base, a bead border on the top edge, gold sprinkles. Built in code, so there is no model
// file to download, and colours and decorations can later be driven by the configurator.
// Scrolling cuts a slice out of the cake to show the layers inside.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

export interface CakeController {
  /** 0 = whole cake, 1 = a slice pulled out to show the layers */
  setOpen(amount: number): void;
  onLabels(cb: (pts: { id: string; x: number; y: number; visible: boolean }[]) => void): void;
  setActive(active: boolean): void;
  renderOnce(): void;
  ready: Promise<void>;
  dispose(): void;
}

interface Options {
  still?: boolean;
  open?: number;
  angle?: number;
}

const TAU = Math.PI * 2;
// Cake proportions: 1 unit = the cake's diameter (an 8" cake about 4" tall)
const R = 0.5;
const H = 0.46;
const EDGE = 0.03; // rounded top edge
const SHELLS = 36;
const BEADS = 64;
const SLICE = TAU * (4 / SHELLS); // 40°: four whole shells on the slice

const palette = {
  buttercream: "#fbf6ec",
  pink: "#f0a0b4",
  blue: "#8cc4e4",
  yellow: "#f4d675",
  leaf: "#6fa04a",
  gold: "#d9b24a",
  board: "#ffffff",
  sponge: "#efd49a",
  crust: "#c9964f",
  jam: "#b8325a",
};

function rng(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const onCircle = (r: number, phi: number, y: number) => new THREE.Vector3(r * Math.sin(phi), y, r * Math.cos(phi));

// ---------- piping: sweep a star-tip cross-section along a path ----------
interface Sample { p: THREE.Vector3; r: number; twist: number }

function sweep(s: Sample[], ridges = 8, depth = 0.16, radial = 18): THREE.BufferGeometry {
  const n = s.length;
  const pos = new Float32Array(n * radial * 3);
  const up = new THREE.Vector3(0, 1, 0);
  const T = new THREE.Vector3(), N = new THREE.Vector3(), B = new THREE.Vector3(), prevT = new THREE.Vector3();
  const q = new THREE.Quaternion();
  for (let i = 0; i < n; i++) {
    const a = s[Math.max(i - 1, 0)].p, b = s[Math.min(i + 1, n - 1)].p;
    T.subVectors(b, a).normalize();
    if (i === 0) {
      N.copy(up).addScaledVector(T, -T.dot(up));
      if (N.lengthSq() < 1e-6) N.set(1, 0, 0).addScaledVector(T, -T.x);
      N.normalize();
    } else {
      q.setFromUnitVectors(prevT, T); // parallel transport: no sudden flips
      N.applyQuaternion(q).addScaledVector(T, -T.dot(N)).normalize();
    }
    B.crossVectors(T, N);
    prevT.copy(T);
    const { p, r, twist } = s[i];
    for (let j = 0; j < radial; j++) {
      const th = (j / radial) * TAU;
      const rr = r * (1 + depth * Math.cos(ridges * (th + twist)));
      const cx = Math.cos(th) * rr, cy = Math.sin(th) * rr;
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
      const c = a + radial, d = b + radial;
      idx.push(a, c, b, b, c, d);
    }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** Shell border around the base, from angle a to b */
function shellBorder(a: number, b: number, count: number, size: number) {
  const steps = count * 24, s: Sample[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps, f = i === steps ? 1 : (t * count) % 1;
    const shape = Math.pow(Math.sin(Math.PI * Math.pow(f, 0.45)), 0.7); // fat head, long tail
    const r = size * (0.28 + 0.72 * shape);
    s.push({ p: onCircle(R + r * 0.25, a + (b - a) * t, r * 0.78), r, twist: f * 0.9 });
  }
  return sweep(s, 7, 0.2);
}

/** Bead border along the top edge */
function beadBorder(a: number, b: number, count: number, size: number) {
  const steps = count * 14, s: Sample[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps, f = i === steps ? 1 : (t * count) % 1;
    const r = size * (0.18 + 0.82 * Math.pow(Math.sin(Math.PI * f), 0.6));
    s.push({ p: onCircle(R - EDGE * 0.55, a + (b - a) * t, H - EDGE * 0.25 + r * 0.45), r, twist: 0 });
  }
  return sweep(s, 6, 0.05, 14);
}

/** A star-tip rosette: a tight rising spiral, piped from the centre outward */
function rosette(cx: number, cz: number, size: number, start: number) {
  const steps = 150, turns = 1.75, s: Sample[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const ang = start + t * turns * TAU;
    const rho = size * (0.06 + 0.66 * Math.pow(t, 0.75));
    const ramp = Math.min(t / 0.06, 1), tail = 1 - Math.pow(Math.max((t - 0.8) / 0.2, 0), 1.6) * 0.92;
    const r = size * 0.4 * (0.35 + 0.65 * ramp) * tail;
    const y = H + r * 0.75 + (1 - t) * size * 0.32;
    s.push({ p: new THREE.Vector3(cx + Math.cos(ang) * rho, y, cz + Math.sin(ang) * rho), r, twist: t * 0.6 });
  }
  return sweep(s, 8, 0.26, 24);
}

function dropFlower() {
  const petals: THREE.BufferGeometry[] = [];
  for (let k = 0; k < 5; k++) {
    const g = new THREE.SphereGeometry(1, 14, 10);
    g.scale(0.46, 0.2, 0.3);
    g.translate(0.42, 0.12, 0);
    g.rotateZ(0.18);
    g.rotateY((k / 5) * TAU);
    petals.push(g);
  }
  const centre = new THREE.SphereGeometry(0.2, 12, 8);
  centre.translate(0, 0.24, 0);
  return { petals: mergeGeometries(petals), centre };
}

function leafGeometry() {
  const g = new THREE.SphereGeometry(1, 16, 8);
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const taper = 1 - Math.pow(Math.abs(x), 1.6) * 0.85; // pointed tip
    p.setZ(i, p.getZ(i) * 0.36 * taper);
    p.setY(i, p.getY(i) * 0.13 + (1 - x * x) * 0.06 - Math.abs(p.getZ(i)) * 0.25); // centre vein crease
  }
  g.translate(0.8, 0, 0);
  g.computeVertexNormals();
  return g;
}

// ---------- textures ----------
function canvasTexture(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, srgb = true) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  draw(c.getContext("2d")!);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/** Faint horizontal spatula marks, used as a bump map on the buttercream */
function spatulaBump() {
  const rand = rng(7);
  const t = canvasTexture(1024, 512, (g) => {
    g.fillStyle = "#808080";
    g.fillRect(0, 0, 1024, 512);
    g.filter = "blur(2px)";
    for (let i = 0; i < 170; i++) {
      const y = rand() * 512, x = rand() * 1024, w = 120 + rand() * 600;
      g.fillStyle = rand() > 0.5 ? `rgba(255,255,255,${0.05 + rand() * 0.12})` : `rgba(0,0,0,${0.05 + rand() * 0.12})`;
      g.fillRect(x, y, w, 1 + rand() * 3);
      g.fillRect(x - 1024, y, w, 1 + rand() * 3);
    }
  }, false);
  t.wrapS = THREE.RepeatWrapping;
  return t;
}

/** The inside of the cake: three vanilla layers, buttercream and strawberry filling, frosting skin */
function cutTexture() {
  const rand = rng(11);
  const S = 512;
  return canvasTexture(S, S, (g) => {
    const v = (y: number) => S - y * S; // canvas y from normalised height
    const skinSide = (0.028 / R) * S, skinTop = 0.032 / H;
    g.fillStyle = palette.sponge;
    g.fillRect(0, 0, S, S);
    for (let i = 0; i < 2600; i++) { // crumb
      const x = rand() * S, y = rand() * S, r = 0.6 + rand() * 1.8;
      g.fillStyle = rand() > 0.55 ? "rgba(170,120,50,0.28)" : "rgba(255,245,215,0.5)";
      g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill();
    }
    const fillings: [number, number][] = [[0.29, 0.39], [0.59, 0.69]];
    // a thin golden crust where each sponge layer meets the filling
    g.fillStyle = palette.crust;
    for (const [a, b] of fillings) {
      g.globalAlpha = 0.55;
      g.fillRect(0, v(a) - 3, S, 4);
      g.fillRect(0, v(b), S, 4);
    }
    g.globalAlpha = 1;
    for (const [a, b] of fillings) {
      g.fillStyle = palette.buttercream;
      g.fillRect(0, v(b), S, v(a) - v(b));
      const mid = (a + b) / 2;
      g.fillStyle = palette.jam;
      g.beginPath();
      g.moveTo(0, v(mid) - 6);
      for (let x = 0; x <= S; x += 16) g.lineTo(x, v(mid) - 9 + Math.sin(x * 0.05) * 2 + rand() * 2);
      for (let x = S; x >= 0; x -= 16) g.lineTo(x, v(mid) + 9 + Math.sin(x * 0.04) * 2 + rand() * 2);
      g.fill();
    }
    g.fillStyle = palette.buttercream; // frosting skin on the side and top
    g.fillRect(S - skinSide, 0, skinSide, S);
    g.fillRect(0, 0, S, skinTop * S);
    g.fillRect(0, S - 3, S, 3);
  });
}

function shadowTexture() {
  return canvasTexture(256, 256, (g) => {
    const grad = g.createRadialGradient(128, 128, 10, 128, 128, 128);
    grad.addColorStop(0, "rgba(46,28,19,0.38)");
    grad.addColorStop(0.5, "rgba(46,28,19,0.14)");
    grad.addColorStop(1, "rgba(46,28,19,0)");
    g.fillStyle = grad;
    g.fillRect(0, 0, 256, 256);
  });
}

// ---------- cake body ----------
function profile() {
  const pts: THREE.Vector2[] = [];
  for (let i = 0; i <= 14; i++) pts.push(new THREE.Vector2(R, (H - EDGE) * (i / 14)));
  for (let i = 1; i <= 10; i++) {
    const a = (i / 10) * (Math.PI / 2);
    pts.push(new THREE.Vector2(R - EDGE + Math.cos(a) * EDGE, H - EDGE + Math.sin(a) * EDGE));
  }
  for (let i = 1; i <= 14; i++) pts.push(new THREE.Vector2((R - EDGE) * (1 - i / 14), H));
  return pts;
}

function cutFace(phi: number, mat: THREE.Material) {
  const shape = new THREE.Shape([new THREE.Vector2(0, 0), ...profile()]);
  const g = new THREE.ShapeGeometry(shape, 8);
  const p = g.attributes.position as THREE.BufferAttribute, uv = g.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / R, p.getY(i) / H);
  const m = new THREE.Mesh(g, mat);
  m.rotation.y = phi - Math.PI / 2; // the shape's x axis points along angle phi
  return m;
}

function buildCake(anisotropy: number) {
  const rand = rng(3);
  const whole = new THREE.Group();
  const body = new THREE.Group();
  const slice = new THREE.Group();
  whole.add(body, slice);

  const bump = spatulaBump();
  bump.anisotropy = anisotropy;
  const frosting = new THREE.MeshPhysicalMaterial({
    color: palette.buttercream, roughness: 0.58, bumpMap: bump, bumpScale: 0.6,
    sheen: 0.5, sheenRoughness: 0.5, sheenColor: new THREE.Color("#ffffff"),
  });
  const piping = (c: string) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55 });
  const white = piping(palette.buttercream), pink = piping(palette.pink), blue = piping(palette.blue);
  const yellow = piping(palette.yellow), leafMat = piping(palette.leaf);
  const gold = new THREE.MeshStandardMaterial({ color: palette.gold, metalness: 0.85, roughness: 0.32 });
  const cutTex = cutTexture();
  cutTex.anisotropy = anisotropy;
  const inside = new THREE.MeshStandardMaterial({ map: cutTex, roughness: 0.85, side: THREE.DoubleSide });

  const add = (parent: THREE.Object3D, g: THREE.BufferGeometry, m: THREE.Material, cast = true) => {
    const mesh = new THREE.Mesh(g, m);
    mesh.castShadow = cast;
    mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  };

  // Frosted body, split into the cake and a 40° slice
  const prof = profile();
  add(body, new THREE.LatheGeometry(prof, 150, SLICE, TAU - SLICE), frosting, false);
  add(slice, new THREE.LatheGeometry(prof, 18, 0, SLICE), frosting, false);
  body.add(cutFace(SLICE, inside), cutFace(0, inside));
  slice.add(cutFace(0, inside), cutFace(SLICE, inside));

  // Borders, split at the same angles so they travel with the slice
  const shellsOnSlice = 4, beadsOnSlice = Math.round(BEADS * (SLICE / TAU));
  add(body, shellBorder(SLICE, TAU, SHELLS - shellsOnSlice, 0.034), white);
  add(slice, shellBorder(0, SLICE, shellsOnSlice, 0.034), white);
  add(body, beadBorder(SLICE, TAU, BEADS - beadsOnSlice, 0.017), blue);
  add(slice, beadBorder(0, SLICE, beadsOnSlice, 0.017), blue);

  // A crescent of rosettes at the front left, in view both before and after the slice comes out
  const centre = SLICE / 2 - 1.9;
  const roses: { x: number; z: number; s: number }[] = [];
  [-0.95, -0.47, 0, 0.47, 0.95].forEach((o, i) => {
    const x = 0.3 * Math.sin(centre + o), z = 0.3 * Math.cos(centre + o), s = 0.088;
    roses.push({ x, z, s });
    add(body, rosette(x, z, s, rand() * TAU), i % 2 ? blue : pink);
  });
  [-0.7, 0, 0.7].forEach((o, i) => {
    const x = 0.14 * Math.sin(centre + o), z = 0.14 * Math.cos(centre + o), s = 0.062;
    roses.push({ x, z, s });
    add(body, rosette(x, z, s, rand() * TAU), i === 1 ? yellow : white);
  });

  // Leaves tucked between the rosettes, pointing outward
  const leaf = leafGeometry();
  [-1.2, -0.71, -0.24, 0.24, 0.71, 1.2].forEach((o) => {
    const a = centre + o;
    for (const side of [-1, 1]) {
      const m = add(body, leaf, leafMat);
      m.scale.setScalar(0.042);
      m.position.copy(onCircle(0.34, a + side * 0.08, H + 0.02));
      m.rotation.set(0, a - Math.PI / 2 + side * 0.5, 0.25);
    }
  });

  // Drop flowers dotted around the crescent
  const flower = dropFlower();
  [[-1.18, 0.4], [-0.72, 0.22], [-0.24, 0.43], [0.24, 0.22], [0.72, 0.43], [1.18, 0.24], [-0.36, 0.06], [0.36, 0.06]].forEach(([o, r], i) => {
    const g = new THREE.Group();
    g.position.copy(onCircle(r, centre + o, H + 0.012));
    g.scale.setScalar(0.034);
    g.rotation.y = i * 1.3;
    add(g, flower.petals, white);
    add(g, flower.centre, yellow);
    body.add(g);
  });

  // Gold sprinkles on the open part of the top
  const sprinkleGeo = new THREE.CapsuleGeometry(0.0035, 0.011, 3, 6);
  const placements: { onSlice: boolean; m: THREE.Matrix4 }[] = [];
  const dummy = new THREE.Object3D();
  for (let tries = 0; placements.length < 170 && tries < 4000; tries++) {
    const r = Math.sqrt(rand()) * (R - 0.06), phi = rand() * TAU;
    const x = r * Math.sin(phi), z = r * Math.cos(phi);
    if (roses.some((p) => Math.hypot(p.x - x, p.z - z) < p.s * 1.25 + 0.02)) continue;
    dummy.position.set(x, H + 0.0035, z);
    dummy.rotation.set(Math.PI / 2, 0, rand() * TAU);
    dummy.updateMatrix();
    placements.push({ onSlice: phi < SLICE, m: dummy.matrix.clone() });
  }
  for (const [parent, onSlice] of [[body, false], [slice, true]] as const) {
    const list = placements.filter((p) => p.onSlice === onSlice);
    const inst = new THREE.InstancedMesh(sprinkleGeo, gold, list.length);
    list.forEach((p, i) => inst.setMatrixAt(i, p.m));
    inst.castShadow = true;
    parent.add(inst);
  }

  // Cake board
  const board = new THREE.Mesh(
    new THREE.CylinderGeometry(R + 0.13, R + 0.13, 0.024, 128),
    new THREE.MeshStandardMaterial({ color: palette.board, roughness: 0.38 }),
  );
  board.position.y = -0.012;
  board.receiveShadow = true;

  return { whole, slice, board };
}

export function createCake(container: HTMLElement, opts: Options = {}): CakeController {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: !!opts.still });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, opts.still ? 2 : 1.75));
  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.domElement.setAttribute("aria-hidden", "true");
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = env;
  scene.environmentIntensity = 0.55;
  pmrem.dispose();

  const key = new THREE.DirectionalLight("#fff1de", 2.4);
  key.position.set(-2.4, 2.6, 1.2);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = key.shadow.camera.bottom = -0.8;
  key.shadow.camera.right = key.shadow.camera.top = 0.8;
  key.shadow.camera.near = 1;
  key.shadow.camera.far = 7;
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.012;
  key.shadow.radius = 4;
  scene.add(key);
  const fill = new THREE.DirectionalLight("#dce9f5", 0.35);
  fill.position.set(2, 1, -1.5);
  scene.add(fill);

  const camera = new THREE.PerspectiveCamera(24, 1, 0.05, 50);
  const root = new THREE.Group();
  scene.add(root);

  const { whole, slice, board } = buildCake(renderer.capabilities.getMaxAnisotropy());
  root.add(whole, board);

  const shadow = new THREE.Mesh(
    new THREE.PlaneGeometry(1.9, 1.9),
    new THREE.MeshBasicMaterial({ map: shadowTexture(), transparent: true, depthWrite: false }),
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = -0.0245;
  root.add(shadow);

  // Camera: a three-quarter view from above, then closer and lower to look into the cut
  const wide = { pos: new THREE.Vector3(0, 1.5, 3.85), look: new THREE.Vector3(0, 0.16, 0) };
  const close = { pos: new THREE.Vector3(0.06, 1.22, 3.75), look: new THREE.Vector3(0.06, 0.17, 0) };
  const sliceMid = SLICE / 2;
  const viewAngle = 0.12; // where the slice ends up: just right of front, so both cut faces show

  let open = opts.open ?? 0;
  let angle = opts.angle ?? 0.6;
  let active = false;
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  const timer = new THREE.Timer();
  timer.connect(document);

  const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const tmpPos = new THREE.Vector3();
  const tmpLook = new THREE.Vector3();

  function apply() {
    const e = ease(Math.min(Math.max(open, 0), 1));
    // Turn the cake so the slice faces the viewer as it comes out, taking the short way round
    const target = viewAngle - sliceMid;
    let d = ((target - angle) % TAU + TAU) % TAU;
    if (d > Math.PI) d -= TAU;
    root.rotation.y = angle + d * e + pointer.x * 0.12;
    root.rotation.x = pointer.y * 0.025;
    const pivot = e * 0.42; // the slice turns a little so its cut face shows
    slice.rotation.y = pivot;
    const out = onCircle(0.25 * e, sliceMid + pivot, 0);
    slice.position.set(out.x, Math.sin(e * Math.PI) * 0.03, out.z);
    tmpPos.lerpVectors(wide.pos, close.pos, e);
    tmpLook.lerpVectors(wide.look, close.look, e);
    camera.position.copy(tmpPos);
    camera.lookAt(tmpLook);
  }

  function resize() {
    const w = container.clientWidth, h = container.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  function renderOnce() {
    apply();
    renderer.render(scene, camera);
  }

  function frame() {
    timer.update();
    const dt = Math.min(timer.getDelta(), 0.05);
    angle += dt * 0.14 * (1 - Math.min(open * 1.5, 1)); // a slow turn, like a cake on a turntable; stops while sliced
    pointer.x += (pointer.tx - pointer.x) * Math.min(dt * 3, 1);
    pointer.y += (pointer.ty - pointer.y) * Math.min(dt * 3, 1);
    renderOnce();
  }

  const ro = new ResizeObserver(() => { resize(); if (!active) renderOnce(); });
  ro.observe(container);
  resize();

  const onPointer = (ev: PointerEvent) => {
    const r = container.getBoundingClientRect();
    pointer.tx = Math.max(-1, Math.min(1, ((ev.clientX - r.left) / r.width - 0.5) * 2));
    pointer.ty = Math.max(-1, Math.min(1, ((ev.clientY - r.top) / r.height - 0.5) * 2));
  };
  if (!opts.still) window.addEventListener("pointermove", onPointer, { passive: true });

  renderOnce();

  return {
    ready: Promise.resolve(),
    setOpen(a) { open = a; if (!active) renderOnce(); },
    onLabels() { /* no labels */ },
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
      const seen = new Set<unknown>();
      scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        const mat = m.material as THREE.MeshStandardMaterial;
        for (const res of [m.geometry, mat, mat.map, mat.bumpMap]) {
          if (res && !seen.has(res)) { seen.add(res); (res as { dispose(): void }).dispose(); }
        }
      });
      env.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
