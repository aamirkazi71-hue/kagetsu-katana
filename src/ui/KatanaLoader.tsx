import { useEffect, useMemo, useRef, useState } from 'react';
import gsap from 'gsap';
import { setUI, useUI } from '../store';

/* ---------------------------------------------------------------------------
 * Loading screen: a katana in its saya. As the scene loads, the scabbard slides
 * off along the blade's own curve, revealing the steel and its hamon. When
 * everything is ready the last of the saya is drawn off in one fast stroke,
 * a glint runs down the edge, and the screen dissolves into the 3D intro.
 * Drawn in SVG (viewBox 1000 × 230); all shapes follow one sori curve.
 * ------------------------------------------------------------------------- */

const X0 = 312; // blade base (hidden under the habaki)
const XT = 948; // kissaki tip
const L = XT - X0;
const K = 30; // kissaki length

const muneY = (x: number) => {
  const u = Math.max(0, (x - X0) / L);
  return 104 - 30 * u * u;
};
const bodyW = (x: number) => 15.5 - 5.5 * Math.min(1, Math.max(0, (x - X0) / L));
const bladeW = (x: number) => {
  const k = (x - (XT - K)) / K;
  const w = bodyW(x);
  return k > 0 ? w * Math.sqrt(Math.max(0, 1 - k * k)) : w;
};
const range = (a: number, b: number, step: number) => {
  const out: number[] = [];
  for (let x = a; step > 0 ? x <= b : x >= b; x += step) out.push(x);
  if (out[out.length - 1] !== b) out.push(b);
  return out;
};
const pts = (p: [number, number][]) => p.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(2)}`).join(' ');

// choji-midare hamon height (fraction of the blade width measured from the edge)
const HEADS = (() => {
  const out: [number, number, number][] = [];
  let c = X0 + 30;
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  while (c < XT - 40) {
    out.push([c, 0.1 + 0.16 * rnd(), 4 + 5 * rnd()]);
    c += 9 + 10 * rnd();
  }
  return out;
})();
const hamonFrac = (x: number) => {
  let h = 0;
  for (const [c, a, w] of HEADS) {
    const q = 1 - ((x - c) / w) ** 2;
    if (q > 0) h = Math.max(h, a * Math.sqrt(q));
  }
  const base = 0.33 + 0.04 * Math.sin(x / 37);
  const k = Math.min(1, Math.max(0, (x - (XT - 60)) / 50)); // calm boshi into the point
  return (base + h) * (1 - k) + 0.42 * k;
};

const BLADE = pts([
  ...range(X0, XT, 4).map((x) => [x, muneY(x)] as [number, number]),
  ...range(XT, X0, -4).map((x) => [x, muneY(x) + bladeW(x)] as [number, number]),
]) + ' Z';
const EDGE = pts(range(X0, XT, 4).map((x) => [x, muneY(x) + bladeW(x)] as [number, number]));
const SHINOGI = pts(range(X0 + 6, XT - 2, 4).map((x) => [x, muneY(x) + 0.3 * bladeW(x)] as [number, number]));
const MUNE = pts(range(X0, XT, 4).map((x) => [x, muneY(x) + 0.4] as [number, number]));
const HAMON_LINE = range(X0 + 12, XT - 3, 2).map((x) => [x, muneY(x) + bladeW(x) * (1 - hamonFrac(x))] as [number, number]);
const HAMON_FILL = pts([...HAMON_LINE, ...range(XT - 3, X0 + 12, -2).map((x) => [x, muneY(x) + bladeW(x) - 0.3] as [number, number])]) + ' Z';

// tsuka: kashira end at x=72, fuchi meets the tsuba at x=300
const yc = (x: number) => 112 - 10 * ((300 - x) / 228) ** 2;
const hh = (x: number) => 11.2 - 0.9 * Math.sin((Math.PI * (300 - x)) / 228);
const TSUKA = pts([
  ...range(86, 288, 4).map((x) => [x, yc(x) - hh(x)] as [number, number]),
  ...range(288, 86, -4).map((x) => [x, yc(x) + hh(x)] as [number, number]),
]) + ' Z';
const DIAMONDS = range(0, 8, 1).map((i) => {
  const x = 276 - i * 22.5;
  const y = yc(x);
  const h = hh(x) * 0.66;
  return `M${x - 7.6} ${y} L${x} ${y - h} L${x + 7.6} ${y} L${x} ${y + h} Z`;
});

function sayaPath(sx: number) {
  const LS = L + 40;
  const top = (x: number) => muneY(x) - 4.6;
  const bot = (x: number) => muneY(x) + bodyW(Math.min(x, XT)) + 4.6;
  const end = sx + LS;
  const capR = 7;
  const main = pts([
    ...range(sx, end - capR, 6).map((x) => [x, top(x)] as [number, number]),
    ...range(0, 8, 1).map((i) => {
      const a = -Math.PI / 2 + (Math.PI * i) / 8;
      const xm = end - capR;
      const mid = (top(xm) + bot(xm)) / 2;
      const half = (bot(xm) - top(xm)) / 2;
      return [xm + capR * Math.cos(a), mid + half * Math.sin(a)] as [number, number];
    }),
    ...range(end - capR, sx, -6).map((x) => [x, bot(x)] as [number, number]),
  ]) + ' Z';
  const band = (a: number, b: number) =>
    pts([
      ...range(a, b, 2).map((x) => [x, top(x) - 0.4] as [number, number]),
      ...range(b, a, -2).map((x) => [x, bot(x) + 0.4] as [number, number]),
    ]) + ' Z';
  const sheen = pts(range(sx + 16, end - 20, 6).map((x) => [x, top(x) + 2.4] as [number, number]));
  const flecks = [0.12, 0.21, 0.33, 0.38, 0.47, 0.58, 0.66, 0.74, 0.83, 0.91].map((f, i) => {
    const x = sx + 16 + f * (LS - 40);
    return [x, top(x) + (0.25 + 0.5 * ((i * 37) % 10) / 10) * (bot(x) - top(x)), 0.45 + (i % 3) * 0.2] as const;
  });
  const kx = sx + 70;
  return {
    main,
    koiguchi: band(sx, sx + 13),
    kojiri: band(end - 22, end - capR),
    sheen,
    flecks,
    kurikata: `M${kx} ${bot(kx) - 1} q 0 6 6 6 h 10 q 6 0 6 -6 Z`,
  };
}

export function KatanaLoader() {
  const progress = useUI((s) => s.progress);
  const loaded = useUI((s) => s.loaded);
  const root = useRef<HTMLDivElement>(null);
  const flash = useRef<SVGPathElement>(null);
  const sayaRef = useRef<SVGGElement>(null);
  const streak = useRef<HTMLDivElement>(null);
  const shown = useRef(0);
  const exit = useRef<{ p: number } | null>(null);
  const [p, setP] = useState(0);
  const [phase, setPhase] = useState<'loading' | 'drawing' | 'drawn'>('loading');
  const reduce = useMemo(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches, []);

  // ease the saya towards the load progress (held back from the end for the final draw)
  useEffect(() => {
    let raf = 0;
    const tick = () => {
      if (root.current?.style.display === 'none') return;
      if (exit.current) {
        setP(exit.current.p);
      } else {
        const target = Math.min(0.86, (progress / 100) * 0.86);
        shown.current += (target - shown.current) * 0.06;
        setP(shown.current);
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [progress]);

  useEffect(() => {
    if (!loaded || exit.current) return;
    const done = () => {
      setUI({ loaderDone: true });
      if (root.current) root.current.style.display = 'none';
    };
    if (reduce) {
      gsap.to(root.current, { opacity: 0, duration: 0.4, onComplete: done });
      return;
    }
    exit.current = { p: shown.current };
    setPhase('drawing');
    const tl = gsap.timeline();
    tl.to(exit.current, { p: 1.75, duration: 0.85, ease: 'power4.in' })
      .to(sayaRef.current, { opacity: 0, duration: 0.25, ease: 'power1.in' }, 0.55)
      .add(() => setPhase('drawn'))
      .fromTo(flash.current, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.45, ease: 'power2.out' }, '-=0.05')
      .fromTo(flash.current, { opacity: 1 }, { opacity: 0, duration: 0.6, ease: 'power1.in' }, '>-0.1')
      .fromTo(streak.current, { scaleX: 0, opacity: 0.9 }, { scaleX: 1, opacity: 0, duration: 0.7, ease: 'expo.out' }, '<-0.5')
      .to(root.current, { opacity: 0, duration: 0.9, ease: 'power2.inOut', onComplete: done }, '+=0.15');
    return () => {
      tl.kill();
    };
  }, [loaded, reduce]);

  const sx = X0 + 15 + p * (L + 120);
  const s = sayaPath(sx);
  const pct = Math.round(phase === 'loading' ? Math.min(99, progress) : 100);

  const sword = (reflection: boolean) => (
    <>
      {/* blade */}
      <g clipPath="url(#kl-blade)">
        <path d={BLADE} fill="url(#kl-steel)" />
        <path d={HAMON_FILL} fill="#f4f1ea" opacity="0.5" filter="url(#kl-mist)" />
        <polyline points={HAMON_LINE.map(([x, y]) => `${x},${y}`).join(' ')} fill="none" stroke="#fffdf6" strokeWidth="0.7" opacity="0.65" filter="url(#kl-mist-s)" />
        <rect className="kl-glint" x="-60" y="40" width="70" height="120" fill="url(#kl-glint)" />
      </g>
      <path d={SHINOGI} fill="none" stroke="#ffffff" strokeOpacity="0.35" strokeWidth="0.5" />
      <path d={MUNE} fill="none" stroke="#ffffff" strokeOpacity="0.55" strokeWidth="0.6" />
      <path d={EDGE} fill="none" stroke="#ffffff" strokeOpacity="0.7" strokeWidth="0.55" />
      <path ref={reflection ? undefined : flash} d={EDGE} pathLength={1} fill="none" stroke="#ffffff" strokeWidth="2.2" strokeDasharray="1" strokeDashoffset="1" filter="url(#kl-glow)" opacity="0" />
      {/* tsuka */}
      <path d={TSUKA} fill="#161c30" />
      {DIAMONDS.map((d, i) => (
        <g key={i}>
          <path d={d} fill="url(#kl-same)" />
          <path d={d} fill="none" stroke="#2f3a62" strokeWidth="0.9" />
        </g>
      ))}
      <path d={TSUKA} fill="url(#kl-roundY)" />
      <circle cx="187" cy={yc(187) - 1} r="2.4" fill="#c8a465" />
      <rect x="72" y={yc(79) - 12} width="15" height="24" rx="7" fill="#1a1820" stroke="#8a7048" strokeWidth="0.5" />
      <circle cx="80" cy={yc(80)} r="1.6" fill="none" stroke="#c8a465" strokeWidth="0.7" />
      <rect x="286" y={yc(293) - 12.4} width="13" height="24.8" fill="#1d1a24" stroke="#8a7048" strokeWidth="0.5" />
      {/* seppa, tsuba, habaki */}
      <rect x="299" y="88" width="1.8" height="47" fill="#c8a465" />
      <ellipse cx="305" cy="111.5" rx="5.6" ry="33" fill="url(#kl-iron)" stroke="#b89254" strokeWidth="0.6" />
      <path d="M303.5 88 q 3 4 0 8" fill="none" stroke="#b89254" strokeWidth="0.6" opacity="0.8" />
      <rect x="309.4" y="88" width="1.8" height="47" fill="#c8a465" />
      <path d={`M311 ${muneY(311) - 2.6} L327 ${muneY(327) - 2.3} L327 ${muneY(327) + bladeW(327) + 2.3} L311 ${muneY(311) + bladeW(311) + 2.6} Z`} fill="url(#kl-gold)" />
      <path d={`M311 ${muneY(311) - 2.6} L327 ${muneY(327) - 2.3} L327 ${muneY(327) + bladeW(327) + 2.3} L311 ${muneY(311) + bladeW(311) + 2.6} Z`} fill="url(#kl-hatch)" opacity="0.35" />
      {/* saya */}
      <g ref={reflection ? undefined : sayaRef}>
        <path d={s.main} fill="url(#kl-lacquer)" />
        <path d={s.sheen} fill="none" stroke="#ffffff" strokeOpacity="0.28" strokeWidth="0.8" />
        {s.flecks.map(([x, y, r], i) => (
          <circle key={i} cx={x} cy={y} r={r} fill="#d9b46a" opacity="0.75" />
        ))}
        <path d={s.koiguchi} fill="url(#kl-horn)" />
        <path d={s.kojiri} fill="url(#kl-horn)" />
        <path d={s.kurikata} fill="url(#kl-horn)" />
      </g>
    </>
  );

  return (
    <div ref={root} className="fixed inset-0 z-[70] overflow-hidden bg-ink" role="status" aria-live="polite" aria-label={`Loading the katana, ${pct}%`}>
      <style>{`
        .kl-glint { animation: kl-glint 2.6s cubic-bezier(.45,0,.2,1) infinite; }
        @keyframes kl-glint { 0% { transform: translateX(280px) skewX(-24deg); } 100% { transform: translateX(1020px) skewX(-24deg); } }
        @media (prefers-reduced-motion: reduce) { .kl-glint { animation: none; } }
      `}</style>
      <div className="absolute inset-0 bg-[radial-gradient(60%_45%_at_50%_50%,rgba(195,160,106,0.07),transparent_70%)]" />
      <div className="relative flex h-full flex-col items-center justify-center px-4">
        <div className="flex flex-col items-center gap-2 portrait:max-sm:absolute portrait:max-sm:top-[8svh]">
          <span className="font-jp text-3xl text-bone/90 md:text-4xl">影月</span>
          <span className="font-display text-[13px] tracking-[0.55em] text-bone/60">KAGETSU</span>
        </div>

        <div className="relative mt-6 w-[min(1480px,98vw)] md:mt-8 portrait:max-sm:mt-0 portrait:max-sm:w-[64svh] portrait:max-sm:translate-y-[3svh] portrait:max-sm:max-w-none portrait:max-sm:shrink-0 portrait:max-sm:-rotate-90">
          <div ref={streak} className="pointer-events-none absolute left-0 right-0 top-[47%] h-px origin-left bg-gradient-to-r from-transparent via-white to-transparent opacity-0 shadow-[0_0_18px_4px_rgba(255,255,255,0.35)]" />
          <svg viewBox="0 0 1000 230" className="block w-full overflow-visible" aria-hidden>
            <defs>
              <clipPath id="kl-blade">
                <path d={BLADE} />
              </clipPath>
              <linearGradient id="kl-steel" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#d7d9dd" />
                <stop offset="0.28" stopColor="#5c6066" />
                <stop offset="0.3" stopColor="#9da1a8" />
                <stop offset="0.62" stopColor="#2a2d32" />
                <stop offset="1" stopColor="#8b8f96" />
              </linearGradient>
              <linearGradient id="kl-glint" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stopColor="#fff" stopOpacity="0" />
                <stop offset="0.5" stopColor="#fff" stopOpacity="0.85" />
                <stop offset="1" stopColor="#fff" stopOpacity="0" />
              </linearGradient>
              <linearGradient id="kl-lacquer" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#2a2220" />
                <stop offset="0.18" stopColor="#0c0909" />
                <stop offset="0.7" stopColor="#060505" />
                <stop offset="1" stopColor="#1b1514" />
              </linearGradient>
              <linearGradient id="kl-horn" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#4a3c33" />
                <stop offset="0.5" stopColor="#16110e" />
                <stop offset="1" stopColor="#2c231d" />
              </linearGradient>
              <linearGradient id="kl-gold" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#f3d79a" />
                <stop offset="0.45" stopColor="#b88c45" />
                <stop offset="1" stopColor="#6e5126" />
              </linearGradient>
              <linearGradient id="kl-iron" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stopColor="#3a3632" />
                <stop offset="0.5" stopColor="#17151a" />
                <stop offset="1" stopColor="#2b2722" />
              </linearGradient>
              <linearGradient id="kl-roundY" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#ffffff" stopOpacity="0.16" />
                <stop offset="0.35" stopColor="#ffffff" stopOpacity="0" />
                <stop offset="0.8" stopColor="#000000" stopOpacity="0.25" />
                <stop offset="1" stopColor="#000000" stopOpacity="0.5" />
              </linearGradient>
              <pattern id="kl-same" width="3" height="3" patternUnits="userSpaceOnUse">
                <rect width="3" height="3" fill="#b9b19c" />
                <circle cx="1.5" cy="1.5" r="1.05" fill="#ece5d2" />
              </pattern>
              <pattern id="kl-hatch" width="2.2" height="2.2" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
                <rect width="0.6" height="2.2" fill="#4b3410" />
              </pattern>
              <filter id="kl-mist" x="-5%" y="-50%" width="110%" height="200%">
                <feGaussianBlur stdDeviation="1.1" />
              </filter>
              <filter id="kl-mist-s">
                <feGaussianBlur stdDeviation="0.35" />
              </filter>
              <filter id="kl-glow" x="-10%" y="-200%" width="120%" height="500%">
                <feGaussianBlur stdDeviation="1.6" result="b" />
                <feMerge>
                  <feMergeNode in="b" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
              <linearGradient id="kl-fade" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#fff" stopOpacity="0.16" />
                <stop offset="0.45" stopColor="#fff" stopOpacity="0" />
              </linearGradient>
              <mask id="kl-reflect-mask" maskUnits="userSpaceOnUse" x="0" y="130" width="1000" height="100">
                <rect x="0" y="130" width="1000" height="100" fill="url(#kl-fade)" />
              </mask>
            </defs>
            {/* faint reflection on a black floor */}
            <g mask="url(#kl-reflect-mask)" className="portrait:max-sm:hidden">
              <g transform="translate(0 262) scale(1 -1)">{sword(true)}</g>
            </g>
            {sword(false)}
          </svg>
        </div>

        <div className="mt-4 flex w-[min(1480px,98vw)] items-end justify-between px-[8%] md:mt-6 portrait:max-sm:absolute portrait:max-sm:bottom-[6svh]">
          <span className="eyebrow !text-[0.6rem] md:!text-[0.68rem]">
            {phase === 'loading' ? 'Drawing the blade' : (
              <>
                <span className="font-jp normal-case tracking-normal text-bone/80">抜刀</span> · Battō
              </>
            )}
          </span>
          <span className="font-display text-4xl font-light lining-nums tabular-nums leading-none text-bone md:text-6xl">
            {pct}
            <span className="ml-1 text-base text-bone/50 md:text-xl">%</span>
          </span>
        </div>
      </div>
    </div>
  );
}
