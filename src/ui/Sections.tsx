import type { ReactNode } from 'react';
import { setUI, useUI, type Variant } from '../store';
import { PARTS } from '../data/parts';
import { scrollToId } from '../scroll';

function Chapter({ n, kanji, label }: { n: string; kanji: string; label: string }) {
  return (
    <div className="flex items-center gap-4" data-reveal>
      <span className="font-display text-sm italic text-gold">{n}</span>
      <span className="h-px w-10 bg-bone/25" />
      <span className="eyebrow">{label}</span>
      <span className="font-jp text-sm text-bone/50">{kanji}</span>
    </div>
  );
}

function Copy({ side = 'left', children, className = '' }: { side?: 'left' | 'right'; children: ReactNode; className?: string }) {
  return (
    <div
      className={`pointer-events-auto relative w-full max-w-[460px] ${side === 'right' ? 'md:ml-auto' : ''} ${className}`}
    >
      <div className="absolute -inset-x-16 -inset-y-20 -z-10 bg-[radial-gradient(closest-side,rgba(6,6,7,0.82),rgba(6,6,7,0.55)_55%,transparent)]" />
      {children}
    </div>
  );
}

function Stat({ k, v }: { k: string; v: string }) {
  return (
    <div className="border-t border-bone/12 pt-3" data-reveal>
      <div className="eyebrow !text-[0.58rem]">{k}</div>
      <div className="mt-1 font-display text-2xl font-light text-bone">{v}</div>
    </div>
  );
}

export function Hero() {
  const introDone = useUI((s) => s.introDone);
  const title = 'The Shadow Moon';
  return (
    <section id="hero" className="relative h-[100svh]">
      <div className="pointer-events-none absolute inset-x-0 bottom-[12vh] mx-auto flex max-w-[1600px] flex-col items-start px-4 md:bottom-[14vh] md:px-10">
        <p className={`eyebrow transition-all duration-[1600ms] ${introDone ? 'opacity-100' : 'translate-y-3 opacity-0'}`}>
          Shinogi-zukuri katana · Choji-midare hamon
        </p>
        <h1 className="mt-4 font-display text-[13vw] font-light leading-[0.9] tracking-[-0.01em] text-bone md:text-[7.2vw]" aria-label={title}>
          {title.split(' ').map((word, w, words) => {
            const offset = words.slice(0, w).join(' ').length + (w ? 1 : 0);
            return (
              <span key={w} className="inline-block whitespace-nowrap" aria-hidden>
                {word.split('').map((c, i) => (
                  <span
                    key={i}
                    className="split-char transition-all duration-[1400ms] ease-[var(--ease-silk)]"
                    style={{
                      transitionDelay: `${180 + (offset + i) * 45}ms`,
                      opacity: introDone ? 1 : 0,
                      transform: introDone ? 'none' : 'translateY(0.35em)',
                      filter: introDone ? 'blur(0)' : 'blur(10px)',
                    }}
                  >
                    {c}
                  </span>
                ))}
                {w < words.length - 1 && ' '}
              </span>
            );
          })}
        </h1>
        <div className={`mt-6 flex items-center gap-5 transition-all delay-700 duration-[1600ms] ${introDone ? 'opacity-100' : 'opacity-0'}`}>
          <span className="shrink-0 whitespace-nowrap font-jp text-2xl text-bone/80">影月</span>
          <span className="h-px w-10 shrink-0 bg-bone/30 md:w-16" />
          <p className="max-w-sm text-sm leading-relaxed text-bone-dim">
            A katana built in Blender part by part, from the tamahagane blade to the lacquered scabbard, and shown here in real time.
          </p>
        </div>
      </div>
    </section>
  );
}

export function Blade() {
  return (
    <section id="blade" className="relative flex min-h-[150vh] items-center px-4 md:px-10">
      <div className="mx-auto w-full max-w-[1600px] pointer-events-none">
        <Copy>
          <Chapter n="I" kanji="玉鋼" label="Tamahagane" />
          <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
            Steel folded until the grain shows.
          </h2>
          <p className="mt-6 text-[15px] leading-relaxed text-bone-dim" data-reveal>
            The blade follows a torii-zori curve, deepest at its centre. In section, the ji rises from the honed edge
            with a slight hamaguri convexity, meets the shinogi ridge, then falls back across a burnished shinogi-ji to
            an iori-mune spine. The itame grain was generated in the blade's own UV space, so every line follows the surface.
          </p>
          <div className="mt-10 grid grid-cols-2 gap-x-8 gap-y-6">
            <Stat k="Nagasa" v="71.2 cm" />
            <Stat k="Sori" v="1.75 cm" />
            <Stat k="Motohaba" v="3.18 cm" />
            <Stat k="Kasane" v="7.4 mm" />
          </div>
        </Copy>
      </div>
    </section>
  );
}

export function Hamon() {
  return (
    <section id="hamon" className="relative flex min-h-[190vh] items-start px-4 pt-[30vh] md:px-10">
      <div className="mx-auto w-full max-w-[1600px] pointer-events-none md:sticky md:top-[22vh]">
        <Copy side="right">
          <Chapter n="II" kanji="刃文" label="Hamon" />
          <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
            A line drawn in clay and fire.
          </h2>
          <p className="mt-6 text-[15px] leading-relaxed text-bone-dim" data-reveal>
            The hardened edge is more than a white stripe. It has clove-shaped choji heads over a gentle notare wave,
            a soft nioi mist at the boundary, bright nie crystals just above it, ashi lines running down to the edge, and
            sunagashi streaks inside the hardened zone. It is held in the roughness and reflectance of the steel.
          </p>
          <ul className="mt-8 space-y-3 text-sm text-bone/80">
            {[
              ['匂', 'Nioi', 'misty boundary of fine martensite'],
              ['沸', 'Nie', 'individually visible bright crystals'],
              ['足', 'Ashi', '“legs” reaching toward the edge'],
              ['砂流し', 'Sunagashi', 'brushed-sand streaks'],
            ].map(([k, r, d]) => (
              <li key={r} className="flex items-baseline gap-4 border-t border-bone/10 pt-3" data-reveal>
                <span className="w-14 font-jp text-bone">{k}</span>
                <span className="w-24 uppercase tracking-[0.2em] text-[11px] text-gold">{r}</span>
                <span className="text-bone-dim">{d}</span>
              </li>
            ))}
          </ul>
        </Copy>
      </div>
    </section>
  );
}

export function Kissaki() {
  return (
    <section id="kissaki" className="relative flex min-h-[150vh] items-center px-4 md:px-10">
      <div className="mx-auto w-full max-w-[1600px] pointer-events-none">
        <Copy>
          <Chapter n="III" kanji="切先" label="Kissaki" />
          <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
            Where geometry changes its mind.
          </h2>
          <p className="mt-6 text-[15px] leading-relaxed text-bone-dim" data-reveal>
            At the yokote the flat of the blade breaks into a new facet. The edge curves through the fukura to the
            point, and the ko-shinogi climbs to meet the spine. Inside, the boshi runs parallel to the edge, then turns
            back toward the mune in a small circle. The point is given its own misty polish.
          </p>
        </Copy>
      </div>
    </section>
  );
}

export function Koshirae() {
  return (
    <section id="koshirae" className="relative min-h-[200vh] px-4 pt-[35vh] md:px-10">
      <div className="mx-auto w-full max-w-[1600px] pointer-events-none md:sticky md:top-[20vh]">
        <Copy side="right">
          <Chapter n="IV" kanji="拵" label="Koshirae" />
          <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
            Iron, silk, ray skin and gold.
          </h2>
          <p className="mt-6 text-[15px] leading-relaxed text-bone-dim" data-reveal>
            The guard is hammered iron, pierced with a crescent moon over autumn grass, with gold wind lines inlaid
            above. Shakudo fittings carry a nanako ground of thousands of tiny punched domes. Indigo silk is wrapped
            in hineri-maki over white samegawa, and gold dragonflies sit beneath the wrap.
          </p>
          <div className="mt-10 grid grid-cols-3 gap-x-6">
            <Stat k="Tsuba" v="Iron" />
            <Stat k="Fuchi" v="Shakudo" />
            <Stat k="Ito" v="Silk" />
          </div>
        </Copy>
      </div>
    </section>
  );
}

export function Anatomy() {
  const explore = useUI((s) => s.explore);
  const selected = useUI((s) => s.selected);
  return (
    <section id="anatomy" className="relative min-h-[260vh] px-4 md:px-10">
      <div className="sticky top-0 mx-auto flex h-[100svh] w-full max-w-[1600px] flex-col justify-between pb-10 pt-28 pointer-events-none">
        <div className="max-w-md">
          <Chapter n="V" kanji="解剖" label="Anatomy" />
          <h2 className="mt-5 font-display text-4xl font-light leading-[1.05] text-bone md:text-5xl" data-reveal>
            Twelve parts, one weapon.
          </h2>
          <p className="mt-4 text-sm leading-relaxed text-bone-dim" data-reveal>
            Drag to turn the sword. Select a marker or a name to fly in.
          </p>
        </div>
        <div className={`pointer-events-auto flex flex-wrap gap-2 transition-opacity duration-700 md:max-w-[62%] ${explore ? 'opacity-100' : 'opacity-0'}`}>
          {PARTS.map((p) => (
            <button
              key={p.id}
              onClick={() => setUI({ selected: selected === p.id ? null : p.id })}
              className={`rounded-full border px-3.5 py-1.5 text-[11px] tracking-[0.18em] uppercase transition-colors duration-300 ${selected === p.id ? 'border-gold bg-gold/15 text-gold' : 'border-bone/20 text-bone/75 hover:border-bone/50 hover:text-bone'}`}
            >
              <span className="mr-1.5 font-jp normal-case tracking-normal">{p.kanji}</span>
              {p.romaji}
            </button>
          ))}
          {selected && (
            <button onClick={() => setUI({ selected: null })} className="rounded-full px-3.5 py-1.5 text-[11px] uppercase tracking-[0.18em] text-mute hover:text-bone">
              Reset view
            </button>
          )}
        </div>
      </div>
    </section>
  );
}

export function Exploded() {
  const names: [string, string][] = [
    ['刀身', 'Tōshin · blade'],
    ['ハバキ', 'Habaki'],
    ['切羽', 'Seppa ×2'],
    ['鍔', 'Tsuba'],
    ['縁', 'Fuchi'],
    ['目貫', 'Menuki ×2'],
    ['柄', 'Tsuka · ito · mekugi'],
    ['頭', 'Kashira'],
    ['茎', 'Nakago'],
    ['鞘', 'Saya · koiguchi · kojiri'],
  ];
  return (
    <section id="exploded" className="relative min-h-[230vh] px-4 md:px-10">
      <div className="sticky top-0 mx-auto flex h-[100svh] w-full max-w-[1600px] flex-col justify-end pb-12 pointer-events-none md:justify-center md:pb-0">
        <Copy>
          <Chapter n="VI" kanji="分解" label="Exploded view" />
          <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
            Every piece, separately made.
          </h2>
          <p className="mt-5 text-[15px] leading-relaxed text-bone-dim" data-reveal>
            These are the actual modelled components. Each slides off along the blade's axis from its own pivot. Nothing
            is a stand-in.
          </p>
          <ol className="mt-7 hidden grid-cols-1 gap-y-2 text-[12px] text-bone/75 md:grid">
            {names.map(([k, n], i) => (
              <li key={n} className="flex items-baseline gap-3" data-reveal data-delay={String(i * 0.04)}>
                <span className="w-5 font-display italic text-gold">{String(i + 1).padStart(2, '0')}</span>
                <span className="w-12 font-jp text-bone">{k}</span>
                <span className="uppercase tracking-[0.16em]">{n}</span>
              </li>
            ))}
          </ol>
        </Copy>
      </div>
    </section>
  );
}

export function Saya() {
  return (
    <section id="saya" className="relative flex min-h-[170vh] items-center px-4 md:px-10">
      <div className="mx-auto w-full max-w-[1600px] pointer-events-none">
        <Copy side="right">
          <Chapter n="VII" kanji="鞘" label="Saya" />
          <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
            Black lacquer, gold dust.
          </h2>
          <p className="mt-6 text-[15px] leading-relaxed text-bone-dim" data-reveal>
            The scabbard is finished in roiro urushi polished to a deep mirror under a clear coat, with sparse nashiji
            gold flakes suspended in it. The mouth (koiguchi), the end cap (kojiri) and the cord knob (kurikata) are
            buffalo horn. The saya follows the blade's curve along its full length.
          </p>
        </Copy>
      </div>
    </section>
  );
}

const VARIANTS: { id: Variant; kanji: string; name: string; ito: string; saya: string; note: string }[] = [
  { id: 'yoru', kanji: '夜', name: 'Yoru', ito: '#1c2340', saya: '#0b0807', note: 'Indigo silk over black roiro with nashiji gold.' },
  { id: 'akane', kanji: '茜', name: 'Akane', ito: '#7d1b14', saya: '#3a0a06', note: 'Madder-red silk and a deep red urushi scabbard.' },
  { id: 'kohaku', kanji: '琥珀', name: 'Kohaku', ito: '#6b3d12', saya: '#2a1406', note: 'Amber silk and a translucent tame-nuri brown.' },
];

export function Collection() {
  const variant = useUI((s) => s.variant);
  return (
    <section id="collection" className="relative min-h-[150vh] px-4 pt-[30vh] md:px-10">
      <div className="mx-auto w-full max-w-[1600px] md:sticky md:top-[18vh]">
        <div className="pointer-events-none max-w-md">
          <Chapter n="VIII" kanji="揃" label="Collection" />
          <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
            One blade, three dressings.
          </h2>
          <p className="mt-5 text-[15px] leading-relaxed text-bone-dim" data-reveal>
            The blade stays the same. The silk and lacquer change on the live model.
          </p>
        </div>
        <div className="mt-10 grid max-w-3xl grid-cols-1 gap-3 sm:grid-cols-3">
          {VARIANTS.map((v, i) => (
            <button
              key={v.id}
              onClick={() => setUI({ variant: v.id })}
              data-reveal
              data-delay={String(i * 0.08)}
              className={`panel group rounded-sm p-5 text-left transition-colors duration-500 ${variant === v.id ? '!border-gold/70' : 'hover:!border-bone/30'}`}
              aria-pressed={variant === v.id}
            >
              <div className="flex items-center justify-between">
                <span className="font-jp text-3xl text-bone">{v.kanji}</span>
                <span className="flex gap-1.5">
                  <span className="h-4 w-4 rounded-full border border-bone/20" style={{ background: v.ito }} />
                  <span className="h-4 w-4 rounded-full border border-bone/20" style={{ background: v.saya }} />
                </span>
              </div>
              <div className="mt-4 font-display text-2xl text-bone">{v.name}</div>
              <p className="mt-2 text-xs leading-relaxed text-bone-dim">{v.note}</p>
              <div className={`mt-4 text-[10px] uppercase tracking-[0.28em] ${variant === v.id ? 'text-gold' : 'text-mute group-hover:text-bone/70'}`}>
                {variant === v.id ? 'On the model' : 'Apply'}
              </div>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}

const PLATES: [string, string, string][] = [
  ['CAM_Hero_Side', 'Full mount with saya', 'Cycles · 256 spp'],
  ['CAM_Hamon_Macro', 'Choji-midare hamon', '85 mm · f/5.6'],
  ['CAM_Kissaki_Macro', 'Kissaki and yokote', '85 mm · f/4'],
  ['CAM_Tsuba', 'Habaki, seppa and tsuba', '70 mm · f/8'],
  ['CAM_Koshirae', 'Hineri-maki over samegawa', '60 mm · f/5.6'],
  ['exploded', 'Component breakdown', '40 mm'],
];

export function Plates() {
  return (
    <section id="plates" className="relative z-10 bg-ink px-4 py-[18vh] md:px-10">
      <div className="mx-auto max-w-[1600px]">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div className="max-w-lg">
            <Chapter n="IX" kanji="写" label="Studio plates" />
            <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone md:text-6xl" data-reveal>
              Reference renders.
            </h2>
          </div>
          <p className="max-w-sm text-sm leading-relaxed text-bone-dim" data-reveal>
            Rendered offline in Blender Cycles from the master scene, in a black studio lit by large softboxes,
            thin reflection cards and a rim strip. The live scene above recreates that studio in real time.
          </p>
        </div>
        <div className="mt-14 grid grid-cols-1 gap-4 md:grid-cols-6">
          {PLATES.map(([f, cap, meta], i) => (
            <figure
              key={f}
              className={`group overflow-hidden ${i === 0 ? 'md:col-span-6' : i < 3 ? 'md:col-span-3' : 'md:col-span-2'}`}
              data-reveal
            >
              <div className="overflow-hidden bg-black">
                <img
                  src={`${import.meta.env.BASE_URL}plates/${f}.jpg`}
                  alt={cap}
                  loading="lazy"
                  className="aspect-[16/9] w-full object-cover transition-transform duration-[1600ms] ease-[var(--ease-silk)] group-hover:scale-[1.04]"
                />
              </div>
              <figcaption className="mt-3 flex justify-between text-[11px] uppercase tracking-[0.2em]">
                <span className="text-bone/80">{cap}</span>
                <span className="text-mute">{meta}</span>
              </figcaption>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Craft() {
  const steps: [string, string, string][] = [
    ['Model', 'Blender 5.3 · bpy', 'Seventeen separately named meshes built from parametric cross-sections: the shinogi-zukuri blade lofted along its sori, the openwork tsuba, the silk ribbons swept over the samegawa core, and the menuki.'],
    ['Surface', 'numpy · UV space', 'Base colour, ORM and normal maps generated per component: the hamon with its nioi, nie and ashi, itame hada, yasurime file marks, nanako, ray-skin nodules, twill silk and nashiji flakes.'],
    ['Light', 'Cycles · studio', 'A black room with large softboxes, thin reflection cards and a rim strip, rendered with OptiX denoising for the reference plates.'],
    ['Ship', 'glTF · KTX2 · meshopt', 'Exported with the hierarchy, pivots and material assignments intact. Basis Universal textures (the blade’s base colour kept lossless for macro), meshopt geometry: 18 MB for the detail LOD and 5 MB for mobile and distance.'],
    ['Stage', 'React Three Fiber', 'The studio is rebuilt as a live environment of emissive cards, with one reflection sweeping along the blade. Scroll is choreographed with GSAP and smoothed by Lenis.'],
  ];
  return (
    <section id="craft" className="relative z-10 bg-ink px-4 pb-16 pt-[10vh] md:px-10">
      <div className="mx-auto max-w-[1600px]">
        <div className="hairline" />
        <div className="mt-16 grid grid-cols-1 gap-12 md:grid-cols-[1fr_2fr]">
          <div>
            <Chapter n="X" kanji="工" label="The craft" />
            <h2 className="mt-6 font-display text-5xl font-light leading-[1.02] text-bone" data-reveal>
              How it was made.
            </h2>
          </div>
          <ol className="grid grid-cols-1 gap-x-10 gap-y-10 sm:grid-cols-2">
            {steps.map(([t, tool, body], i) => (
              <li key={t} data-reveal data-delay={String(i * 0.05)}>
                <div className="flex items-baseline gap-3">
                  <span className="font-display italic text-gold">{String(i + 1).padStart(2, '0')}</span>
                  <span className="font-display text-2xl text-bone">{t}</span>
                </div>
                <div className="eyebrow mt-2 !text-[0.6rem]">{tool}</div>
                <p className="mt-3 text-sm leading-relaxed text-bone-dim">{body}</p>
              </li>
            ))}
          </ol>
        </div>
        <footer className="mt-28 flex flex-col items-start justify-between gap-6 border-t border-bone/10 pt-8 text-xs text-mute md:flex-row md:items-center">
          <div className="flex items-baseline gap-3">
            <span className="font-jp text-base text-bone/80">影月</span>
            <span className="tracking-[0.4em] text-bone/70">KAGETSU</span>
          </div>
          <p>A study in steel, light and real-time rendering.</p>
          <button onClick={() => scrollToId('hero')} className="uppercase tracking-[0.3em] hover:text-bone">
            Return to the blade ↑
          </button>
        </footer>
      </div>
    </section>
  );
}
