/** Anatomy hotspots. `node` is the glTF node the camera focuses on; `at` is an
 *  optional offset (sword space, metres) from that node's bounding-box centre,
 *  or an absolute sword-space point for features that are part of the blade. */
export type Part = {
  id: string;
  kanji: string;
  romaji: string;
  title: string;
  body: string;
  spec: [string, string][];
  node?: string;
  point?: [number, number, number];
  dist: number;
};

export const PARTS: Part[] = [
  {
    id: 'kissaki',
    kanji: '切先',
    romaji: 'Kissaki',
    title: 'The point',
    body: 'The fukura curves into the point. The yokote ridge separates the kissaki from the body of the blade, and the boshi, the hamon inside the point, turns back towards the spine.',
    spec: [['Length', '37 mm'], ['Boshi', 'Komaru, turning back'], ['Polish', 'Narume (misted)']],
    point: [0.445, 0.06, 0.004],
    dist: 0.16,
  },
  {
    id: 'hamon',
    kanji: '刃文',
    romaji: 'Hamon',
    title: 'Temper line',
    body: 'Clay-tempered choji-midare: clove-shaped heads over a gentle notare wave. Nioi mist forms the boundary, with nie crystals scattered just above it and ashi lines running down towards the edge.',
    spec: [['Pattern', 'Choji-midare'], ['Activity', 'Nioi, nie, ashi, sunagashi'], ['Ground', 'Itame hada']],
    point: [0.08, -0.0045, 0.004],
    dist: 0.14,
  },
  {
    id: 'shinogi',
    kanji: '鎬',
    romaji: 'Shinogi',
    title: 'Ridge line',
    body: 'The ridge marks the thickest point of the blade. Below it the ji is polished to show the grain; above it the shinogi-ji and iori-mune are burnished to a dark mirror.',
    spec: [['Section', 'Shinogi-zukuri'], ['Kasane', '7.4 → 5.3 mm'], ['Mune', 'Iori (roof-shaped)']],
    point: [-0.06, 0.006, 0.0035],
    dist: 0.14,
  },
  {
    id: 'habaki',
    kanji: 'ハバキ',
    romaji: 'Habaki',
    title: 'Blade collar',
    body: 'A gold-foiled copper wedge that locks the blade in the scabbard mouth and transfers the shock of a cut into the guard. Its surface carries diagonal neko-gaki file strokes.',
    spec: [['Material', 'Copper, gold foil'], ['Finish', 'Neko-gaki'], ['Length', '34.5 mm']],
    node: 'Habaki',
    dist: 0.16,
  },
  {
    id: 'seppa',
    kanji: '切羽',
    romaji: 'Seppa',
    title: 'Spacers',
    body: 'A pair of gold-faced washers on either side of the guard. They take up tolerance so that the habaki, tsuba and fuchi seat without rattling.',
    spec: [['Count', 'Two'], ['Thickness', '1.8 mm each']],
    node: 'Seppa',
    dist: 0.15,
  },
  {
    id: 'tsuba',
    kanji: '鍔',
    romaji: 'Tsuba',
    title: 'Guard',
    body: 'Hammered iron with an openwork design of a crescent moon over autumn grass. Gold nunome-zogan wind lines are inlaid in the upper field and grass stems are engraved between the cut-outs.',
    spec: [['Material', 'Iron, gold inlay'], ['Form', 'Nagamaru, 74 × 79 mm'], ['Technique', 'Sukashi, kebori, nunome']],
    node: 'Tsuba',
    dist: 0.2,
  },
  {
    id: 'fuchi',
    kanji: '縁',
    romaji: 'Fuchi',
    title: 'Collar',
    body: 'A shakudo collar that caps the front of the handle. The surface is punched with nanako, rows of tiny fish-roe domes, which catch light like fine sand.',
    spec: [['Alloy', 'Shakudo (Cu–Au)'], ['Ground', 'Nanako']],
    node: 'Fuchi',
    dist: 0.13,
  },
  {
    id: 'tsuka',
    kanji: '柄',
    romaji: 'Tsuka',
    title: 'Handle',
    body: 'A wooden core covered in white samegawa ray skin, with the large nodules running down each face. It is wrapped in silk tsuka-ito tied in the hineri-maki pattern, which forms the diamond openings.',
    spec: [['Wrap', 'Silk, hineri-maki'], ['Skin', 'Samegawa'], ['Length', '26 cm']],
    node: 'Tsuka',
    dist: 0.34,
  },
  {
    id: 'menuki',
    kanji: '目貫',
    romaji: 'Menuki',
    title: 'Grip ornaments',
    body: 'Gold dragonflies, the kachimushi or “victory insect”, sit under the wrap and fill the palm. They show through the diamond openings on each face.',
    spec: [['Motif', 'Kachimushi'], ['Material', 'Gold, shakudo eyes']],
    node: 'Menuki_Ura',
    dist: 0.12,
  },
  {
    id: 'mekugi',
    kanji: '目釘',
    romaji: 'Mekugi',
    title: 'Retaining peg',
    body: 'A tapered bamboo peg that passes through the handle and the mekugi-ana hole in the tang. It is the only thing holding the blade in its mounts.',
    spec: [['Material', 'Smoked bamboo'], ['Ø', '5.8 mm']],
    node: 'Mekugi',
    dist: 0.1,
  },
  {
    id: 'kashira',
    kanji: '頭',
    romaji: 'Kashira',
    title: 'Pommel cap',
    body: 'A shakudo pommel cap that matches the fuchi. The silk is laced through its gold shitodome eyelets to lock the wrap at the end of the handle.',
    spec: [['Alloy', 'Shakudo'], ['Eyelets', 'Gold shitodome']],
    node: 'Kashira',
    dist: 0.13,
  },
  {
    id: 'nakago',
    kanji: '茎',
    romaji: 'Nakago',
    title: 'Tang',
    body: 'Hidden inside the handle. It is left unpolished, with a dark patina and slanted yasurime file marks, and is pierced by the mekugi-ana. Use the exploded view to see it.',
    spec: [['Length', '214 mm'], ['Yasurime', 'Katte-sagari'], ['Tip', 'Kurijiri']],
    node: 'Nakago',
    dist: 0.3,
  },
];

export const EXPLODE_ORDER = [
  'Blade',
  'Habaki',
  'Seppa_Front',
  'Tsuba',
  'Seppa_Rear',
  'Fuchi',
  'Menuki_Omote',
  'Menuki_Ura',
  'Tsuka',
  'Kashira',
  'Nakago',
] as const;

/** Exploded offsets in sword space (x along the blade, y up, z towards the viewer). */
export const EXPLODE: Record<string, [number, number, number]> = {
  Blade: [0.2, 0.0, 0],
  Nakago: [0.2, -0.085, 0],
  Habaki: [0.125, 0, 0],
  Seppa_Front: [0.075, 0, 0],
  Tsuba: [0.035, 0, 0],
  Seppa_Rear: [0.0, 0, 0],
  Fuchi: [-0.045, 0, 0],
  Tsuka: [-0.12, 0, 0],
  Menuki_Omote: [-0.12, 0.06, -0.05],
  Menuki_Ura: [-0.12, 0.06, 0.05],
  Kashira: [-0.2, 0, 0],
};
