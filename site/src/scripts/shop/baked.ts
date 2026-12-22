// The shop interior: modelled in Blender, with its lighting path-traced ahead of time and stored in
// the model (vertex colours on the food, light maps on the walls and furniture). At run time only
// the reflections are live, so it stays cheap to draw.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { HDRLoader } from "three/addons/loaders/HDRLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

/** Brightest radiance the bakes can hold; must match RANGE in blender/scripts/export_web.py */
const RANGE = "4.0";

type Kind = "surface" | "food" | "icing" | "scan" | "floor";
const GLOSS: Record<string, number> = { back: 0.62, sides: 0.65, menu: 0.6, case: 0.34, fridge: 0.42, counter: 0.42, props: 0.45, floor: 0.3 };

const VERTEX_LIT = new Set<Kind>(["food", "icing", "scan"]);

const COLOUR: Record<Kind, string> = {
  surface: `diffuseColor.rgb *= ${RANGE};`,
  // food carries sqrt(light) in the vertex colour and its roughness in the alpha
  food: `diffuseColor.rgb = vColor.rgb * vColor.rgb * ${RANGE}; bakedRough = vColor.a;`,
  // the display cakes also get faint spatula drag marks round the sides
  icing: `diffuseColor.rgb = vColor.rgb * vColor.rgb * ${RANGE}; bakedRough = vColor.a;
    float drag = shopNoise(vShopPos * vec3(14.0, 230.0, 14.0)) + 0.5 * shopNoise(vShopPos * vec3(40.0, 610.0, 40.0));
    diffuseColor.rgb *= 0.93 + 0.095 * drag; bakedRough += 0.12 * (drag - 0.75);`,
  scan: `diffuseColor.rgb *= vColor.rgb * vColor.rgb * ${RANGE}; bakedRough = vColor.a;`,
  // crisp checker drawn in the shader, multiplied by the light map
  floor: `
    diffuseColor.rgb *= ${RANGE};
    vec2 cell = vShopPos.xz / 0.3;
    vec2 w = max(fwidth(cell), 1e-4);
    vec2 tri = abs(fract(cell * 0.5 + 0.25) - 0.5) * 2.0 - 0.5;
    vec2 s = clamp(tri / w, -1.0, 1.0);
    float light = 0.5 - 0.5 * s.x * s.y;
    vec2 edge = abs(fract(cell - 0.5) - 0.5);
    vec2 g = smoothstep(vec2(0.006) + w, vec2(0.003), edge);
    vec3 tile = mix(vec3(0.0083, 0.0083, 0.0078), vec3(0.815, 0.783, 0.687), light);
    diffuseColor.rgb *= mix(tile, vec3(0.12, 0.115, 0.1), max(g.x, g.y) * 0.55);`,
};

function bakedMaterial(kind: Kind, src: THREE.MeshStandardMaterial, name: string): THREE.Material {
  const m = new THREE.MeshStandardMaterial({
    map: src.map, vertexColors: VERTEX_LIT.has(kind), roughness: GLOSS[name] ?? 0.5, metalness: 0, envMapIntensity: name === "floor" ? 0.9 : 0.8,
  });
  if (name === "leaf") { m.alphaTest = 0.5; m.side = THREE.DoubleSide; }
  if (m.map) m.map.anisotropy = 8;
  m.customProgramCacheKey = () => `baked-${kind}`;
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vShopPos;")
      .replace("#include <project_vertex>", "#include <project_vertex>\nvShopPos = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    s.fragmentShader = s.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vShopPos;\nfloat bakedRough = -1.0;" + (kind === "icing" ? NOISE : ""))
      .replace("#include <color_fragment>", COLOUR[kind])
      .replace("#include <roughnessmap_fragment>", "float roughnessFactor = bakedRough < 0.0 ? roughness : bakedRough;")
      // the diffuse light is already in the colour; reflections fade out where the bake is dark
      .replace("vec3 totalDiffuse = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;", "vec3 totalDiffuse = diffuseColor.rgb;")
      .replace("vec3 totalSpecular = reflectedLight.directSpecular + reflectedLight.indirectSpecular;",
        `vec3 totalSpecular = reflectedLight.indirectSpecular * ${VERTEX_LIT.has(kind) ? "clamp(dot(diffuseColor.rgb, vec3(0.4)) * 5.0, 0.0, 1.0)" : "1.0"};${VERTEX_LIT.has(kind) ? GLINT : kind === "surface" ? SHEEN_CAP : ""}`);
  };
  return m;
}

// The room is captured from one point, so shallow reflections can show light a surface never gets.
// Keep them in proportion to the light that does reach it.
const SHEEN_CAP = `
    totalSpecular = min(totalSpecular, vec3(0.015 + 0.6 * dot(diffuseColor.rgb, vec3(0.3, 0.5, 0.2))));`;

// The LED strip above and in front of each shelf, as a highlight on icing, glaze and fruit
const GLINT = `
    vec3 lampDir = normalize((viewMatrix * vec4(0.12, 0.78, 0.6, 0.0)).xyz);
    float facing = max(dot(normal, normalize(lampDir + normalize(vViewPosition))), 0.0);
    float gloss = 1.0 - clamp(bakedRough, 0.0, 1.0);
    totalSpecular += pow(facing, mix(14.0, 160.0, gloss * gloss)) * gloss * 0.6 * dot(diffuseColor.rgb, vec3(0.2, 0.6, 0.2)) + pow(facing, 90.0) * gloss * 0.05;`;

const NOISE = `
float shopHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float shopNoise(vec3 x) {
  vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(shopHash(i), shopHash(i + vec3(1,0,0)), f.x), mix(shopHash(i + vec3(0,1,0)), shopHash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(shopHash(i + vec3(0,0,1)), shopHash(i + vec3(1,0,1)), f.x), mix(shopHash(i + vec3(0,1,1)), shopHash(i + vec3(1,1,1)), f.x), f.y), f.z);
}`;

/** Clear glass and plastic: adds its reflection and hides nothing */
function glassMaterial(roughness: number, strength: number, side: THREE.Side) {
  return new THREE.MeshStandardMaterial({
    color: 0x000000, roughness, metalness: 0, envMapIntensity: strength,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side,
  });
}

export interface ShopModel {
  room: THREE.Group;
  /** Display cakes in the cabinet, each with userData.label */
  cakes: THREE.Object3D[];
  environment: THREE.Texture;
}

export async function loadShop(renderer: THREE.WebGLRenderer, lite = false): Promise<ShopModel> {
  const [gltf, hdr] = await Promise.all([
    new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(lite ? "/shop/shop-lite.glb" : "/shop/shop.glb"),
    new HDRLoader().loadAsync("/shop/room.hdr"),
  ]);
  // cap the window so its reflection doesn't burn through everything glossy
  const px = hdr.image.data as Uint16Array, cap = THREE.DataUtils.toHalfFloat(4);
  for (let i = 0; i < px.length; i++) if (i % 4 !== 3 && px[i] > cap) px[i] = cap;
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  const pmrem = new THREE.PMREMGenerator(renderer);
  const environment = pmrem.fromEquirectangular(hdr).texture;
  hdr.dispose(); pmrem.dispose();

  const made = new Map<string, THREE.Material>();
  const cakes: THREE.Object3D[] = [];
  gltf.scene.traverse((o) => {
    if (o.userData.label) cakes.push(o);
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const src = mesh.material as THREE.MeshStandardMaterial;
    const name = src.name.split(".")[0];
    const key = `${name}|${src.map?.uuid ?? ""}`;
    let m = made.get(key);
    if (!m) {
      m = name === "pane" ? glassMaterial(0.12, 0.14, THREE.DoubleSide) : name === "acrylic" ? glassMaterial(0.08, 0.12, THREE.FrontSide) : name === "clear" ? glassMaterial(0.14, 0.45, THREE.FrontSide)
        : bakedMaterial(name === "food" || name === "icing" ? name : name === "scan" || name === "leaf" ? "scan" : name === "floor" ? "floor" : "surface", src, name);
      // envMapIntensity only counts when the map is on the material, not just on the scene
      (m as THREE.MeshStandardMaterial).envMap = environment;
      made.set(key, m);
    }
    mesh.material = m;
    if (name === "clear" || name === "acrylic") mesh.renderOrder = 1;
    if (name === "pane") mesh.renderOrder = 2;
    mesh.updateMatrix();
    mesh.matrixAutoUpdate = false; // nothing in the room moves
  });
  return { room: gltf.scene, cakes, environment };
}
