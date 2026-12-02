# Kagetsu — The Shadow Moon

A scroll-driven 3D site for a katana built in Blender and rendered live with React Three Fiber.

```
npm install
npm run dev          # http://localhost:5173   (?q=low forces the mobile LOD)
npm run build
```

## Asset pipeline (re-runnable)

| Step | Command | Output |
|---|---|---|
| Master model, textures, studio rig, high LOD export | `npm run blender:high` (add `-- --regen` to the Blender args to regenerate textures) | `blender/katana_master.blend`, `blender/textures/*.png`, `blender/export/katana_high.glb` |
| Low LOD export (half-res textures, ~¼ geometry) | `npm run blender:low` | `blender/export/katana_low.glb` |
| Web optimisation | `npm run optimize` | `public/models/katana_{high,low}.glb` |
| Cycles reference renders | `npm run blender:renders` | `blender/renders/*.png` |

Blender 5.3 is expected at `C:/Program Files/Blender Foundation/Blender 5.3/`.

### Blender scripts (`blender/`)
- `kprofile.py` holds the dimensions and the analytic blade section: sori, shinogi-zukuri cross-section, kissaki, nakago and the hamon line. Geometry and textures both read from it, so they register exactly.
- `kparts.py` builds the blade (lofted vertex rings with split normals on the shinogi, mune, edge and yokote) and the nakago (with the mekugi-ana cut by a boolean).
- `kmounts.py` builds the habaki, seppa ×2, openwork tsuba with its mimi, fuchi, tsuka core, the hineri-maki ito ribbons, mekugi, menuki ×2, kashira with shitodome, and the saya with its koiguchi, kojiri and kurikata.
- `ktsuba.py` is the tsuba design (crescent moon over susuki grass, hitsu-ana), shared by the cut-outs and the texture.
- `ktex.py` and `ktex_parts.py` synthesise PBR maps (base colour, ORM, normal) in each mesh's UV space using numpy.
- `kmat.py` creates Principled BSDF materials wired so the glTF exporter maps ORM, normal, clearcoat and sheen.
- `kstudio.py` sets up the black studio: softboxes, emissive reflection cards, rim strip and Cycles/OptiX settings.

### Hierarchy (kept through export and optimisation)
`Katana` → `Blade`, `Nakago`, `Habaki`, `Seppa`[`Seppa_Front`, `Seppa_Rear`], `Tsuba`, `Fuchi`, `Tsuka`[`Tsuka_Ito`, `Mekugi`], `Menuki`[`Menuki_Omote`, `Menuki_Ura`], `Kashira`, `Saya`[`Koiguchi`, `Kojiri`, `Kurikata`]. Each origin sits at its assembly contact point on the sword axis. The optimiser deliberately does **not** quantise vertex data, because quantising would bake transforms into the nodes and move those pivots.

### Compression
- Textures are KTX2 (Basis Universal), encoded by Blender's glTF exporter. The optimiser drops the PNG fallbacks Blender embeds alongside them. The one exception is the blade's base colour in the high LOD, which stays a lossless PNG because ETC1S blocking was visible in macro shots.
- Geometry uses `EXT_meshopt_compression`.

## Web
- `src/three/Experience.tsx` contains the live studio, an environment built from emissive cards that includes the travelling reflection strip. It also holds the distance LOD (`<Detailed>` high/low), the camera rig, OrbitControls in the Anatomy section, the hotspots and post-processing (bloom, vignette, AgX).
- `src/three/Katana.tsx` loads the GLB with KTX2 and meshopt. It drives the exploded view by moving the real nodes, slides the saya, and swaps the collection variants.
- `src/scroll.ts` wires Lenis to ScrollTrigger, plays the five-second intro and builds the per-section scrubbed keyframes.
- Device gating happens in `detectQuality()`: low-memory, low-core and small touch devices never download the high LOD.
- Loading is progressive. The 5 MB LOD goes on screen first and the intro starts on it, after up to 1.5 s of grace so a fast connection opens on full detail. The 18 MB LOD streams in the background. `HighLoader` uploads its textures three per frame and pre-compiles its shaders, then the `<Detailed>` distance LOD takes over. Each model's rest pose is cached, so a swap during the exploded view doesn't corrupt the pivots.
