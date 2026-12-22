// Renderer, lighting and camera for the shop tour. The page drives it with a continuous stop
// index (0 = entrance … 5 = design counter) and swaps the design item as options change.
import * as THREE from "three";
import { loadShop } from "./baked";
import { COUNTER, STAND_Y, FRIDGE, DELI } from "./layout";
import * as P from "./products";
import { disposeTree } from "./kit";

export type DesignKind = "cake" | "cupcakes" | "pie" | "cookies" | "pastries";
export type DesignOpts =
  | { kind: "cake"; o: P.CakeOpts }
  | { kind: "cupcakes"; o: P.CupcakeOpts }
  | { kind: "pie"; o: P.PieOpts }
  | { kind: "cookies"; o: P.CookieOpts }
  | { kind: "pastries"; o: P.PastryOpts };

// AgX with the same contrast and colour as the Blender stills ("Medium High Contrast")
const PASSTHROUGH = "vec3 CustomToneMapping( vec3 color ) { return color; }";
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(PASSTHROUGH, `
vec3 CustomToneMapping( vec3 color ) {
  vec3 c = pow( max( AgXToneMapping( color ), 0.0 ), vec3( 1.22 ) ) * 1.12;
  return clamp( mix( vec3( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ) ), c, 1.22 ), 0.0, 1.0 );
}`);

const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const deliTop = DELI.h + 0.03;
/** Camera stops: where it stands, what it looks at, and the exposure for that view */
export const STOPS: { pos: THREE.Vector3; look: THREE.Vector3; fov: number; exposure: number }[] = [
  { pos: v(0.5, 1.62, 2.9), look: v(0.1, 1.0, -2.6), fov: 46, exposure: 1.9 }, // the room from the door
  { pos: v(FRIDGE.x + 0.1, 1.55, FRIDGE.z + 1.75), look: v(FRIDGE.x, 1.4, FRIDGE.z), fov: 36, exposure: 0.95 }, // fridge: loaves and cups
  { pos: v(FRIDGE.x + 0.05, 0.98, FRIDGE.z + 1.15), look: v(FRIDGE.x, 0.66, FRIDGE.z), fov: 38, exposure: 0.95 }, // fridge: pies
  { pos: v(DELI.x, 1.05, DELI.z + 2.2), look: v(DELI.x, 0.78, DELI.z), fov: 48, exposure: 0.95 }, // deli case: the whole cabinet
  { pos: v(DELI.x - 0.14, 1.7, DELI.z + 1.6), look: v(DELI.x - 0.14, deliTop + 0.12, DELI.z), fov: 40, exposure: 2.3 }, // top of the case: rolls, cookies, cannoli, eclairs
  { pos: v(COUNTER.x + 0.04, STAND_Y + 0.4, COUNTER.z + 0.98), look: v(COUNTER.x + 0.06, STAND_Y + 0.08, COUNTER.z), fov: 32, exposure: 3.5 }, // design counter
];

/** How far each stop zooms out in a tall picture so that its full width (framed at 4:3) stays in view */
const KEEP_WIDTH = [1, 0, 1, 1, 0.3, 0];

export interface ShopScene {
  ready: Promise<void>;
  setProgress(t: number): void;
  setDesign(d: DesignOpts): void;
  setActive(on: boolean): void;
  /** Leave a clicked cake's close-up and return to wherever scrolling has since moved to */
  clearFocus(): void;
  renderOnce(): void;
  dispose(): void;
}

export interface ShopOpts {
  still?: boolean;
  /** Fires with a cake's label when a visitor clicks it in the cabinet, and with null when they back out */
  onFocus?: (label: string | null) => void;
}

export function createShop(host: HTMLElement, opts: ShopOpts = {}): ShopScene {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  const dpr = Math.min(window.devicePixelRatio || 1, opts.still ? 2 : 1.75);
  renderer.setPixelRatio(dpr);
  renderer.toneMapping = THREE.CustomToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  host.appendChild(renderer.domElement);
  renderer.domElement.setAttribute("aria-hidden", "true");

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#5d6f73");

  // The room carries its own baked light. These two only light the visitor's design, and match the
  // window and the pendant lamp; the rest of its light comes from the captured room (loadShop).
  const key = new THREE.SpotLight("#fff0dc", 3.6, 4, 0.42, 0.7, 1.6);
  key.position.set(COUNTER.x - 0.75, 2.35, COUNTER.z + 1.15);
  key.target.position.set(COUNTER.x, STAND_Y, COUNTER.z);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.near = 0.8;
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.006;
  key.shadow.radius = 4;
  scene.add(key, key.target);
  // the design's shadow on the turntable and the counter
  const shadowMat = new THREE.ShadowMaterial({ opacity: 0.55, color: "#1c120a" });
  const onPlate = new THREE.Mesh(new THREE.CircleGeometry(0.184, 64), shadowMat);
  const onCounter = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.7), shadowMat);
  onPlate.position.set(COUNTER.x, STAND_Y + 0.0006, COUNTER.z);
  onCounter.position.set(COUNTER.x, COUNTER.h + 0.0008, COUNTER.z);
  for (const m of [onPlate, onCounter]) { m.rotation.x = -Math.PI / 2; m.receiveShadow = true; scene.add(m); }

  // soft contact shadows where the design and the slice plate touch down
  const blob = document.createElement("canvas"); blob.width = blob.height = 128;
  const bg = blob.getContext("2d")!, grad = bg.createRadialGradient(64, 64, 30, 64, 64, 64);
  grad.addColorStop(0, "rgba(24,16,10,.75)"); grad.addColorStop(0.55, "rgba(24,16,10,.42)"); grad.addColorStop(1, "rgba(24,16,10,0)");
  bg.fillStyle = grad; bg.fillRect(0, 0, 128, 128);
  const contactMat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(blob), transparent: true, depthWrite: false, toneMapped: false });
  const contact = (y: number) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), contactMat);
    m.rotation.x = -Math.PI / 2; m.position.set(COUNTER.x, y, COUNTER.z); m.visible = false; scene.add(m); return m;
  };
  const underDesign = contact(STAND_Y + 0.0012), underPlate = contact(COUNTER.h + 0.0014);

  const camera = new THREE.PerspectiveCamera(46, 1, 0.03, 30);

  let room: THREE.Object3D | null = null;
  let environment: THREE.Texture | null = null;
  /** Simple boxes round the display cakes: quick to test, and easy to tap */
  const targets: THREE.Mesh[] = [];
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
  let baseZoom = 1;
  let fitScale = 1; // extra distance when a design is large

  // ---- clicking a cake in the cabinet: the camera moves in close but stays outside the glass
  let focusedItem: THREE.Object3D | null = null;
  let pendingTarget = 0, focusEnteredAt = 0;
  const focusPos = new THREE.Vector3(), focusLook = new THREE.Vector3();
  const raycaster = new THREE.Raycaster();
  const ndc = new THREE.Vector2();

  function computeFocus(o: THREE.Object3D) {
    // the cabinet faces the visitor along +z, so step back that way and stay clear of the glass; far
    // enough that the whole cake sits inside the frame with a little of the case around it
    const look = o.position.clone();
    const pos = look.clone(); pos.z += 0.74; pos.y += 0.13;
    return { pos, look };
  }

  function pickCaseItem(clientX: number, clientY: number): THREE.Object3D | null {
    if (!targets.length) return null;
    const r = el.getBoundingClientRect();
    ndc.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    raycaster.setFromCamera(ndc, camera);
    return raycaster.intersectObjects(targets, false)[0]?.object ?? null;
  }

  function setFocus(o: THREE.Object3D) {
    focusedItem = o;
    focusEnteredAt = current;
    const f = computeFocus(o);
    focusPos.copy(f.pos); focusLook.copy(f.look);
    opts.onFocus?.(o.userData.label as string);
    dirty = true; kick();
  }
  function clearFocusInternal() {
    if (!focusedItem) return;
    focusedItem = null;
    opts.onFocus?.(null);
    dirty = true; kick();
  }

  function place(t: number, focus = 0) {
    const u = at(t);
    posCurve.getPoint(u, camPos);
    lookCurve.getPoint(u, camLook);
    const i = Math.min(Math.floor(t), STOPS.length - 2), f = Math.min(Math.max(t - i, 0), 1);
    let fov = THREE.MathUtils.lerp(STOPS[i].fov, STOPS[i + 1].fov, f);
    // at the design stop, back off for larger items
    const k = Math.max(0, t - (STOPS.length - 2));
    if (k > 0) camPos.lerp(camLook.clone().add(camPos.clone().sub(camLook).multiplyScalar(fitScale)), k);
    let exposure = THREE.MathUtils.lerp(STOPS[i].exposure, STOPS[i + 1].exposure, f);
    if (focus > 0) {
      exposure = THREE.MathUtils.lerp(exposure, STOPS[3].exposure * 0.86, focus);
      camPos.lerp(focusPos, focus);
      camLook.lerp(focusLook, focus);
      fov = THREE.MathUtils.lerp(fov, 30, focus);
    }
    renderer.toneMappingExposure = exposure;
    camera.fov = fov;
    const keep = THREE.MathUtils.lerp(KEEP_WIDTH[i], KEEP_WIDTH[i + 1], f) * (1 - focus);
    camera.zoom = baseZoom * THREE.MathUtils.lerp(1, Math.min(1, camera.aspect / 1.3 / baseZoom), keep);
    camera.position.copy(camPos);
    camera.lookAt(camLook);
    camera.updateProjectionMatrix();
  }

  function resize() {
    const w = host.clientWidth || 1, h = host.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // portrait screens need a wider view to keep the subject in frame
    baseZoom = camera.aspect < 0.9 ? 0.72 + camera.aspect * 0.25 : 1;
    camera.updateProjectionMatrix();
    dirty = true;
  }

  let focusAmt = 0;
  let disposed = false, dirty = true, active = false, raf = 0, last = performance.now();
  function frame(now: number) {
    raf = 0;
    // clamp to [0, 0.05]: a negative gap can happen after a long main-thread stall (e.g. the
    // first frame right after building the room), and a negative dt blows up the exp() easings below
    const dt = Math.max(0, Math.min((now - last) / 1000, 0.05));
    last = now;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const prev = current;
    current = reduce ? target : current + (target - current) * (1 - Math.exp(-dt * 7));
    if (Math.abs(target - current) < 0.0005) current = target;
    const focusTarget = focusedItem ? 1 : 0;
    focusAmt = reduce ? focusTarget : focusAmt + (focusTarget - focusAmt) * (1 - Math.exp(-dt * 6));
    if (Math.abs(focusTarget - focusAmt) < 0.002) focusAmt = focusTarget;
    // the design turns slowly on its stand unless the visitor is dragging it
    const atDesign = current > STOPS.length - 1.6;
    if (design && atDesign && !dragging && !reduce) designSpin += dt * 0.25;
    spinVel *= Math.exp(-dt * 4);
    userSpin += spinVel * dt;
    designHolder.rotation.y = designSpin + userSpin - 0.35;
    const moving = current !== prev || (atDesign && !reduce) || Math.abs(spinVel) > 0.01 || focusAmt !== focusTarget;
    if (moving || dirty) {
      place(current, focusAmt);
      renderer.render(scene, camera);
      dirty = false;
    }
    if (active && (moving || current !== target || focusAmt !== focusTarget)) raf = requestAnimationFrame(frame);
  }
  const kick = () => { if (active && !raf) { last = performance.now(); raf = requestAnimationFrame(frame); } };

  // drag to turn the design; click a cake in the cabinet to look closer at it
  let dragging = false, lastX = 0;
  let downX = 0, downY = 0, downT = 0, hoverRaf = 0;
  const el = renderer.domElement;
  el.addEventListener("pointerdown", (e) => {
    if (current >= STOPS.length - 1.5) {
      dragging = true; lastX = e.clientX; el.setPointerCapture(e.pointerId); el.style.cursor = "grabbing";
      return;
    }
    downX = e.clientX; downY = e.clientY; downT = performance.now();
  });
  el.addEventListener("pointermove", (e) => {
    if (dragging) {
      const dx = (e.clientX - lastX) / el.clientWidth;
      lastX = e.clientX;
      userSpin += dx * 4;
      spinVel = dx * 4 * 60;
      dirty = true; kick();
      return;
    }
    if (current >= STOPS.length - 1.5 || hoverRaf) return;
    const { clientX, clientY } = e;
    hoverRaf = requestAnimationFrame(() => { hoverRaf = 0; el.style.cursor = pickCaseItem(clientX, clientY) ? "pointer" : ""; });
  });
  const end = () => { dragging = false; el.style.cursor = ""; kick(); };
  el.addEventListener("pointerup", (e) => {
    if (dragging) { end(); return; }
    const moved = Math.hypot(e.clientX - downX, e.clientY - downY);
    if (moved > 6 || performance.now() - downT > 600) return;
    const hit = pickCaseItem(e.clientX, e.clientY);
    if (hit) setFocus(hit);
    else if (focusedItem) clearFocusInternal();
  });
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
    const shop = await loadShop(renderer, !opts.still && Math.min(screen.width, screen.height) < 700);
    if (disposed) return;
    room = shop.room;
    environment = shop.environment;
    scene.environment = environment;
    scene.add(room);
    room.updateMatrixWorld(true);
    const box = new THREE.Box3();
    for (const cake of shop.cakes) {
      box.setFromObject(cake);
      const t = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1));
      box.getSize(t.scale); box.getCenter(t.position);
      t.userData.label = cake.userData.label;
      t.updateMatrixWorld();
      targets.push(t); // never added to the scene, only tested against
    }
    resize();
    place(current);
    await renderer.compileAsync(scene, camera);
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
    // clipped to the turntable, so nothing floats past its edge
    underDesign.scale.setScalar(Math.min(ext * 1.3, 0.37)); underDesign.visible = true;
    underPlate.visible = !!plate;
    if (plate) { underPlate.position.set(plate.position.x, COUNTER.h + 0.0014, plate.position.z); underPlate.scale.setScalar(0.26); }
    fitScale = Math.max(1, Math.max(ext / 0.3, h / 0.24));
    dirty = true;
    kick();
  }

  return {
    ready,
    setProgress(t) {
      pendingTarget = t;
      if (focusedItem && Math.abs(t - focusEnteredAt) > 0.6) clearFocusInternal(); // scrolling away closes the close-up
      if (!focusedItem) target = t;
      kick();
    },
    setDesign,
    setActive(on) { active = on; if (on) { dirty = true; kick(); } else if (raf) { cancelAnimationFrame(raf); raf = 0; } },
    clearFocus() { clearFocusInternal(); target = pendingTarget; },
    renderOnce() { current = target; place(current); renderer.render(scene, camera); },
    dispose() {
      disposed = true; active = false; if (raf) cancelAnimationFrame(raf);
      ro.disconnect();
      if (room) disposeTree(room);
      if (design) disposeTree(design);
      if (sidePlate) disposeTree(sidePlate);
      environment?.dispose();
      contactMat.map?.dispose(); contactMat.dispose(); shadowMat.dispose();
      renderer.dispose();
      el.remove();
    },
  };
}
