import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import { rig, setUI } from './store';

gsap.registerPlugin(ScrollTrigger);
if (import.meta.env.DEV) Object.assign(window, { __ST: ScrollTrigger });

export let lenis: Lenis | null = null;

export function initLenis() {
  if (lenis) return lenis;
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  lenis = new Lenis({ lerp: reduce ? 1 : 0.085, smoothWheel: !reduce, wheelMultiplier: 0.9 });
  lenis.on('scroll', ScrollTrigger.update);
  gsap.ticker.add((t) => lenis!.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
  lenis.stop();
  window.scrollTo(0, 0);
  return lenis;
}

export function scrollToId(id: string) {
  const el = document.getElementById(id);
  if (el && lenis) lenis.scrollTo(el, { offset: id === 'anatomy' ? 0 : 0, duration: 1.8 });
}

type V3 = { x: number; y: number; z: number };
type Key = { cam: V3; tgt: V3; fov: number; explode?: number; sayaOut?: number; sayaPark?: number; env?: number; spin?: number; bloom?: number; shift?: number };
const v = (x: number, y: number, z: number) => ({ x, y, z });

/** Camera / scene keyframes in sword space, one per story beat. */
export const KEYS: Record<string, Key> = {
  hero: { cam: v(0.0, 0.035, 1.38), tgt: v(0.0, 0.004, 0), fov: 30, explode: 0, sayaOut: 1, sayaPark: 0, env: 1, spin: 0, bloom: 0.25, shift: 0 },
  blade: { cam: v(0.02, 0.1, 0.5), tgt: v(0.15, 0.006, 0), fov: 26, shift: 0.17 },
  hamonA: { cam: v(-0.03, 0.004, 0.17), tgt: v(-0.01, -0.004, 0), fov: 22, shift: -0.17 },
  hamonB: { cam: v(0.15, 0.02, 0.17), tgt: v(0.17, 0.004, 0), fov: 22, shift: -0.17 },
  kissaki: { cam: v(0.33, 0.125, 0.24), tgt: v(0.44, 0.055, 0), fov: 26, spin: 0, shift: 0.18 },
  koshiraeA: { cam: v(-0.13, 0.085, 0.3), tgt: v(-0.35, -0.01, 0), fov: 26, shift: -0.16 },
  koshiraeB: { cam: v(-0.16, 0.045, 0.16), tgt: v(-0.246, -0.014, 0), fov: 26, shift: -0.16 },
  anatomy: { cam: v(0.0, 0.1, 1.3), tgt: v(0.0, 0.0, 0), fov: 30, explode: 0, sayaOut: 1, sayaPark: 0, shift: 0 },
  exploded: { cam: v(0.16, 0.36, 2.0), tgt: v(0.12, -0.035, 0), fov: 30, explode: 1, sayaOut: 0, sayaPark: 1, shift: 0.1 },
  sayaA: { cam: v(0.45, 0.3, 1.4), tgt: v(0.2, -0.02, 0), fov: 30, explode: 0, sayaOut: 0.9, sayaPark: 0, shift: -0.1 },
  saya: { cam: v(0.5, 0.36, 1.25), tgt: v(0.14, -0.02, 0), fov: 30, explode: 0, sayaOut: 0, sayaPark: 0, shift: -0.13 },
  collection: { cam: v(-0.02, 0.13, 0.66), tgt: v(-0.21, -0.012, 0), fov: 28, sayaOut: 0, spin: 0, shift: 0.16 },
  end: { cam: v(0.0, 0.08, 2.1), tgt: v(0.0, 0.0, 0), fov: 30, env: 0.35, bloom: 0.1, shift: 0 },
};

const SCALARS = ['fov', 'explode', 'sayaOut', 'sayaPark', 'env', 'spin', 'bloom', 'shift'] as const;
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Fill in any scalar a key does not mention from the previous key. */
function resolveKeys(order: string[]) {
  const out: Key[] = [];
  let prev: Key | null = null;
  for (const name of order) {
    const k = { ...KEYS[name] };
    if (prev) {
      for (const s of ['explode', 'sayaOut', 'sayaPark', 'env', 'spin', 'bloom', 'shift'] as const) if (k[s] === undefined) k[s] = prev[s];
    }
    out.push(k);
    prev = k;
  }
  return out;
}

/** Scroll choreography: each transition is scrubbed while its section scrolls in. */
export function buildStory() {
  const order = ['hero', 'blade', 'hamonA', 'hamonB', 'kissaki', 'koshiraeA', 'koshiraeB', 'anatomy', 'exploded', 'sayaA', 'saya', 'collection', 'end'];
  const K = resolveKeys(order);
  const idx = (n: string) => order.indexOf(n);
  type Seg = { i: number; st: ScrollTrigger; ease: (t: number) => number };
  const segs: Seg[] = [];
  const seg = (name: string, trigger: string, start: string, end: string, ease = 'power2.inOut') => {
    segs.push({ i: idx(name), st: ScrollTrigger.create({ trigger, start, end }), ease: gsap.parseEase(ease) });
  };
  seg('blade', '#blade', 'top bottom', 'top 15%');
  seg('hamonA', '#hamon', 'top bottom', 'top 20%');
  seg('hamonB', '#hamon', 'top 20%', 'bottom 60%', 'none');
  seg('kissaki', '#kissaki', 'top bottom', 'top 20%');
  seg('koshiraeA', '#koshirae', 'top bottom', 'top 20%');
  seg('koshiraeB', '#koshirae', 'top 20%', 'bottom 60%');
  seg('anatomy', '#anatomy', 'top bottom', 'top 30%');
  seg('exploded', '#exploded', 'top bottom', 'center center', 'power1.inOut');
  seg('sayaA', '#saya', 'top bottom', 'top 35%');
  seg('saya', '#saya', 'top 35%', 'center center');
  seg('collection', '#collection', 'top bottom', 'top 25%');
  seg('end', '#plates', 'top bottom', 'top top');

  // One deterministic writer: the segments are measured by ScrollTrigger and
  // blended in document order from a smoothed scroll position, so a fast jump
  // across many sections always lands on the right keyframe (independent
  // scrubbed timelines race each other when they all catch up at once).
  let sy = window.scrollY;
  const apply = (a: Key, b: Key, t: number) => {
    rig.cam.x = lerp(a.cam.x, b.cam.x, t);
    rig.cam.y = lerp(a.cam.y, b.cam.y, t);
    rig.cam.z = lerp(a.cam.z, b.cam.z, t);
    rig.tgt.x = lerp(a.tgt.x, b.tgt.x, t);
    rig.tgt.y = lerp(a.tgt.y, b.tgt.y, t);
    rig.tgt.z = lerp(a.tgt.z, b.tgt.z, t);
    for (const k of SCALARS) (rig as Record<string, unknown>)[k] = lerp(a[k] as number, b[k] as number, t);
  };
  gsap.ticker.add((_t, dtMs) => {
    sy += (window.scrollY - sy) * (1 - Math.exp(-(dtMs / 1000) * 3.2));
    apply(K[0], K[0], 0);
    for (const s of segs) {
      const span = Math.max(1, s.st.end - s.st.start);
      const p = Math.min(1, Math.max(0, (sy - s.st.start) / span));
      if (p <= 0) break;
      apply(K[s.i - 1], K[s.i], s.ease(p));
    }
  });

  ScrollTrigger.create({
    trigger: '#anatomy',
    start: 'top 30%',
    end: 'bottom 70%',
    onToggle: (self) => setUI({ explore: self.isActive, selected: null }),
  });
  for (const id of ['hero', 'blade', 'hamon', 'kissaki', 'koshirae', 'anatomy', 'exploded', 'saya', 'collection', 'plates', 'craft']) {
    ScrollTrigger.create({
      trigger: `#${id}`,
      start: 'top 55%',
      end: 'bottom 55%',
      onToggle: (self) => self.isActive && setUI({ section: id }),
    });
  }
  // text reveals
  gsap.utils.toArray<HTMLElement>('[data-reveal]').forEach((el) => {
    gsap.fromTo(
      el,
      { y: 36, opacity: 0, filter: 'blur(6px)' },
      {
        y: 0,
        opacity: 1,
        filter: 'blur(0px)',
        duration: 1.2,
        ease: 'expo.out',
        delay: Number(el.dataset.delay ?? 0),
        scrollTrigger: { trigger: el, start: 'top 85%', toggleActions: 'play none none reverse' },
      },
    );
  });
  ScrollTrigger.refresh();
}

/** The first five seconds: the blade emerges from darkness, revealed by a single
 *  travelling reflection while the camera orbits from behind the kissaki. */
export function playIntro(onDone: () => void) {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const H = KEYS.hero;
  if (reduce) {
    Object.assign(rig.cam, H.cam);
    Object.assign(rig.tgt, H.tgt);
    Object.assign(rig, { fov: H.fov, env: 1, key: 1, sweepGain: 0.3, sweep: 0 });
    onDone();
    return;
  }
  const tl = gsap.timeline({ onComplete: onDone });
  tl.to(rig, { sweepGain: 1, duration: 0.7, ease: 'power2.out' }, 0.15)
    .to(rig, { sweep: 1.5, duration: 2.8, ease: 'power2.inOut' }, 0.15)
    .to(rig.cam, {
      keyframes: [
        { x: 0.6, y: 0.085, z: 0.26, duration: 1.8, ease: 'sine.inOut' },
        { x: H.cam.x, y: H.cam.y, z: H.cam.z, duration: 2.4, ease: 'power3.inOut' },
      ],
    }, 0.25)
    .to(rig.tgt, { x: H.tgt.x, y: H.tgt.y, z: H.tgt.z, duration: 2.7, ease: 'power3.inOut' }, 1.6)
    .to(rig, { fov: H.fov, duration: 2.6, ease: 'power2.inOut' }, 1.5)
    .to(rig, { env: 1, duration: 2.4, ease: 'power2.inOut' }, 1.7)
    .to(rig, { key: 1, duration: 2, ease: 'power2.out' }, 2.5)
    .to(rig, { sweepGain: 0.38, duration: 1.4, ease: 'power1.out' }, 3.0)
    .add(() => {
      gsap.fromTo(rig, { sweep: 1.5 }, { sweep: -1.5, duration: 7.5, ease: 'sine.inOut', repeat: -1, yoyo: true });
    }, 4.4);
  return tl;
}
