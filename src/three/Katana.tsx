import { useEffect, useMemo } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { rig, useUI, type Variant } from '../store';
import { EXPLODE, EXPLODE_ORDER } from '../data/parts';

const BASE = import.meta.env.BASE_URL;
export const MODEL_URL = { high: `${BASE}models/katana_high.glb`, low: `${BASE}models/katana_low.glb` } as const;
/** Shift so the sword's centre (kashira end to kissaki) sits on the origin. */
export const SWORD_OFFSET = -0.24;

let ktx2: KTX2Loader | null = null;
export function getKTX2(gl: THREE.WebGLRenderer) {
  if (!ktx2) ktx2 = new KTX2Loader().setTranscoderPath(`${BASE}basis/`).detectSupport(gl);
  return ktx2;
}

/** Colour multipliers relative to the authored textures (indigo silk, black urushi). */
const VARIANTS: Record<Variant, { ito: [number, number, number]; saya: [number, number, number] | null }> = {
  yoru: { ito: [1, 1, 1], saya: null },
  akane: { ito: [5.2, 0.42, 0.2], saya: [0.07, 0.0055, 0.004] },
  kohaku: { ito: [3.6, 1.5, 0.22], saya: [0.05, 0.018, 0.0055] },
};

type KState = {
  root: THREE.Object3D;
  nodes: Record<string, THREE.Object3D>;
  base: Record<string, THREE.Vector3>;
  mats: Record<string, THREE.MeshPhysicalMaterial>;
  sayaMap: THREE.Texture | null;
};
/** Per-asset state, built once. The model remounts when the LOD set changes and
 *  must not re-capture its rest pose while parts are exploded or the saya is out. */
const STATE = new WeakMap<object, KState>();

const ease = (t: number) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * t * (t * (t * 6 - 15) + 10));

export function useKatana(url: string) {
  const gl = useThree((s) => s.gl);
  return useGLTF(url, false, true, (loader) => {
    (loader as unknown as GLTFLoader).setKTX2Loader(getKTX2(gl));
  });
}

export function KatanaModel({ url, onReady }: { url: string; onReady?: (root: THREE.Object3D) => void }) {
  const gltf = useKatana(url);
  const gl = useThree((s) => s.gl);
  const variant = useUI((s) => s.variant);

  const st = useMemo(() => {
    const cached = STATE.get(gltf);
    if (cached) return cached;
    const root = gltf.scene;
    const nodes: Record<string, THREE.Object3D> = {};
    const base: Record<string, THREE.Vector3> = {};
    const mats: Record<string, THREE.MeshPhysicalMaterial> = {};
    const maxAniso = gl.capabilities.getMaxAnisotropy();
    root.traverse((o) => {
      nodes[o.name] = o;
      base[o.name] = o.position.clone();
      const m = o as THREE.Mesh;
      if (m.isMesh) {
        m.frustumCulled = true;
        const list = Array.isArray(m.material) ? m.material : [m.material];
        for (const mat of list) {
          const pm = mat as THREE.MeshPhysicalMaterial;
          mats[pm.name] = pm;
          for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap'] as const) {
            const t = pm[k];
            if (t) t.anisotropy = maxAniso;
          }
          pm.envMapIntensity = 1;
        }
      }
    });
    // per-material tuning for the real-time studio
    const blade = mats['M_Blade_Tamahagane'];
    if (blade) blade.envMapIntensity = 1.15;
    const ito = mats['M_Ito_Silk'];
    if (ito) ito.envMapIntensity = 0.55;
    const same = mats['M_Samegawa'];
    if (same) same.envMapIntensity = 0.8;
    const saya = mats['M_Saya_Urushi'];
    // urushi under a clear coat: keep the base layer tight so the coat reads as black glass
    if (saya) saya.roughness = 0.55;
    const horn = mats['M_Buffalo_Horn'];
    if (horn) horn.envMapIntensity = 0.6;
    const out: KState = { root, nodes, base, mats, sayaMap: saya?.map ?? null };
    STATE.set(gltf, out);
    return out;
  }, [gltf, gl]);

  useEffect(() => onReady?.(st.root), [st, onReady]);

  useEffect(() => {
    const v = VARIANTS[variant];
    const ito = st.mats['M_Ito_Silk'];
    if (ito) ito.color.setRGB(...v.ito);
    const saya = st.mats['M_Saya_Urushi'];
    if (saya) {
      if (v.saya) {
        saya.map = null;
        saya.color.setRGB(...v.saya);
      } else {
        saya.map = st.sayaMap;
        saya.color.setRGB(1, 1, 1);
      }
      saya.needsUpdate = true;
    }
  }, [variant, st]);

  useFrame(() => {
    const { nodes, base } = st;
    const n = EXPLODE_ORDER.length;
    // staggered, eased per-component progress driven by the GSAP scroll timeline
    EXPLODE_ORDER.forEach((name, i) => {
      const node = nodes[name];
      const off = EXPLODE[name];
      if (!node || !off) return;
      const p = ease((rig.explode * (1 + 0.035 * n) - 0.035 * i) / 1.0);
      node.position.set(base[name].x + off[0] * p, base[name].y + off[1] * p, base[name].z + off[2] * p);
    });
    const saya = nodes['Saya'];
    if (saya) {
      const s = rig.sayaOut;
      const park = ease(rig.sayaPark);
      saya.position.x = base['Saya'].x + ease(s) * 1.05;
      saya.position.y = base['Saya'].y - 0.14 * park;
      saya.visible = s < 0.985 || park > 0.01;
    }
  });

  return <primitive object={st.root} />;
}

