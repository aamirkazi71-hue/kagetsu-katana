import { useSyncExternalStore } from 'react';

/** Values tweened by GSAP and read every frame by the 3D scene.
 *  Camera keyframes live in "sword space": the sword runs along +X with its
 *  centre near the origin, the mune up (+Y) and the ura face towards +Z. */
export const rig = {
  cam: { x: 0.82, y: 0.11, z: -0.32 },
  tgt: { x: 0.47, y: 0.062, z: 0 },
  fov: 24,
  env: 0, // environment (studio) intensity
  key: 0, // direct key light
  sweep: -1.6, // x of the travelling reflection strip
  sweepGain: 0, // its intensity
  explode: 0,
  sayaOut: 1, // 0 = sheathed, 1 = drawn away & hidden
  sayaPark: 0, // 1 = lowered beneath the sword (exploded view)
  spin: 0, // slow turntable around the sword axis (radians)
  bloom: 0.25,
  shift: 0, // horizontal framing offset (fraction of the viewport), keeps the sword clear of the copy
};

export type Quality = 'high' | 'low';
export type Variant = 'yoru' | 'akane' | 'kohaku';

type UI = {
  loaded: boolean;
  progress: number;
  introDone: boolean;
  explore: boolean;
  selected: string | null;
  variant: Variant;
  quality: Quality;
  highReady: boolean; // detail LOD downloaded, textures uploaded
  loaderDone: boolean; // the drawn-katana loading screen has dissolved
  section: string;
};

let ui: UI = {
  loaded: false,
  progress: 0,
  introDone: false,
  explore: false,
  selected: null,
  variant: 'yoru',
  quality: 'high',
  highReady: false,
  loaderDone: false,
  section: 'hero',
};
const listeners = new Set<() => void>();

export function setUI(patch: Partial<UI>) {
  let changed = false;
  for (const k in patch) {
    const key = k as keyof UI;
    if (ui[key] !== patch[key]) changed = true;
  }
  if (!changed) return;
  ui = { ...ui, ...patch };
  listeners.forEach((l) => l());
}
export const getUI = () => ui;
const subscribe = (l: () => void) => {
  listeners.add(l);
  return () => listeners.delete(l);
};
export function useUI<T>(sel: (s: UI) => T): T {
  return useSyncExternalStore(subscribe, () => sel(ui), () => sel(ui));
}

/** Pick the LOD set for this device. Low-end / small screens never download the
 *  15 MB master-detail asset. */
export function detectQuality(): Quality {
  const url = new URL(window.location.href);
  const q = url.searchParams.get('q');
  if (q === 'low' || q === 'high') return q;
  const mem = (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 8;
  const cores = navigator.hardwareConcurrency ?? 8;
  const small = Math.min(window.innerWidth, window.innerHeight) < 600;
  const coarse = window.matchMedia('(pointer: coarse)').matches;
  if (mem <= 4 || cores <= 4 || (small && coarse)) return 'low';
  return 'high';
}
