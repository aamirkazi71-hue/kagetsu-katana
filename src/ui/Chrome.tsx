import { useEffect, useRef } from 'react';
import gsap from 'gsap';
import { setUI, useUI } from '../store';
import { PARTS } from '../data/parts';
import { scrollToId } from '../scroll';

const LINKS: [string, string][] = [
  ['blade', 'Blade'],
  ['hamon', 'Hamon'],
  ['koshirae', 'Koshirae'],
  ['anatomy', 'Anatomy'],
  ['exploded', 'Exploded'],
  ['saya', 'Saya'],
  ['collection', 'Collection'],
];

export function Nav() {
  const section = useUI((s) => s.section);
  const introDone = useUI((s) => s.introDone);
  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 bg-gradient-to-b from-ink/90 via-ink/50 to-transparent transition-all duration-[1400ms] ease-[var(--ease-silk)] ${introDone ? 'translate-y-0 opacity-100' : '-translate-y-4 opacity-0'}`}
    >
      <div className="mx-auto flex max-w-[1600px] items-center justify-between px-4 py-4 md:px-10 md:py-6">
        <button onClick={() => scrollToId('hero')} className="flex items-baseline gap-3 text-left" aria-label="Back to top">
          <span className="font-jp text-lg text-bone">影月</span>
          <span className="font-display text-[15px] tracking-[0.42em] text-bone/90">KAGETSU</span>
        </button>
        <nav className="hidden items-center gap-7 lg:flex" aria-label="Sections">
          {LINKS.map(([id, label]) => (
            <button
              key={id}
              onClick={() => scrollToId(id)}
              className={`eyebrow !text-[0.62rem] transition-colors duration-500 hover:!text-bone ${section === id ? '!text-gold' : ''}`}
            >
              {label}
            </button>
          ))}
        </nav>
        <button
          onClick={() => scrollToId('craft')}
          className="rounded-full border border-bone/25 px-4 py-2 text-[0.62rem] uppercase tracking-[0.3em] text-bone/85 transition-colors duration-500 hover:border-gold hover:text-gold"
        >
          The craft
        </button>
      </div>
    </header>
  );
}

export function Loader() {
  const progress = useUI((s) => s.progress);
  const loaded = useUI((s) => s.loaded);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (loaded && ref.current) {
      gsap.to(ref.current, { opacity: 0, duration: 1.1, ease: 'power2.inOut', delay: 0.15, onComplete: () => ref.current && (ref.current.style.display = 'none') });
    }
  }, [loaded]);
  return (
    <div ref={ref} className="fixed inset-0 z-[70] grid place-items-center bg-ink" role="status" aria-live="polite">
      <div className="flex flex-col items-center gap-8">
        <span className="font-jp text-4xl text-bone/90">影月</span>
        <div className="h-px w-56 overflow-hidden bg-bone/10">
          <div className="h-full bg-gold transition-[width] duration-500 ease-out" style={{ width: `${Math.max(4, progress)}%` }} />
        </div>
        <span className="eyebrow tabular-nums">Tempering light · {progress}%</span>
      </div>
    </div>
  );
}

export function PartPanel() {
  const selected = useUI((s) => s.selected);
  const explore = useUI((s) => s.explore);
  const part = PARTS.find((p) => p.id === selected);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    gsap.fromTo(ref.current.children, { y: 18, opacity: 0 }, { y: 0, opacity: 1, stagger: 0.05, duration: 0.8, ease: 'expo.out' });
  }, [selected]);
  if (!explore || !part) return null;
  return (
    <aside
      ref={ref}
      className="panel fixed bottom-4 left-4 right-4 z-40 max-h-[46vh] overflow-auto rounded-sm p-6 md:bottom-auto md:left-auto md:right-10 md:top-28 md:w-[380px] md:max-h-[calc(100vh-10rem)] md:p-8"
      aria-label={`${part.romaji} details`}
    >
      <div className="flex items-start justify-between">
        <span className="font-jp text-5xl leading-none text-bone">{part.kanji}</span>
        <button onClick={() => setUI({ selected: null })} className="eyebrow hover:!text-bone" aria-label="Close details">
          Close ✕
        </button>
      </div>
      <p className="eyebrow mt-5 !text-gold">{part.romaji}</p>
      <h3 className="mt-1 font-display text-3xl font-light text-bone">{part.title}</h3>
      <p className="mt-4 text-sm leading-relaxed text-bone-dim">{part.body}</p>
      <dl className="mt-6 grid grid-cols-1 gap-y-2 border-t border-bone/10 pt-4 text-xs">
        {part.spec.map(([k, v]) => (
          <div key={k} className="flex justify-between gap-6">
            <dt className="uppercase tracking-[0.2em] text-mute">{k}</dt>
            <dd className="text-right text-bone/85">{v}</dd>
          </div>
        ))}
      </dl>
    </aside>
  );
}

export function ScrollCue() {
  const introDone = useUI((s) => s.introDone);
  const section = useUI((s) => s.section);
  return (
    <div
      className={`pointer-events-none fixed bottom-7 left-1/2 z-30 flex -translate-x-1/2 flex-col items-center gap-3 transition-opacity duration-1000 ${introDone && section === 'hero' ? 'opacity-100' : 'opacity-0'}`}
    >
      <span className="eyebrow !text-[0.6rem]">Scroll</span>
      <span className="block h-10 w-px origin-top animate-[pulse_2.4s_ease-in-out_infinite] bg-gradient-to-b from-bone/70 to-transparent" />
    </div>
  );
}
