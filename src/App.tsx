import { lazy, Suspense, useEffect, useRef } from 'react';
import { detectQuality, setUI, useUI } from './store';
import { buildStory, initLenis, lenis, playIntro } from './scroll';
import { Nav, PartPanel, ScrollCue } from './ui/Chrome';
import { KatanaLoader } from './ui/KatanaLoader';
import { Anatomy, Blade, Collection, Craft, Exploded, Hamon, Hero, Kissaki, Koshirae, Plates, Saya } from './ui/Sections';

const Experience = lazy(() => import('./three/Experience'));

export default function App() {
  const loaded = useUI((s) => s.loaded);
  const highReady = useUI((s) => s.highReady);
  const quality = useUI((s) => s.quality);
  const loaderDone = useUI((s) => s.loaderDone);
  const started = useRef(false);

  useEffect(() => {
    setUI({ quality: detectQuality() });
    if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
    initLenis();
  }, []);

  // The intro starts as soon as the light LOD is on screen. On capable devices we
  // give the detail LOD a short grace window so a fast connection opens on the
  // full-detail kissaki; otherwise it streams in and swaps during the intro.
  const loadedAt = useRef(0);
  useEffect(() => {
    if (loaded && !loadedAt.current) loadedAt.current = performance.now();
  }, [loaded]);
  useEffect(() => {
    if (!loaded || !loaderDone || started.current) return;
    const start = () => {
      if (started.current) return;
      started.current = true;
      playIntro(() => {
        setUI({ introDone: true });
        buildStory();
        lenis?.start();
      });
    };
    if (quality !== 'high' || highReady) {
      const id = window.setTimeout(start, 60);
      return () => window.clearTimeout(id);
    }
    const wait = Math.max(60, 1500 - (performance.now() - loadedAt.current));
    const id = window.setTimeout(start, wait);
    return () => window.clearTimeout(id);
  }, [loaded, loaderDone, highReady, quality]);

  return (
    <div className="grain">
      <Suspense fallback={null}>
        <Experience />
      </Suspense>
      <KatanaLoader />
      <Nav />
      <ScrollCue />
      <PartPanel />
      <main className="relative z-10">
        <Hero />
        <Blade />
        <Hamon />
        <Kissaki />
        <Koshirae />
        <Anatomy />
        <Exploded />
        <Saya />
        <Collection />
        <Plates />
        <Craft />
      </main>
    </div>
  );
}
