// Hero scene: a photogrammetry scan of a real four-tier wedding cake.
// Model: "4-Tiered Wedding Cake (Scaniverse)" by JFN, CC BY 4.0, modified (tablecloth removed, compressed).
// The scan carries its own photographed lighting, so it renders unlit; we only add a soft contact shadow.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

export interface CakeController {
  /** 0 = whole cake in view, 1 = close-up on the sugar flowers */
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
  modelUrl?: string;
}

function shadowTexture() {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d")!;
  const grad = g.createRadialGradient(128, 128, 10, 128, 128, 128);
  grad.addColorStop(0, "rgba(46,28,19,0.42)");
  grad.addColorStop(0.45, "rgba(46,28,19,0.18)");
  grad.addColorStop(1, "rgba(46,28,19,0)");
  g.fillStyle = grad;
  g.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function createCake(container: HTMLElement, opts: Options = {}): CakeController {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: !!opts.still });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, opts.still ? 2 : 1.75));
  renderer.setClearColor(0x000000, 0);
  renderer.domElement.setAttribute("aria-hidden", "true");
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(24, 1, 0.05, 50);

  const root = new THREE.Group();
  scene.add(root);

  const shadow = new THREE.Mesh(
    new THREE.PlaneGeometry(1.25, 1.25),
    new THREE.MeshBasicMaterial({ map: shadowTexture(), transparent: true, depthWrite: false }),
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = 0.001;
  scene.add(shadow);

  // Camera path: wide shot of the whole cake → close on the second-tier flowers
  const wide = { pos: new THREE.Vector3(0, 0.62, 3.35), look: new THREE.Vector3(0, 0.47, 0) };
  const close = { pos: new THREE.Vector3(0.04, 0.7, 2.55), look: new THREE.Vector3(0, 0.64, 0) }; // a gentle push-in: closer shows the limits of the scan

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
    root.rotation.y = angle + e * 1.1 + pointer.x * 0.15;
    root.rotation.x = pointer.y * 0.03;
    tmpPos.lerpVectors(wide.pos, close.pos, e);
    tmpLook.lerpVectors(wide.look, close.look, e);
    camera.position.copy(tmpPos);
    camera.lookAt(tmpLook);
    shadow.material.opacity = 1 - e * 0.3;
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
    angle += dt * 0.16; // a slow turn, like a cake on a turntable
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

  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const ready = loader.loadAsync(opts.modelUrl ?? "/models/wedding-cake.glb").then((gltf) => {
    gltf.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) {
        const mat = m.material as THREE.MeshBasicMaterial;
        if (mat.map) { mat.map.anisotropy = renderer.capabilities.getMaxAnisotropy(); mat.map.needsUpdate = true; }
      }
    });
    root.add(gltf.scene);
    renderOnce();
  });

  return {
    ready,
    setOpen(a) { open = a; if (!active) renderOnce(); },
    onLabels() { /* the scan has no layers to label */ },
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
        if (m.isMesh) {
          m.geometry.dispose();
          const mat = m.material as THREE.MeshBasicMaterial;
          mat.map?.dispose();
          mat.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
