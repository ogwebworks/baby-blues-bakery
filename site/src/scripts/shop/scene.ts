// Renderer, lighting and camera for the shop tour. The page drives it with a continuous stop
// index (0 = entrance … 5 = design counter) and swaps the design item as options change.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { buildRoom, COUNTER, STAND_Y, FRIDGE, DELI } from "./room";
import * as P from "./products";
import { disposeTree } from "./kit";

export type DesignKind = "cake" | "cupcakes" | "pie" | "cookies" | "pastries";
export type DesignOpts =
  | { kind: "cake"; o: P.CakeOpts }
  | { kind: "cupcakes"; o: P.CupcakeOpts }
  | { kind: "pie"; o: P.PieOpts }
  | { kind: "cookies"; o: P.CookieOpts }
  | { kind: "pastries"; o: P.PastryOpts };

const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const deliTop = DELI.h + 0.03;
/** Camera stops: where it stands and what it looks at */
export const STOPS: { pos: THREE.Vector3; look: THREE.Vector3; fov: number }[] = [
  { pos: v(0.5, 1.62, 2.9), look: v(0.1, 1.0, -2.6), fov: 46 }, // the room from the door
  { pos: v(FRIDGE.x + 0.1, 1.55, FRIDGE.z + 1.75), look: v(FRIDGE.x, 1.4, FRIDGE.z), fov: 36 }, // fridge: pies
  { pos: v(FRIDGE.x + 0.05, 0.98, FRIDGE.z + 1.15), look: v(FRIDGE.x, 0.66, FRIDGE.z), fov: 38 }, // fridge: cups and loaves
  { pos: v(DELI.x - 0.1, 1.0, DELI.z + 1.45), look: v(DELI.x, 0.58, DELI.z), fov: 38 }, // deli case
  { pos: v(DELI.x + 0.05, 1.52, DELI.z + 1.35), look: v(DELI.x + 0.05, deliTop + 0.1, DELI.z - 0.05), fov: 38 }, // top of the case
  { pos: v(COUNTER.x + 0.04, STAND_Y + 0.4, COUNTER.z + 0.98), look: v(COUNTER.x + 0.06, STAND_Y + 0.08, COUNTER.z), fov: 32 }, // design counter
];

export interface ShopScene {
  ready: Promise<void>;
  setProgress(t: number): void;
  setDesign(d: DesignOpts): void;
  setActive(on: boolean): void;
  renderOnce(): void;
  dispose(): void;
}

export function createShop(host: HTMLElement, opts: { still?: boolean } = {}): ShopScene {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  const dpr = Math.min(window.devicePixelRatio || 1, opts.still ? 2 : 1.75);
  renderer.setPixelRatio(dpr);
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  host.appendChild(renderer.domElement);
  renderer.domElement.setAttribute("aria-hidden", "true");

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#a8d2e2");
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.32;

  // Daylight through the shop window (front left), plus a warm ceiling bounce
  const sun = new THREE.DirectionalLight("#fff4e4", 2.4);
  sun.position.set(-2.2, 4.2, 2.6);
  sun.target.position.set(0.2, 0.6, -2.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -3.4, right: 3.4, top: 2.6, bottom: -2.2, near: 1, far: 10 });
  sun.shadow.bias = -0.0003;
  sun.shadow.normalBias = 0.012;
  scene.add(sun, sun.target, new THREE.HemisphereLight("#ffffff", "#bfa98e", 0.45));
  // a soft key just for the design counter, so the design always reads clearly
  const spot = new THREE.SpotLight("#fffaf0", 6, 3.2, 0.5, 0.6, 1.4);
  spot.position.set(COUNTER.x - 0.5, 2.4, COUNTER.z + 0.9);
  spot.target.position.set(COUNTER.x, STAND_Y, COUNTER.z);
  spot.castShadow = true;
  spot.shadow.mapSize.set(1024, 1024);
  spot.shadow.bias = -0.0004;
  spot.shadow.normalBias = 0.01;
  scene.add(spot, spot.target);

  const camera = new THREE.PerspectiveCamera(46, 1, 0.03, 30);

  let room: THREE.Object3D | null = null;
  const designHolder = new THREE.Group();
  designHolder.position.set(COUNTER.x, STAND_Y, COUNTER.z);
  scene.add(designHolder);
  let design: THREE.Object3D | null = null;
  let sidePlate: THREE.Object3D | null = null;
  let designSpin = 0, spinVel = 0, userSpin = 0;

  // Camera path through the stops, Catmull-Rom for position and look target
  const posCurve = new THREE.CatmullRomCurve3(STOPS.map((s) => s.pos.clone()), false, "centripetal");
  const lookCurve = new THREE.CatmullRomCurve3(STOPS.map((s) => s.look.clone()), false, "centripetal");
  // map stop index → curve parameter (equal spacing of control points)
  const at = (t: number) => Math.min(Math.max(t / (STOPS.length - 1), 0), 1);
  let target = 0, current = 0;
  const camPos = new THREE.Vector3(), camLook = new THREE.Vector3();
  let fitScale = 1; // extra distance when a design is large

  function place(t: number) {
    const u = at(t);
    posCurve.getPoint(u, camPos);
    lookCurve.getPoint(u, camLook);
    const i = Math.min(Math.floor(t), STOPS.length - 2), f = Math.min(Math.max(t - i, 0), 1);
    const fov = THREE.MathUtils.lerp(STOPS[i].fov, STOPS[i + 1].fov, f);
    // at the design stop, back off for larger items
    const k = Math.max(0, t - (STOPS.length - 2));
    if (k > 0) camPos.lerp(camLook.clone().add(camPos.clone().sub(camLook).multiplyScalar(fitScale)), k);
    camera.fov = fov;
    camera.position.copy(camPos);
    camera.lookAt(camLook);
    camera.updateProjectionMatrix();
  }

  function resize() {
    const w = host.clientWidth || 1, h = host.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // portrait screens need a wider view to keep the subject in frame
    camera.zoom = camera.aspect < 0.9 ? 0.72 + camera.aspect * 0.25 : 1;
    camera.updateProjectionMatrix();
    dirty = true;
  }

  let dirty = true, active = false, raf = 0, last = performance.now();
  function frame(now: number) {
    raf = 0;
    const dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const prev = current;
    current = reduce ? target : current + (target - current) * (1 - Math.exp(-dt * 7));
    if (Math.abs(target - current) < 0.0005) current = target;
    // the design turns slowly on its stand unless the visitor is dragging it
    const atDesign = current > STOPS.length - 1.6;
    if (design && atDesign && !dragging && !reduce) designSpin += dt * 0.25;
    spinVel *= Math.exp(-dt * 4);
    userSpin += spinVel * dt;
    designHolder.rotation.y = designSpin + userSpin - 0.35;
    const moving = current !== prev || (atDesign && !reduce) || Math.abs(spinVel) > 0.01;
    if (moving || dirty) {
      place(current);
      renderer.render(scene, camera);
      dirty = false;
    }
    if (active && (moving || current !== target)) raf = requestAnimationFrame(frame);
  }
  const kick = () => { if (active && !raf) { last = performance.now(); raf = requestAnimationFrame(frame); } };

  // drag to turn the design
  let dragging = false, lastX = 0;
  const el = renderer.domElement;
  el.addEventListener("pointerdown", (e) => {
    if (current < STOPS.length - 1.5) return;
    dragging = true; lastX = e.clientX; el.setPointerCapture(e.pointerId); el.style.cursor = "grabbing";
  });
  el.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const dx = (e.clientX - lastX) / el.clientWidth;
    lastX = e.clientX;
    userSpin += dx * 4;
    spinVel = dx * 4 * 60;
    dirty = true; kick();
  });
  const end = () => { dragging = false; el.style.cursor = ""; kick(); };
  el.addEventListener("pointerup", end);
  el.addEventListener("pointercancel", end);

  const ro = new ResizeObserver(() => {
    resize();
    if (opts.still && room) { current = target; place(current); renderer.render(scene, camera); } // stills redraw at their final size
    kick();
  });
  ro.observe(host);

  const ready = (async () => {
    // labels and chalk signs need their fonts before they are drawn
    await Promise.all([
      document.fonts.load('800 20px "Figtree Variable"'),
      document.fonts.load('700 20px "Caveat"'),
    ]).catch(() => {});
    room = buildRoom();
    scene.add(room);
    resize();
    place(current);
    renderer.compile(scene, camera);
  })();

  function setDesign(d: DesignOpts) {
    const next =
      d.kind === "cake" ? P.buildCake(d.o)
      : d.kind === "cupcakes" ? P.buildCupcakeBox(d.o)
      : d.kind === "pie" ? P.buildPie(d.o)
      : d.kind === "cookies" ? P.buildCookieBox(d.o)
      : P.buildPastryBox(d.o);
    if (design) { designHolder.remove(design); disposeTree(design); }
    if (sidePlate) { sidePlate.removeFromParent(); disposeTree(sidePlate); sidePlate = null; }
    design = next;
    designHolder.add(next);
    // a slice on its plate sits beside the stand on the counter, and doesn't turn with the cake
    const plate = next.getObjectByName("slice-plate");
    if (plate) {
      plate.removeFromParent();
      plate.position.set(COUNTER.x + 0.36, COUNTER.h, COUNTER.z + 0.16);
      plate.rotation.y = -0.5;
      scene.add(plate);
      sidePlate = plate;
    }
    const ext = (next.userData.extent as number) || 0.2, h = (next.userData.height as number) || 0.15;
    fitScale = Math.max(1, Math.max(ext / 0.3, h / 0.24));
    dirty = true;
    kick();
  }

  return {
    ready,
    setProgress(t) { target = t; kick(); },
    setDesign,
    setActive(on) { active = on; if (on) { dirty = true; kick(); } else if (raf) { cancelAnimationFrame(raf); raf = 0; } },
    renderOnce() { current = target; place(current); renderer.render(scene, camera); },
    dispose() {
      active = false; if (raf) cancelAnimationFrame(raf);
      ro.disconnect();
      if (room) disposeTree(room);
      if (design) disposeTree(design);
      if (sidePlate) disposeTree(sidePlate);
      pmrem.dispose();
      renderer.dispose();
      el.remove();
    },
  };
}
