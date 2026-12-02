import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree, type ThreeElements } from '@react-three/fiber';
import { Detailed, Environment, Html, OrbitControls, useProgress } from '@react-three/drei';
import { EffectComposer, Bloom, Vignette, ToneMapping } from '@react-three/postprocessing';
import { ToneMappingMode } from 'postprocessing';
import * as THREE from 'three';
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib';
import gsap from 'gsap';
import { getUI, rig, setUI, useUI } from '../store';
import { KatanaModel, MODEL_URL, SWORD_OFFSET, useKatana } from './Katana';
import { PARTS } from '../data/parts';

/* ------------------------------------------------------------------------ */
/* Studio: the environment is a dark room of emissive cards. Polished steel  */
/* only shows what it reflects, so these cards *are* the lighting design.    */
/* ------------------------------------------------------------------------ */
function Card({ gain, ...props }: { gain: () => number } & ThreeElements['mesh']) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame(() => {
    const m = ref.current?.material as THREE.MeshBasicMaterial | undefined;
    if (m) m.color.setScalar(gain());
  });
  return (
    <mesh ref={ref} {...props}>
      <planeGeometry />
      <meshBasicMaterial toneMapped={false} side={THREE.DoubleSide} />
    </mesh>
  );
}

function Studio({ quality }: { quality: 'high' | 'low' }) {
  const sweep = useRef<THREE.Group>(null);
  useFrame(() => {
    if (sweep.current) sweep.current.position.x = rig.sweep;
  });
  return (
    <Environment frames={Infinity} resolution={quality === 'high' ? 512 : 256} background={false}>
      <color attach="background" args={['#000000']} />
      {/* overhead softbox: mune, shinogi-ji and the tops of the fittings */}
      <Card gain={() => 1.6 * rig.env} position={[0, 3.2, 0.4]} rotation={[Math.PI / 2, 0, 0]} scale={[5, 1.4, 1]} />
      {/* long strip low in front: the narrow highlight along the ji */}
      <Card gain={() => 3.2 * rig.env} position={[0, -1.25, 3.0]} rotation={[0.42, 0, 0]} scale={[7, 0.12, 1]} />
      {/* strip high in front for the shinogi-ji burnish */}
      <Card gain={() => 1.3 * rig.env} position={[0, 1.4, 3.0]} rotation={[-0.42, 0, 0]} scale={[7, 0.18, 1]} />
      {/* broad low softbox outside the ji's mirror angle: lights the frosted hamon */}
      <Card gain={() => 0.55 * rig.env} position={[0.2, -3.0, 2.0]} rotation={[1.0, 0, 0]} scale={[6, 2.2, 1]} />
      {/* rim strips behind */}
      <Card gain={() => 1.8 * rig.env} position={[0, 1.0, -3.2]} rotation={[0.3, 0, 0]} scale={[7, 0.1, 1]} />
      <Card gain={() => 0.8 * rig.env} position={[-3.5, 0.4, -1.0]} rotation={[0, Math.PI / 2.4, 0]} scale={[2.5, 3, 1]} />
      {/* warm card for gold and lacquer */}
      <Card gain={() => 0.5 * rig.env} position={[-3.0, 0.6, 2.4]} rotation={[0, Math.PI / 4, 0]} scale={[1.6, 2.4, 1]} />
      {/* the travelling reflection: a vertical blade of light swept along the sword */}
      <group ref={sweep}>
        <Card gain={() => 5.5 * rig.sweepGain} position={[0, 0, 2.4]} scale={[0.12, 6, 1]} />
      </group>
    </Environment>
  );
}

/* ------------------------------------------------------------------------ */
function CameraRig({ frame, controls }: { frame: React.RefObject<THREE.Group | null>; controls: React.RefObject<OrbitControlsImpl | null> }) {
  const { camera, size } = useThree();
  const cur = useRef(new THREE.Vector3(0.47, 0.06, 0));
  const tmpC = useMemo(() => new THREE.Vector3(), []);
  const tmpT = useMemo(() => new THREE.Vector3(), []);
  const wasExplore = useRef(false);
  const shiftRef = useRef(0);
  useFrame((_, dt) => {
    const f = frame.current;
    if (!f) return;
    const explore = getUI().explore;
    const aspect = size.width / size.height;
    // keep wide shots framed on tall screens (the sword stands up in portrait)
    const fit = aspect < 0.8 ? 1.5 : aspect < 1.25 ? 1.2 : 1;
    tmpT.set(rig.tgt.x, rig.tgt.y, rig.tgt.z);
    tmpC.set(rig.cam.x, rig.cam.y, rig.cam.z).sub(tmpT).multiplyScalar(fit).add(tmpT);
    f.localToWorld(tmpT);
    f.localToWorld(tmpC);
    const pc = camera as THREE.PerspectiveCamera;
    if (explore && !wasExplore.current && controls.current) {
      controls.current.target.copy(cur.current);
      controls.current.update();
    }
    wasExplore.current = explore;
    if (!explore) {
      const k = 1 - Math.exp(-dt * 4.5);
      camera.position.lerp(tmpC, k);
      cur.current.lerp(tmpT, k);
      camera.lookAt(cur.current);
    } else if (controls.current) {
      cur.current.copy(controls.current.target);
    }
    // compositional offset: slide the frame so the subject sits opposite the copy
    const shift = aspect > 1.1 && !explore ? rig.shift : 0;
    shiftRef.current = THREE.MathUtils.damp(shiftRef.current, shift, 4, dt);
    if (Math.abs(shiftRef.current) > 1e-4) pc.setViewOffset(size.width, size.height, -shiftRef.current * size.width, 0, size.width, size.height);
    else if (pc.view) pc.clearViewOffset();
    const fov = THREE.MathUtils.damp(pc.fov, rig.fov, 4, dt);
    if (Math.abs(fov - pc.fov) > 1e-4) {
      pc.fov = fov;
      pc.updateProjectionMatrix();
    }
  });
  return null;
}

/* ------------------------------------------------------------------------ */
function Hotspots({ root }: { root: THREE.Object3D | null }) {
  const explore = useUI((s) => s.explore);
  const selected = useUI((s) => s.selected);
  const anchors = useMemo(() => {
    if (!root) return [];
    root.updateWorldMatrix(true, true);
    const parentInv = new THREE.Matrix4().copy(root.parent!.matrixWorld).invert();
    return PARTS.map((p) => {
      if (p.point) return { ...p, pos: new THREE.Vector3(...p.point) };
      const n = root.getObjectByName(p.node!);
      const box = new THREE.Box3().setFromObject(n!);
      const c = box.getCenter(new THREE.Vector3()).applyMatrix4(parentInv);
      // put the marker on the visible (+z) face
      const half = box.getSize(new THREE.Vector3()).z / 2;
      c.z = Math.max(c.z, 0) + half * 0.8;
      if (p.id === 'tsuka') c.y += 0.018;
      if (p.id === 'nakago') c.y -= 0.03;
      c.x += SWORD_OFFSET;
      return { ...p, pos: c };
    });
  }, [root]);
  if (!explore) return null;
  return (
    <>
      {anchors.map((a, i) => (
        <Html key={a.id} position={a.pos} center zIndexRange={[40, 10]}>
          <button
            onClick={() => setUI({ selected: a.id })}
            className={`group relative flex items-center gap-2 transition-opacity duration-500 ${selected && selected !== a.id ? 'opacity-40' : 'opacity-100'}`}
            style={{ transitionDelay: `${i * 40}ms` }}
            aria-label={`${a.romaji}: ${a.title}`}
          >
            <span className="relative grid h-5 w-5 place-items-center">
              <span className={`absolute inset-0 rounded-full border ${selected === a.id ? 'border-gold bg-gold/30' : 'border-bone/70'} animate-[ping_2.6s_ease-out_infinite] opacity-40`} />
              <span className={`h-2 w-2 rounded-full ${selected === a.id ? 'bg-gold' : 'bg-bone'}`} />
            </span>
            <span className="pointer-events-none whitespace-nowrap font-jp text-[11px] tracking-widest text-bone/0 transition-colors duration-300 group-hover:text-bone/90 md:text-bone/60">
              {a.kanji} <span className="font-sans text-[10px] uppercase tracking-[0.25em]">{a.romaji}</span>
            </span>
          </button>
        </Html>
      ))}
    </>
  );
}

/** Focus the orbit camera on the selected component (GSAP). */
function Focus({ controls, frame }: { controls: React.RefObject<OrbitControlsImpl | null>; frame: React.RefObject<THREE.Group | null> }) {
  const selected = useUI((s) => s.selected);
  const explore = useUI((s) => s.explore);
  const { camera, scene } = useThree();
  useEffect(() => {
    const c = controls.current;
    const f = frame.current;
    if (!c || !f || !explore) return;
    let target: THREE.Vector3;
    let dist: number;
    if (!selected) {
      target = f.localToWorld(new THREE.Vector3(0, 0, 0));
      dist = 1.3;
    } else {
      const p = PARTS.find((x) => x.id === selected)!;
      if (p.point) target = f.localToWorld(new THREE.Vector3(...p.point));
      else {
        const n = scene.getObjectByName(p.node!)!;
        target = new THREE.Box3().setFromObject(n).getCenter(new THREE.Vector3());
      }
      dist = p.dist;
    }
    const asp = (camera as THREE.PerspectiveCamera).aspect;
    dist *= asp < 0.8 ? 2.3 : asp < 1.25 ? 1.4 : 1;
    const dir = camera.position.clone().sub(c.target).normalize();
    if (dir.z < 0.35) dir.set(0.25, 0.25, 1).normalize();
    const to = target.clone().add(dir.multiplyScalar(dist));
    const tl = gsap.timeline({ defaults: { duration: 1.4, ease: 'power3.inOut' }, onUpdate: () => c.update() });
    tl.to(c.target, { x: target.x, y: target.y, z: target.z }, 0).to(camera.position, { x: to.x, y: to.y, z: to.z }, 0);
    return () => {
      tl.kill();
    };
  }, [selected, explore, camera, controls, frame, scene]);
  return null;
}

/* ------------------------------------------------------------------------ */
function Progress() {
  const { progress, active } = useProgress();
  useEffect(() => {
    setUI({ progress: Math.round(progress) });
  }, [progress, active]);
  return null;
}

function Lights() {
  const key = useRef<THREE.SpotLight>(null);
  const rim = useRef<THREE.DirectionalLight>(null);
  useFrame(() => {
    if (key.current) key.current.intensity = 9 * rig.key;
    if (rim.current) rim.current.intensity = 1.6 * rig.key;
  });
  return (
    <>
      <spotLight ref={key} position={[-0.6, 1.4, 1.2]} angle={0.5} penumbra={1} decay={0} color="#fff4e6" />
      <directionalLight ref={rim} position={[0.5, 0.6, -1.5]} color="#cfd8ff" />
    </>
  );
}

/** Streams the detail LOD after the light one is on screen, then uploads its
 *  textures a few per frame and pre-compiles its shaders, so the swap into the
 *  distance LOD does not stall a frame. */
function HighLoader() {
  const gltf = useKatana(MODEL_URL.high);
  const { gl, camera, scene } = useThree();
  const queue = useRef<THREE.Texture[] | null>(null);
  const done = useRef(false);
  useEffect(() => {
    const set = new Set<THREE.Texture>();
    gltf.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      for (const mat of Array.isArray(m.material) ? m.material : [m.material]) {
        for (const v of Object.values(mat)) if ((v as THREE.Texture)?.isTexture) set.add(v as THREE.Texture);
      }
    });
    queue.current = [...set];
  }, [gltf]);
  useFrame(() => {
    const q = queue.current;
    if (!q || done.current) return;
    for (let i = 0; i < 3 && q.length; i++) gl.initTexture(q.shift()!);
    if (!q.length) {
      done.current = true;
      gl.compileAsync(gltf.scene, camera, scene)
        .catch(() => undefined)
        .then(() => setUI({ highReady: true }));
    }
  });
  return null;
}

function Scene() {
  const quality = useUI((s) => s.quality);
  const frame = useRef<THREE.Group>(null);
  const spinner = useRef<THREE.Group>(null);
  const controls = useRef<OrbitControlsImpl>(null);
  const explore = useUI((s) => s.explore);
  const highReady = useUI((s) => s.highReady);
  const [root, setRoot] = useState<THREE.Object3D | null>(null);
  const { size } = useThree();
  const portrait = size.width / size.height < 0.8;
  const onReady = useCallback((r: THREE.Object3D) => {
    setRoot((prev) => prev ?? r);
    setUI({ loaded: true });
  }, []);

  useFrame(() => {
    if (spinner.current) spinner.current.rotation.x = rig.spin;
  });

  return (
    <>
      <Studio quality={quality} />
      <Lights />
      <group ref={frame} rotation={[0, 0, portrait ? Math.PI / 2 : 0]}>
        <group ref={spinner}>
          <group position={[SWORD_OFFSET, 0, 0]}>
            {quality === 'high' && highReady ? (
              <Detailed distances={[0, 1.55]}>
                <KatanaModel url={MODEL_URL.high} onReady={onReady} />
                <KatanaModel url={MODEL_URL.low} />
              </Detailed>
            ) : (
              <KatanaModel url={MODEL_URL.low} onReady={onReady} />
            )}
          </group>
        </group>
        <Hotspots root={root} />
      </group>
      {quality === 'high' && !highReady && (
        <Suspense fallback={null}>
          <HighLoader />
        </Suspense>
      )}
      <CameraRig frame={frame} controls={controls} />
      <OrbitControls
        ref={controls}
        enabled={explore}
        enableZoom={false}
        enablePan={false}
        enableDamping
        dampingFactor={0.08}
        rotateSpeed={0.55}
        minPolarAngle={0.35}
        maxPolarAngle={Math.PI - 0.35}
      />
      <Focus controls={controls} frame={frame} />
    </>
  );
}

function Effects() {
  const bloom = useRef<{ intensity: number }>(null);
  useFrame(() => {
    if (bloom.current) bloom.current.intensity = rig.bloom;
  });
  return (
    <EffectComposer multisampling={4}>
      <Bloom ref={bloom as never} mipmapBlur luminanceThreshold={0.82} luminanceSmoothing={0.12} intensity={0.25} radius={0.65} />
      <Vignette offset={0.22} darkness={0.85} />
      <ToneMapping mode={ToneMappingMode.AGX} />
    </EffectComposer>
  );
}

export default function Experience() {
  const quality = useUI((s) => s.quality);
  return (
    <div className="fixed inset-0 z-0" aria-hidden={!getUI().explore}>
      <Canvas
        dpr={quality === 'high' ? [1, 2] : [1, 1.5]}
        camera={{ position: [0.58, 0.11, -0.32], fov: 24, near: 0.005, far: 20 }}
        gl={{ antialias: false, powerPreference: 'high-performance', toneMapping: THREE.NoToneMapping }}
        onCreated={(state) => {
          state.scene.background = new THREE.Color('#000000');
          if (import.meta.env.DEV) Object.assign(window, { __three: state, __rig: rig });
        }}
      >
        <Progress />
        <Suspense fallback={null}>
          <Scene />
          <Effects />
        </Suspense>
      </Canvas>
    </div>
  );
}
