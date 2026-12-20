// The shop interior: an original small-town bakery room, built procedurally at real scale.
// Light-blue walls, a black-and-white checker floor, a glass-door fridge, a black deli case with
// an acrylic case on top, wall shelving with boxes and bread, and a counter where the design is shown.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { rng, mat, glass, plastic, steel, mesh, canvasTex, chalkSign, labelMesh, fonts } from "./kit";
import * as P from "./products";

export const ROOM = { w: 7, back: -3.2, front: 3.6 };
export const FRIDGE = { x: -2.05, z: -2.85, w: 0.84, d: 0.66, h: 2.02, shelves: [0.42, 0.82, 1.22, 1.62] };
export const DELI = { x: 0.35, z: -2.75, w: 1.7, d: 0.78, h: 1.18, shelf: 0.68 };
export const COUNTER = { x: 2.25, z: -2.6, w: 1.1, d: 0.7, h: 0.92 };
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

// ------------------------------------------------------------------ deli case + acrylic case
function deliCase() {
  const D = DELI, g = new THREE.Group();
  const black = mat("#141416", 0.5, 0.25);
  // base cabinet
  const base = mesh(new RoundedBoxGeometry(D.w, 0.32, D.d, 2, 0.01), black); base.position.y = 0.16; g.add(base);
  // back and ends
  g.add(place(mesh(new THREE.BoxGeometry(D.w, D.h - 0.32, 0.04), black, false), 0, (D.h + 0.32) / 2, -D.d / 2 + 0.02));
  for (const x of [-1, 1]) g.add(place(mesh(new THREE.BoxGeometry(0.04, D.h - 0.32, D.d), black, false), x * (D.w / 2 - 0.02), (D.h + 0.32) / 2, 0));
  // warm interior floor
  const floor = mesh(new THREE.BoxGeometry(D.w - 0.08, 0.01, D.d - 0.06), mat("#e9e1d3", 0.6)); floor.position.y = 0.325; g.add(floor);
  // stainless top
  const top = mesh(new THREE.BoxGeometry(D.w + 0.04, 0.03, D.d + 0.06), steel()); top.position.y = D.h + 0.015; g.add(top);
  // angled front glass
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(D.w - 0.08, 0.92), glass());
  pane.position.set(0, 0.33 + 0.43, D.d / 2 - 0.08); pane.rotation.x = -0.28; pane.renderOrder = 2; g.add(pane);
  // warm light strip
  const strip = new THREE.Mesh(new THREE.BoxGeometry(D.w - 0.12, 0.01, 0.02), new THREE.MeshBasicMaterial({ color: "#ffe9c2" }));
  strip.position.set(0, D.h - 0.02, -0.1); g.add(strip);
  const warm = new THREE.PointLight("#ffd9a0", 1.1, 2.0, 1.6); warm.position.set(0, D.h - 0.12, 0); g.add(warm);
  // wire shelf
  g.add(place(wireShelf(D.w - 0.1, D.d * 0.55), 0, D.shelf, -0.12));

  // stock: decorated cakes on the floor of the case, cupcake pans on the wire shelf
  const cakes: Partial<P.CakeOpts>[] = [
    { frosting: "#fbf6ec", accent: "#c8102e", accent2: "#2f7a3a", border: "shell", decor: "berries", shape: "heart", message: "" },
    { frosting: "#4a2b1d", accent: "#2a160c", accent2: "#c98b4b", border: "rosette", decor: "none", message: "", finish: "rustic" },
    { frosting: "#3aa6b9", accent: "#f4d675", accent2: "#ffffff", border: "bead", decor: "sprinkles", message: "" },
    { frosting: "#fbf6ec", accent: "#e87a9a", accent2: "#f4d675", border: "shell", decor: "crescent", message: "" },
  ];
  cakes.forEach((c, k) => {
    const cake = P.buildCake({ ...P.defaultCake, size: 7, slice: false, ...c } as P.CakeOpts);
    g.add(place(cake, -0.58 + k * 0.39, 0.33, 0.06, (k - 1.5) * 0.3));
  });
  const pans: [string, P.CupcakeOpts["topping"], string, P.CupcakeOpts["style"]][] = [
    ["#f4b6c4", "berry", "Strawberry Cupcakes", "swirl"],
    ["#f3e0b0", "pecans", "Pecan Cupcakes", "dollop"],
    ["#fbf6ec", "crumbs", "Banana Pudding Cupcakes", "swirl"],
  ];
  pans.forEach(([fr, top, label, style], k) => {
    const pan = P.sheetPan(0.46, 0.3, label);
    pan.scale.setScalar(1);
    for (let i = 0; i < 8; i++) {
      const c = P.buildCupcake({ ...P.defaultCupcakes, frosting: fr, topping: top, style, cake: top === "pecans" ? "chocolate" : "vanilla" }, i + k * 10);
      c.position.set(((i % 4) - 1.5) * 0.1, 0.003, (Math.floor(i / 4) - 0.5) * 0.12);
      pan.add(c);
    }
    pan.scale.setScalar(0.98);
    g.add(place(pan, -0.54 + k * 0.54, D.shelf + 0.005, -0.12, 0));
  });

  // acrylic three-step case on the counter top with cookies and pastries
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
  acr.position.set(-0.3, D.h + 0.03, -0.05);
  g.add(acr);

  // chalk signs on wooden stands, as you'd see on a bakery counter
  g.add(place(chalkSign("Cinnamon Rolls", 0.14, 0.09), 0.25, D.h + 0.03, 0.22, -0.15));
  // a tray of cannoli and eclairs on the top
  const tray = P.sheetPan(0.34, 0.24, "Cannoli & Eclairs");
  for (let i = 0; i < 6; i++) {
    const it = i % 2 ? P.eclair(i) : P.cannoli(i);
    it.position.set(((i % 3) - 1) * 0.1, 0.003, (Math.floor(i / 3) - 0.5) * 0.1); it.rotation.y = 0.15;
    it.scale.setScalar(0.85);
    tray.add(it);
  }
  g.add(place(tray, 0.52, D.h + 0.03, 0.05, -0.08));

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
  // fudge and bars in a tray
  const tray = P.sheetPan(0.4, 0.26, "Fudge & Bars");
  for (let i = 0; i < 12; i++) { const b = P.fudgeBar(i % 3 ? ["#3a2115", "#2a160c"] : ["#c98a43", "#e9c27a", "#3a2115"], i); b.position.set(((i % 6) - 2.5) * 0.06, 0.003, (Math.floor(i / 6) - 0.5) * 0.08); tray.add(b); }
  g.add(place(tray, -0.35, 0.315, 0, 0));
  g.add(place(P.buildCookieBox({ kinds: ["chocolate-chip", "oatmeal", "sugar"], count: 6 }), 0.35, 0.315, 0, 0));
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

  const menu = menuBoard(); menu.position.set(0.35, 2.05, ROOM.back + 0.03); room.add(menu);
  // framed "order here" sign above the counter
  const sign = labelMesh("Custom orders", 0.6, 0.16, "DESIGN YOURS BELOW");
  sign.position.set(COUNTER.x, 1.75, ROOM.back + 0.02); room.add(sign);

  room.add(fridge(), deliCase(), counter(), shelving());
  for (const [x, z] of [[-1.6, -1.2], [0.4, -1.4], [2.2, -1.4]]) room.add(pendant(x, z));
  return room;
}

