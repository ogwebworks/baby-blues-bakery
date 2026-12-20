// The shop interior: an original small-town bakery room, built procedurally at real scale.
// Light-blue walls, a black-and-white checker floor, a glass-door fridge, a big glass display
// cabinet holding two dozen cakes, wall art, a clock, a cupcake stand, wall shelving with boxes
// and bread, and a counter where the design is shown.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { rng, mat, glass, plastic, steel, mesh, canvasTex, chalkSign, labelMesh, fonts } from "./kit";
import * as P from "./products";

export const ROOM = { w: 7, back: -3.2, front: 3.6 };
export const FRIDGE = { x: -2.05, z: -2.85, w: 0.84, d: 0.66, h: 2.02, shelves: [0.42, 0.82, 1.22, 1.62] };
// The main display cabinet: big enough for a wall of cakes (floor + two wire shelves, ~7 across).
export const DELI = { x: 0.3, z: -2.75, w: 2.7, d: 0.85, h: 1.3, floor: 0.33, shelves: [0.66, 1.0] };
export const COUNTER = { x: 2.55, z: -2.6, w: 1.1, d: 0.7, h: 0.92 };
export const STAND_Y = COUNTER.h + 0.11; // top of the turntable where the design sits

function floorTex() {
  const t = canvasTex(256, 256, (g) => {
    g.fillStyle = "#f2f0ea"; g.fillRect(0, 0, 256, 256);
    g.fillStyle = "#1b1b1d"; g.fillRect(0, 0, 128, 128); g.fillRect(128, 128, 128, 128);
    g.strokeStyle = "rgba(120,120,120,0.35)"; g.lineWidth = 2; g.strokeRect(0, 0, 256, 256); g.beginPath(); g.moveTo(128, 0); g.lineTo(128, 256); g.moveTo(0, 128); g.lineTo(256, 128); g.stroke();
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(ROOM.w / 0.6, (ROOM.front - ROOM.back) / 0.6);
  return t;
}

function wallTex() {
  // painted board-and-batten wainscot below, flat paint above
  const t = canvasTex(512, 512, (g) => {
    g.fillStyle = "#a8d2e2"; g.fillRect(0, 0, 512, 512);
    const r = rng(4);
    for (let i = 0; i < 600; i++) { g.fillStyle = `rgba(255,255,255,${r() * 0.04})`; g.fillRect(r() * 512, r() * 512, 2 + r() * 6, 2 + r() * 6); }
  });
  return t;
}

function menuBoard() {
  // A large wall chalkboard with categories only: no prices, no claims
  const W = 1400, H = 820;
  const tex = canvasTex(W, H, (g) => {
    g.fillStyle = "#23292a"; g.fillRect(0, 0, W, H);
    const r = rng(9);
    for (let i = 0; i < 200; i++) { g.fillStyle = `rgba(255,255,255,${r() * 0.04})`; g.fillRect(r() * W, r() * H, 80 + r() * 200, 2 + r() * 4); }
    g.fillStyle = "#f4f1ea"; g.textAlign = "center";
    g.font = `700 120px ${fonts.hand}`; g.fillText("Made to order", W / 2, 150);
    g.strokeStyle = "#f4f1ea"; g.lineWidth = 3; g.beginPath(); g.moveTo(420, 190); g.lineTo(980, 190); g.stroke();
    g.font = `700 82px ${fonts.hand}`;
    const items = [["Birthday cakes", "Cupcakes"], ["Wedding tiers", "Cheesecakes"], ["Sheet cakes", "Cookies"], ["Smash cakes", "Pastries"]];
    items.forEach(([a, b], i) => {
      g.fillStyle = ["#f6c1cf", "#f4f1ea", "#bfe3f0", "#f7e3a0"][i];
      g.fillText(a, W * 0.29, 320 + i * 120); g.fillText(b, W * 0.71, 320 + i * 120);
    });
  });
  const g = new THREE.Group();
  const frame = mesh(new THREE.BoxGeometry(1.48, 0.9, 0.04), mat("#6b4a2f", 0.7), false);
  const face = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.82), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95 }));
  face.position.z = 0.021;
  g.add(frame, face);
  return g;
}

/** A small printed menu card standing on the main cabinet: shapes and sizes only, no prices */
function printedMenu(w = 0.46, h = 0.3) {
  const W = 560, H = Math.round((560 * h) / w);
  const tex = canvasTex(W, H, (c) => {
    c.fillStyle = "#fbf8f0"; c.fillRect(0, 0, W, H);
    c.strokeStyle = "#c9a35a"; c.lineWidth = 6; c.strokeRect(10, 10, W - 20, H - 20);
    c.fillStyle = "#3d261a"; c.textAlign = "center";
    c.font = `700 52px ${fonts.serif}`; c.fillText("Today’s Cakes", W / 2, 62);
    c.strokeStyle = "#b02e57"; c.lineWidth = 2; c.beginPath(); c.moveTo(W * 0.26, 86); c.lineTo(W * 0.74, 86); c.stroke();
    c.font = `600 28px ${fonts.label}`; c.fillStyle = "#5a3a28";
    const lines = ["Round · Square · Heart · Sheet", "6″ · 8″ · 10″, single tier or stacked", "Ask about flavors, fillings & colors"];
    lines.forEach((l, i) => c.fillText(l, W / 2, 132 + i * 42));
  });
  const g = new THREE.Group();
  const frame = mesh(new THREE.BoxGeometry(w, h, 0.022), mat("#6b4a2f", 0.6), false);
  const face = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.03, h - 0.03), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.85 }));
  face.position.z = 0.012;
  const foot = mesh(new THREE.BoxGeometry(w * 0.55, 0.016, 0.1), mat("#efe6d6", 0.7));
  foot.position.set(0, -h / 2 - 0.008, 0.045);
  g.add(frame, face, foot);
  g.rotation.x = -0.1;
  g.position.y = h / 2 + 0.01;
  return g;
}

/** Original, text-free abstract wall art: soft colour fields in a simple wood frame and mat */
function painting(w: number, h: number, seed: number, palette: string[]) {
  const W = 480, H = Math.round((480 * h) / w);
  const tex = canvasTex(W, H, (c) => {
    c.fillStyle = "#faf6ee"; c.fillRect(0, 0, W, H);
    const r = rng(seed);
    for (let i = 0; i < 5; i++) {
      c.globalAlpha = 0.5 + r() * 0.35;
      c.fillStyle = palette[i % palette.length];
      const cx = r() * W, cy = r() * H, rr = (0.16 + r() * 0.22) * W;
      c.beginPath(); c.ellipse(cx, cy, rr, rr * (0.55 + r() * 0.6), r() * Math.PI, 0, Math.PI * 2); c.fill();
    }
    c.globalAlpha = 1;
    c.strokeStyle = "rgba(60,40,25,0.14)"; c.lineWidth = 2;
    for (let i = 0; i < 8; i++) { c.beginPath(); c.moveTo(r() * W, r() * H); c.lineTo(r() * W, r() * H); c.stroke(); }
  });
  const g = new THREE.Group();
  const frame = mesh(new THREE.BoxGeometry(w, h, 0.03), mat("#6b4a2f", 0.55), false);
  const matBoard = mesh(new THREE.BoxGeometry(w * 0.92, h * 0.9, 0.006), mat("#fbfaf6", 0.85), false);
  matBoard.position.z = 0.012;
  const face = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.82, h * 0.8), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.92 }));
  face.position.z = 0.016;
  g.add(frame, matBoard, face);
  return g;
}

function wallClock(r = 0.16) {
  const g = new THREE.Group();
  const black = mat("#2a2a2c", 0.4);
  const rim = mesh(new THREE.CylinderGeometry(r, r, 0.022, 48).rotateX(Math.PI / 2), black);
  const face = mesh(new THREE.CylinderGeometry(r - 0.016, r - 0.016, 0.024, 48).rotateX(Math.PI / 2), mat("#fbfaf6", 0.6));
  const ticks: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    const t = new THREE.BoxGeometry(i % 3 === 0 ? 0.014 : 0.008, i % 3 === 0 ? 0.026 : 0.016, 0.004);
    t.translate(Math.sin(a) * (r - 0.03), Math.cos(a) * (r - 0.03), 0.014);
    ticks.push(t);
  }
  const hour = mesh(new THREE.BoxGeometry(0.01, r * 0.46, 0.006), black, false); hour.position.set(0, r * 0.2, 0.015); hour.rotation.z = -0.85;
  const minute = mesh(new THREE.BoxGeometry(0.007, r * 0.7, 0.005), black, false); minute.position.set(0, r * 0.3, 0.017); minute.rotation.z = 0.35;
  g.add(rim, face, mesh(mergeGeometries(ticks), black, false), hour, minute);
  return g;
}

function potPlant() {
  const g = new THREE.Group();
  const pot = mesh(new THREE.CylinderGeometry(0.14, 0.1, 0.22, 24), mat("#b5633a", 0.75));
  pot.position.y = 0.11;
  const soil = mesh(new THREE.CylinderGeometry(0.125, 0.125, 0.01, 24), mat("#2a1d14", 0.9));
  soil.position.y = 0.221;
  g.add(pot, soil);
  const r = rng(13);
  const leafMat = mat("#2f7a3a", 0.65);
  for (let i = 0; i < 9; i++) {
    const h = 0.3 + r() * 0.35;
    const leaf = mesh(new THREE.ConeGeometry(0.05 + r() * 0.03, h, 8), leafMat);
    const a = (i / 9) * Math.PI * 2;
    leaf.position.set(Math.cos(a) * 0.05, 0.23 + (h / 2) * 0.7, Math.sin(a) * 0.05);
    leaf.rotation.set((r() - 0.5) * 0.5, a, 0.35 + r() * 0.25);
    g.add(leaf);
  }
  return g;
}

/** A tiered cupcake stand: a freestanding display piece in the open floor, near the cases */
function cupcakeTower(x: number, z: number) {
  const g = new THREE.Group();
  const white = mat("#ffffff", 0.2);
  const base = mesh(new THREE.CylinderGeometry(0.12, 0.14, 0.02, 48), white); base.position.y = 0.01;
  const pole = mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.82, 16), white); pole.position.y = 0.42;
  g.add(base, pole);
  const tiers = [{ r: 0.24, y: 0.1, n: 8 }, { r: 0.185, y: 0.38, n: 6 }, { r: 0.13, y: 0.64, n: 4 }];
  const styles: [string, P.CupcakeOpts["style"], P.CupcakeOpts["topping"]][] = [
    ["#f4b6c4", "swirl", "berry"], ["#fbf6ec", "rose", "sprinkles"], ["#f3e0b0", "dollop", "pecans"], ["#9fd3c7", "swirl", "pearls"],
  ];
  let n = 0;
  tiers.forEach((t) => {
    const plate = mesh(new THREE.CylinderGeometry(t.r, t.r, 0.016, 64), white); plate.position.y = t.y; g.add(plate);
    for (let i = 0; i < t.n; i++) {
      const a = (i / t.n) * Math.PI * 2 + t.y;
      const [fr, style, top] = styles[n % styles.length]; n++;
      const c = P.buildCupcake({ ...P.defaultCupcakes, frosting: fr, style, topping: top }, n);
      c.position.set(Math.cos(a) * t.r * 0.72, t.y + 0.009, Math.sin(a) * t.r * 0.72);
      c.rotation.y = -a;
      g.add(c);
    }
  });
  g.position.set(x, 0, z);
  return g;
}

function wireShelf(w: number, d: number) {
  const g = new THREE.Group();
  const wire = mat("#f4f4f2", 0.4, 0.2);
  const rods: THREE.BufferGeometry[] = [];
  for (let i = 0; i <= Math.round(w / 0.025); i++) {
    const c = new THREE.CylinderGeometry(0.0022, 0.0022, d, 5); c.rotateX(Math.PI / 2); c.translate(-w / 2 + i * 0.025, 0, 0); rods.push(c);
  }
  for (const z of [-d / 2, 0, d / 2]) { const c = new THREE.CylinderGeometry(0.004, 0.004, w, 6); c.rotateZ(Math.PI / 2); c.translate(0, -0.004, z); rods.push(c); }
  g.add(mesh(mergeGeometries(rods), wire, false));
  return g;
}

function place(o: THREE.Object3D, x: number, y: number, z: number, ry = 0) {
  o.position.set(x, y, z); o.rotation.y = ry; return o;
}

// ------------------------------------------------------------------ fridge
function fridge() {
  const F = FRIDGE, g = new THREE.Group();
  const black = mat("#151517", 0.45, 0.3), white = mat("#f3f3f1", 0.5);
  const t = 0.04;
  // cabinet shell
  for (const [w, h, d, x, y, z] of [
    [F.w, t, F.d, 0, F.h - t / 2, 0], [F.w, 0.12, F.d, 0, 0.06, 0],
    [t, F.h, F.d, -F.w / 2 + t / 2, F.h / 2, 0], [t, F.h, F.d, F.w / 2 - t / 2, F.h / 2, 0],
  ] as const) g.add(place(mesh(new THREE.BoxGeometry(w, h, d), black, false), x, y, z));
  const backPanel = mesh(new THREE.PlaneGeometry(F.w - 2 * t, F.h - 0.16), white, false);
  backPanel.position.set(0, F.h / 2 + 0.02, -F.d / 2 + 0.01); g.add(backPanel);
  for (const x of [-1, 1]) { const side = mesh(new THREE.PlaneGeometry(F.d - 0.02, F.h - 0.16), white, false); side.rotation.y = -x * Math.PI / 2; side.position.set(x * (F.w / 2 - t - 0.001), F.h / 2 + 0.02, 0); g.add(side); }
  // header with an interior light strip
  const header = mesh(new THREE.BoxGeometry(F.w, 0.16, 0.04), black, false); header.position.set(0, F.h - 0.08, F.d / 2 + 0.005); g.add(header);
  const strip = new THREE.Mesh(new THREE.BoxGeometry(F.w - 0.12, 0.012, 0.02), new THREE.MeshBasicMaterial({ color: "#fffbf0" }));
  strip.position.set(0, F.h - 0.175, F.d / 2 - 0.06); g.add(strip);
  // shelves
  for (const y of F.shelves) g.add(place(wireShelf(F.w - 2 * t - 0.01, F.d - 0.08), 0, y, 0));
  // glass door: frame plus glass, slightly open on its hinge so it reads as a door
  const door = new THREE.Group();
  const dw = F.w - 0.02, dh = F.h - 0.18;
  for (const [w, h, x, y] of [[dw, 0.05, 0, dh - 0.025], [dw, 0.05, 0, 0.025], [0.05, dh, -dw / 2 + 0.025, dh / 2], [0.05, dh, dw / 2 - 0.025, dh / 2]] as const)
    door.add(place(mesh(new THREE.BoxGeometry(w, h, 0.035), black, false), x, y, 0));
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(dw - 0.1, dh - 0.1), glass());
  pane.position.set(0, dh / 2, 0); pane.renderOrder = 2; door.add(pane);
  const handle = mesh(new THREE.BoxGeometry(0.018, 0.5, 0.03), steel(), false); handle.position.set(dw / 2 - 0.07, dh * 0.55, 0.04); door.add(handle);
  // hinge on the left: pivot group
  const hinge = new THREE.Group(); hinge.position.set(-dw / 2, 0.13, F.d / 2 + 0.02);
  door.position.x = dw / 2; hinge.add(door); hinge.rotation.y = -0.12; g.add(hinge);

  // stock
  const S = F.shelves;
  const pies: [P.PieOpts["topping"], P.PieOpts["kind"], string, boolean][] = [
    ["cherry", "cheesecake", "Cherry Cheesecake", false], ["pb-drizzle", "cream", "Peanut Butter Pie", true],
    ["coconut", "cream", "Coconut Cream Pie", true], ["lime", "cream", "Key Lime Pie", false],
    ["strawberry", "cheesecake", "Strawberry Cheesecake", false], ["cookies", "cream", "Cookies & Cream Pie", true],
  ];
  // top two shelves: pies in clamshells, two stacked side by side
  [S[3], S[2]].forEach((y, row) => {
    for (let k = 0; k < 3; k++) {
      const [top, kind, label, whipped] = pies[row * 3 + k];
      const p = P.buildPie({ kind, topping: top, crust: top === "cookies" ? "chocolate" : "graham", whipped, lid: true, label });
      p.scale.setScalar(0.94);
      g.add(place(p, (k - 1) * 0.25, y + 0.006, -0.03 + (k % 2) * 0.05, (k - 1) * 0.08));
    }
  });
  // third shelf: cup desserts
  const cups: [string[], string, string][] = [
    [["#c79158", "#f3e3a0", "#f6efdf", "#e8c98a"], "Banana Pudding", "#c98b4b"],
    [["#2c1d17", "#f6efdf", "#2c1d17", "#f6efdf"], "Cookies & Cream", "#2a1209"],
    [["#c79158", "#e8a0ae", "#f6efdf", "#e05468"], "Strawberry Shortcake", "#c42d4d"],
    [["#4a2b1d", "#c9894a", "#f6efdf", "#8a5a33"], "Peanut Butter Cup", "#2a1209"],
  ];
  for (let k = 0; k < 4; k++) {
    const [layers, label, dr] = cups[k];
    g.add(place(P.buildCup(layers, label, dr), -0.27 + k * 0.18, S[1] + 0.004, 0.06, 0));
  }
  // bottom shelf: pound cakes in clamshells
  g.add(place(P.poundCake("#fbf6ec", "Lemon Pound Cake"), -0.17, S[0] + 0.004, 0.05, 0.05));
  g.add(place(P.poundCake("#f5e9d0", "Cream Cheese Pound Cake"), 0.17, S[0] + 0.004, 0.0, -0.04));
  g.add(place(P.poundCake("#3a2115", "Chocolate Pound Cake"), 0.0, S[0] + 0.004, -0.18, 0));

  g.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.castShadow = false; });
  // soft fill light inside
  const fill = new THREE.PointLight("#fff6e6", 0.9, 1.8, 1.6);
  fill.position.set(0, F.h - 0.3, 0.1); g.add(fill);

  g.position.set(F.x, 0, F.z);
  return g;
}

// ---------------------------------------------------------- the main cabinet: ~21 cakes you can click
type CakePartial = Partial<P.CakeOpts>;
/** Hand-picked catalog of display cakes: varied shapes, colours, borders and toppers */
const CAKE_CATALOG: [CakePartial, string][] = [
  [{ shape: "round", frosting: "#fbf6ec", accent: "#e87a9a", accent2: "#f4d675", border: "shell", decor: "crescent" }, "White cake, pink & yellow rosette spray"],
  [{ shape: "round", frosting: "#4a2b1d", accent: "#c98b4b", border: "rosette", decor: "none", finish: "rustic" }, "Rustic chocolate cake, caramel rosette border"],
  [{ shape: "round", frosting: "#3aa6b9", accent: "#f4d675", accent2: "#ffffff", border: "bead", decor: "sprinkles" }, "Teal cake with sprinkles"],
  [{ shape: "heart", frosting: "#fbf6ec", accent: "#c8102e", accent2: "#2f7a3a", border: "shell", decor: "berries" }, "Heart cake with chocolate-dipped strawberries"],
  [{ shape: "round", frosting: "#1f2a4d", accent: "#e8c45a", border: "bead", decor: "stars" }, "Navy cake with gold moon & stars"],
  [{ shape: "round", frosting: "#f6d6de", accent: "#e87a9a", accent2: "#ffffff", border: "shell", decor: "flowers" }, "Blush pink cake with white drop flowers"],
  [{ shape: "square", frosting: "#9fd3c7", accent: "#2f7a3a", border: "bead", decor: "dots" }, "Mint cake with green polka dots"],
  [{ shape: "round", frosting: "#fbf6ec", accent: "#c8102e", border: "rosette", decor: "none" }, "White cake, red rosette border"],
  [{ shape: "round", frosting: "#f4d675", accent: "#4a2b1d", border: "shell", decor: "none" }, "Butter-yellow cake, chocolate shell border"],
  [{ shape: "round", frosting: "#8fb8d2", accent: "#2f5b78", accent2: "#ffffff", border: "bead", decor: "crescent" }, "Sky-blue cake, white & blue rosette spray"],
  [{ shape: "round", frosting: "#b9a2d8", accent: "#ffffff", accent2: "#e87a9a", border: "shell", decor: "flowers" }, "Lavender cake, pink & white flowers"],
  [{ shape: "heart", frosting: "#f6d6de", accent: "#e87a9a", border: "shell", decor: "berries" }, "Blush heart cake with strawberries"],
  [{ shape: "round", frosting: "#fbf6ec", accent: "#3aa6b9", accent2: "#f4d675", border: "bead", decor: "sprinkles" }, "White cake, teal & yellow sprinkles"],
  [{ shape: "square", frosting: "#4a2b1d", accent: "#2a160c", border: "rosette", decor: "none", finish: "rustic" }, "Double chocolate rosette cake"],
  [{ shape: "round", frosting: "#fbf6ec", accent: "#c8102e", accent2: "#2f7a3a", border: "shell", decor: "none" }, "White cake, red & green shell border"],
  [{ shape: "round", frosting: "#fbf6ec", accent: "#b9a2d8", accent2: "#ffffff", border: "bead", decor: "crescent" }, "White cake, lavender rosette spray"],
  [{ shape: "round", frosting: "#3aa6b9", accent: "#ffffff", accent2: "#f4d675", border: "shell", decor: "flowers" }, "Teal cake, white & yellow flowers"],
  [{ shape: "heart", frosting: "#fbf6ec", accent: "#e87a9a", accent2: "#ffffff", border: "shell", decor: "crescent" }, "White heart cake, pink rosette spray"],
  [{ shape: "round", frosting: "#9fd3c7", accent: "#ffffff", border: "bead", decor: "none" }, "Mint cake, white bead border"],
  [{ shape: "round", frosting: "#1f2a4d", accent: "#ffffff", accent2: "#e8c45a", border: "shell", decor: "crescent" }, "Navy cake, white & gold rosette spray"],
  [{ shape: "round", frosting: "#f6d6de", accent: "#4a2b1d", border: "rosette", decor: "none" }, "Blush cake, chocolate rosette border"],
];

function deliCase() {
  const D = DELI, g = new THREE.Group();
  const black = mat("#141416", 0.5, 0.25);
  // base cabinet
  const base = mesh(new RoundedBoxGeometry(D.w, 0.32, D.d, 2, 0.01), black); base.position.y = 0.16; g.add(base);
  // back and ends
  g.add(place(mesh(new THREE.BoxGeometry(D.w, D.h - 0.32, D.d), black, false), 0, (D.h + 0.32) / 2, -D.d / 2 + 0.02));
  for (const x of [-1, 1]) g.add(place(mesh(new THREE.BoxGeometry(0.04, D.h - 0.32, D.d), black, false), x * (D.w / 2 - 0.02), (D.h + 0.32) / 2, 0));
  // warm interior floor
  const floor = mesh(new THREE.BoxGeometry(D.w - 0.08, 0.01, D.d - 0.06), mat("#e9e1d3", 0.6)); floor.position.y = 0.325; g.add(floor);
  // stainless top
  const top = mesh(new THREE.BoxGeometry(D.w + 0.04, 0.03, D.d + 0.06), steel()); top.position.y = D.h + 0.015; g.add(top);
  // angled front glass, tall enough to show all three levels
  const paneH = D.h - 0.32;
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(D.w - 0.08, paneH), glass());
  pane.position.set(0, 0.3 + paneH / 2, D.d / 2 - 0.08); pane.rotation.x = -0.2; pane.renderOrder = 2; g.add(pane);
  // warm light strip
  const strip = new THREE.Mesh(new THREE.BoxGeometry(D.w - 0.12, 0.01, 0.02), new THREE.MeshBasicMaterial({ color: "#ffe9c2" }));
  strip.position.set(0, D.h - 0.02, -0.1); g.add(strip);
  const warm = new THREE.PointLight("#ffd9a0", 1.4, 2.6, 1.6); warm.position.set(0, D.h - 0.12, 0); g.add(warm);
  const warm2 = new THREE.PointLight("#ffd9a0", 1.1, 2.2, 1.6); warm2.position.set(-D.w * 0.3, D.h - 0.2, 0.15); g.add(warm2);
  const warm3 = new THREE.PointLight("#ffd9a0", 1.1, 2.2, 1.6); warm3.position.set(D.w * 0.3, D.h - 0.2, 0.15); g.add(warm3);
  // two wire shelves, splitting the case into three levels of cakes
  D.shelves.forEach((y) => g.add(place(wireShelf(D.w - 0.1, D.d * 0.55), 0, y, -0.12)));

  // ~21 catalog cakes across the floor and two shelves, each one clickable
  const levels = [D.floor, ...D.shelves];
  const cols = 7, spacing = (D.w - 0.5) / (cols - 1);
  let idx = 0;
  levels.forEach((y, li) => {
    for (let j = 0; j < cols; j++) {
      const [opts, label] = CAKE_CATALOG[idx % CAKE_CATALOG.length];
      const cake = P.buildCake({ ...P.defaultCake, size: 6, slice: false, message: "", candles: 0, ...opts } as P.CakeOpts);
      const rr = rng(900 + idx * 7);
      const x = (j - (cols - 1) / 2) * spacing;
      const z = (li % 2 ? 1 : -1) * 0.012 + (rr() - 0.5) * 0.03;
      const ry = (rr() - 0.5) * 0.5;
      // tag the cake's own root only: a raycast hit on any of its meshes walks up .parent to find this
      cake.userData.caseItem = { label };
      g.add(place(cake, x, y + 0.004, z, ry));
      idx++;
    }
  });

  // --- the top of the cabinet: a printed menu, cookies & pastries case, chalk sign, cannoli tray
  const half = (D.w + 0.04) / 2;
  const menu = printedMenu(0.46, 0.3);
  menu.position.set(-half + 0.32, D.h + 0.015, -0.1);
  g.add(menu);

  const acr = new THREE.Group();
  const aw = 0.72, ad = 0.42;
  const clear = plastic();
  for (let s = 0; s < 3; s++) {
    const y = 0.02 + s * 0.13, z = 0.12 - s * 0.12;
    acr.add(place(mesh(new THREE.BoxGeometry(aw, 0.006, 0.15), clear, false), 0, y, z));
  }
  for (const x of [-1, 1]) acr.add(place(mesh(new THREE.BoxGeometry(0.006, 0.42, ad), clear, false), x * aw / 2, 0.21, 0));
  acr.add(place(mesh(new THREE.BoxGeometry(aw, 0.42, 0.006), clear, false), 0, 0.21, -ad / 2));
  const front = mesh(new THREE.BoxGeometry(aw, 0.3, 0.006), clear, false); front.position.set(0, 0.16, ad / 2); front.rotation.x = -0.4; acr.add(front);
  const kinds: P.CookieKind[] = ["chocolate-chip", "peanut-butter", "snickerdoodle", "oatmeal", "thumbprint", "sugar"];
  for (let s = 0; s < 3; s++) {
    const y = 0.024 + s * 0.13, z = 0.12 - s * 0.12;
    const paper = mesh(new THREE.PlaneGeometry(aw - 0.04, 0.13), mat("#f6f1e6", 0.9), false); paper.rotation.x = -Math.PI / 2; paper.position.set(0, y + 0.001, z); acr.add(paper);
    for (let i = 0; i < 7; i++) {
      if (s === 2) {
        const pk: P.PastryKind[] = ["cinnamon-roll", "cherry-turnover", "cream-puff", "cinnamon-roll", "blueberry-turnover", "cream-puff", "cinnamon-roll"];
        const it = P.pastry(pk[i], i + 30); it.scale.setScalar(0.85);
        acr.add(place(it, -0.3 + i * 0.1, y + 0.002, z, i));
      } else {
        const c = P.cookie(kinds[(i + s * 2) % kinds.length], i + s * 9);
        c.rotation.x = -0.25;
        acr.add(place(c, -0.3 + i * 0.1, y + 0.012, z, 0));
        c.rotation.x = -0.25;
      }
    }
  }
  acr.position.set(-0.1, D.h + 0.03, -0.05);
  g.add(acr);

  // chalk sign on a wooden stand, and a tray of cannoli and eclairs
  g.add(place(chalkSign("Cinnamon Rolls", 0.14, 0.09), 0.65, D.h + 0.03, 0.22, -0.15));
  const tray = P.sheetPan(0.34, 0.24, "Cannoli & Eclairs");
  for (let i = 0; i < 6; i++) {
    const it = i % 2 ? P.eclair(i) : P.cannoli(i);
    it.position.set(((i % 3) - 1) * 0.1, 0.003, (Math.floor(i / 3) - 0.5) * 0.1); it.rotation.y = 0.15;
    it.scale.setScalar(0.85);
    tray.add(it);
  }
  g.add(place(tray, 1.0, D.h + 0.03, 0.05, -0.08));

  g.traverse((o) => { if ((o as THREE.Mesh).isMesh && o.position.y < D.h) o.castShadow = false; });
  g.position.set(D.x, 0, D.z);
  return g;
}

// ------------------------------------------------------------------ design counter
function counter() {
  const C = COUNTER, g = new THREE.Group();
  const body = mesh(new RoundedBoxGeometry(C.w, C.h - 0.04, C.d, 2, 0.01), mat("#f4efe6", 0.55)); body.position.y = (C.h - 0.04) / 2; g.add(body);
  // vertical batten panelling on the front
  for (let i = 0; i < 9; i++) g.add(place(mesh(new THREE.BoxGeometry(0.03, C.h - 0.12, 0.012), mat("#ece5d9", 0.55), false), -C.w / 2 + 0.07 + i * ((C.w - 0.14) / 8), (C.h - 0.04) / 2, C.d / 2 + 0.006));
  const top = mesh(new RoundedBoxGeometry(C.w + 0.06, 0.04, C.d + 0.06, 2, 0.01), mat("#b98a5e", 0.45)); top.position.y = C.h - 0.02; g.add(top);
  // turntable stand
  const stand = new THREE.Group();
  const foot = mesh(new THREE.CylinderGeometry(0.07, 0.09, 0.02, 48), mat("#ffffff", 0.2)); foot.position.y = 0.01;
  const stem = mesh(new THREE.CylinderGeometry(0.03, 0.04, 0.07, 32), mat("#ffffff", 0.2)); stem.position.y = 0.055;
  const plate = mesh(new THREE.CylinderGeometry(0.19, 0.185, 0.02, 64), mat("#ffffff", 0.2)); plate.position.y = 0.1;
  stand.add(foot, stem, plate);
  stand.position.y = C.h; g.add(stand);
  // a small stack of flat-packed cake boxes and a jar of piping tips for context
  for (let i = 0; i < 4; i++) g.add(place(mesh(new THREE.BoxGeometry(0.3, 0.008, 0.3), mat("#fbfaf6", 0.8)), -C.w / 2 + 0.2, C.h + 0.004 + i * 0.009, -0.16, i * 0.04));
  g.position.set(C.x, 0, C.z);
  return g;
}

// ------------------------------------------------------------------ wall shelving with boxes and bread
function shelving() {
  const g = new THREE.Group();
  const black = mat("#1b1a1a", 0.5, 0.3), wood = mat("#9a6b43", 0.6);
  const w = 1.4, d = 0.38;
  for (const x of [-w / 2, w / 2]) g.add(place(mesh(new THREE.BoxGeometry(0.035, 1.9, 0.035), black, false), x, 0.95, d / 2 - 0.02));
  for (const x of [-w / 2, w / 2]) g.add(place(mesh(new THREE.BoxGeometry(0.035, 1.9, 0.035), black, false), x, 0.95, -d / 2 + 0.02));
  const levels = [0.3, 0.75, 1.2, 1.65];
  levels.forEach((y) => g.add(place(mesh(new THREE.BoxGeometry(w, 0.03, d), wood), 0, y, 0)));
  const r = rng(21);
  // white bakery boxes (folded) stacked on the top levels
  for (const y of [1.2, 1.65]) for (let i = 0; i < 3; i++) {
    const h = 0.1 + r() * 0.06;
    g.add(place(mesh(new THREE.BoxGeometry(0.32, h, 0.3), mat("#fbfaf6", 0.8)), -0.45 + i * 0.45, y + 0.015 + h / 2, 0, r() * 0.1));
  }
  // bread loaves in bags
  for (let i = 0; i < 5; i++) g.add(place(P.breadLoaf(i % 2 ? "#b4783a" : "#cf9450"), -0.52 + i * 0.26, 0.765, 0, Math.PI / 2 + (r() - 0.5) * 0.2));
  // fudge and bars in a tray, cupcake sheet pans, and a cookie box
  const tray = P.sheetPan(0.4, 0.26, "Fudge & Bars");
  for (let i = 0; i < 12; i++) { const b = P.fudgeBar(i % 3 ? ["#3a2115", "#2a160c"] : ["#c98a43", "#e9c27a", "#3a2115"], i); b.position.set(((i % 6) - 2.5) * 0.06, 0.003, (Math.floor(i / 6) - 0.5) * 0.08); tray.add(b); }
  g.add(place(tray, -0.48, 0.315, 0, 0));
  g.add(place(P.buildCookieBox({ kinds: ["chocolate-chip", "oatmeal", "sugar"], count: 6 }), 0.1, 0.315, 0, 0));
  const pan = P.sheetPan(0.4, 0.26, "Strawberry Cupcakes");
  for (let i = 0; i < 6; i++) {
    const c = P.buildCupcake({ ...P.defaultCupcakes, frosting: "#f4b6c4", topping: "berry" }, i + 40);
    c.position.set(((i % 3) - 1) * 0.11, 0.003, (Math.floor(i / 3) - 0.5) * 0.1); pan.add(c);
  }
  g.add(place(pan, 0.0, 0.765, 0, 0));
  g.position.set(3.25, 0, -1.2); g.rotation.y = -Math.PI / 2;
  return g;
}

function pendant(x: number, z: number) {
  const g = new THREE.Group();
  const cord = mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.8, 6), mat("#111", 0.6), false); cord.position.y = 0.4;
  const shade = mesh(new THREE.CylinderGeometry(0.06, 0.2, 0.16, 40, 1, true), mat("#f3efe7", 0.5, 0, { side: THREE.DoubleSide }), false);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.045, 16, 12), new THREE.MeshBasicMaterial({ color: "#fff3d6" })); bulb.position.y = -0.04;
  g.add(cord, shade, bulb);
  g.position.set(x, 2.55, z);
  return g;
}

export function buildRoom() {
  const room = new THREE.Group();
  const H = 3.2;
  const floor = mesh(new THREE.PlaneGeometry(ROOM.w, ROOM.front - ROOM.back), new THREE.MeshStandardMaterial({ map: floorTex(), roughness: 0.35 }), false);
  floor.rotation.x = -Math.PI / 2; floor.position.z = (ROOM.front + ROOM.back) / 2; room.add(floor);
  const wm = new THREE.MeshStandardMaterial({ map: wallTex(), roughness: 0.85 });
  const back = mesh(new THREE.PlaneGeometry(ROOM.w, H), wm, false); back.position.set(0, H / 2, ROOM.back); room.add(back);
  for (const s of [-1, 1]) {
    const side = mesh(new THREE.PlaneGeometry(ROOM.front - ROOM.back, H), wm, false);
    side.rotation.y = -s * Math.PI / 2; side.position.set(s * ROOM.w / 2, H / 2, (ROOM.front + ROOM.back) / 2); room.add(side);
  }
  const ceil = mesh(new THREE.PlaneGeometry(ROOM.w, ROOM.front - ROOM.back), mat("#f7f5f0", 0.9), false);
  ceil.rotation.x = Math.PI / 2; ceil.position.set(0, H, (ROOM.front + ROOM.back) / 2); room.add(ceil);
  // wainscot: board-and-batten in white below 1.0 m on the back and side walls
  const wains = mat("#f5f2ea", 0.6);
  const bb = (len: number) => { const g = new THREE.Group(); g.add(place(mesh(new THREE.BoxGeometry(len, 1.0, 0.012), wains, false), 0, 0.5, 0)); g.add(place(mesh(new THREE.BoxGeometry(len, 0.05, 0.04), wains, false), 0, 1.0, 0.015)); for (let x = -len / 2 + 0.2; x < len / 2; x += 0.4) g.add(place(mesh(new THREE.BoxGeometry(0.05, 1.0, 0.024), wains, false), x, 0.5, 0.012)); return g; };
  room.add(place(bb(ROOM.w), 0, 0, ROOM.back + 0.006));
  const left = bb(ROOM.front - ROOM.back); left.position.set(-ROOM.w / 2 + 0.006, 0, (ROOM.front + ROOM.back) / 2); left.rotation.y = Math.PI / 2; room.add(left);
  const right = bb(ROOM.front - ROOM.back); right.position.set(ROOM.w / 2 - 0.006, 0, (ROOM.front + ROOM.back) / 2); right.rotation.y = -Math.PI / 2; room.add(right);

  const menu = menuBoard(); menu.position.set(DELI.x, 2.05, ROOM.back + 0.03); room.add(menu);
  // framed "order here" sign above the counter
  const sign = labelMesh("Custom orders", 0.6, 0.16, "DESIGN YOURS BELOW");
  sign.position.set(COUNTER.x, 1.75, ROOM.back + 0.02); room.add(sign);

  // original, text-free wall art, a clock, and a plant for a lived-in room
  const art1 = painting(0.5, 0.64, 31, ["#e8c45a", "#e87a9a", "#9fd3c7"]);
  art1.position.set(-2.8, 2.15, ROOM.back + 0.03); room.add(art1);
  const art2 = painting(0.4, 0.4, 47, ["#3aa6b9", "#f4d675", "#fbf6ec"]);
  art2.position.set(3.0, 2.08, ROOM.back + 0.03); room.add(art2);
  const art3 = painting(0.4, 0.54, 63, ["#b9a2d8", "#f6d6de", "#ffffff"]);
  art3.rotation.y = Math.PI / 2; art3.position.set(-ROOM.w / 2 + 0.022, 2.05, 1.0); room.add(art3);
  const clock = wallClock(); clock.position.set(-1.1, 2.68, ROOM.back + 0.035); room.add(clock);
  room.add(potPlant());
  (room.children[room.children.length - 1] as THREE.Object3D).position.set(-3.25, 0, ROOM.back + 0.4);

  room.add(fridge(), deliCase(), counter(), shelving(), cupcakeTower(-1.3, -1.55));
  for (const [x, z] of [[-1.6, -1.2], [-0.3, -1.6], [0.9, -1.6], [2.5, -1.4]]) room.add(pendant(x, z));
  return room;
}
