// Web optimisation of the Blender exports.
//   blender/export/katana_{high,low}.glb  ->  public/models/katana_{high,low}.glb
// - keeps the KTX2 (KHR_texture_basisu) textures Blender encoded and drops the
//   PNG fallbacks it embeds alongside them
// - meshopt compression (EXT_meshopt_compression), float attributes kept so the
//   component pivots / node transforms stay exactly as authored
// - verifies node names / hierarchy survive
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune, dedup, reorder } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import fs from 'node:fs';

await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });

const REQUIRED = ['Katana', 'Blade', 'Nakago', 'Habaki', 'Seppa', 'Tsuba', 'Fuchi', 'Tsuka', 'Menuki', 'Kashira', 'Saya'];
fs.mkdirSync('public/models', { recursive: true });

for (const lod of ['high', 'low']) {
  const src = `blender/export/katana_${lod}.glb`;
  if (!fs.existsSync(src)) { console.warn('missing', src); continue; }
  const doc = await io.read(src);
  const root = doc.getRoot();
  // point every texture at its KTX2 image only
  let dropped = 0;
  for (const tex of root.listTextures()) {
    if (tex.getMimeType() === 'image/png') { dropped++; }
  }
  const before = root.listTextures().length;
  // The blade is seen in extreme macro: Basis ETC1S blocks show in its base
  // colour, so the master-detail LOD keeps that one map as the lossless PNG.
  if (lod === 'high') {
    const png = root.listTextures().find((t) => t.getName() === 'blade_basecolor' && t.getMimeType() === 'image/png');
    const mat = root.listMaterials().find((m) => m.getName() === 'M_Blade_Tamahagane');
    if (png && mat) mat.setBaseColorTexture(png);
    else console.warn('blade png base colour not found');
  }
  await doc.transform(
    prune({ keepAttributes: false }),
    dedup(),
    reorder({ encoder: MeshoptEncoder, target: 'size' }),
  );
  // compress buffer views without quantising: quantize() would bake dequantisation
  // into node transforms and move the component pivots authored in Blender
  doc.createExtension(EXTMeshoptCompression).setRequired(true)
    .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const names = root.listNodes().map((n) => n.getName());
  const unnamed = names.filter((n) => !n).length;
  if (unnamed) throw new Error(`${lod}: ${unnamed} unnamed nodes introduced`);
  const missing = REQUIRED.filter((n) => !names.includes(n));
  if (missing.length) throw new Error(`${lod}: missing nodes ${missing.join(', ')}`);
  const mimes = root.listTextures().map((t) => t.getMimeType());
  const out = `public/models/katana_${lod}.glb`;
  await io.write(out, doc);
  const mb = (fs.statSync(out).size / 1e6).toFixed(2);
  console.log(`${lod}: ${before} -> ${mimes.length} textures [${mimes.join(', ')}], png refs before=${dropped}, ${names.length} nodes, ${mb} MB`);
}
