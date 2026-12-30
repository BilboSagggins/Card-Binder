// Text fingerprints for the Page ideas art themes, from the same AI (CLIP ViT-B/16) the card fingerprints come from
import { AutoTokenizer, CLIPTextModelWithProjection } from '@huggingface/transformers';
import fs from 'fs';
const MODEL = 'Xenova/clip-vit-base-patch16';
const T = [
 ['ocean', '🌊', 'Ocean & water', ['the ocean with big waves', 'deep blue water underwater', 'a lake with water splashing']],
 ['fire', '🔥', 'Fire & flames', ['bright orange flames and fire', 'a volcano with lava', 'burning fire and embers']],
 ['night', '🌙', 'Night sky', ['a night sky with stars and the moon', 'a dark starry night', 'the full moon at night']],
 ['space', '🌌', 'Outer space', ['outer space with planets and galaxies', 'a cosmic nebula in space']],
 ['forest', '🌲', 'Forest & nature', ['a green forest with trees', 'a jungle with leaves and plants', 'grass and trees in nature']],
 ['flowers', '🌸', 'Flowers & blossoms', ['a field of colorful flowers', 'pink cherry blossoms', 'a flower garden']],
 ['snow', '❄️', 'Snow & ice', ['snow and ice in winter', 'a frozen icy landscape', 'falling snowflakes']],
 ['sky', '☁️', 'Sky & clouds', ['flying in a bright blue sky with clouds', 'fluffy white clouds in the sky']],
 ['sunset', '🌅', 'Sunset glow', ['an orange and purple sunset', 'golden hour sunset over the horizon']],
 ['city', '🏙️', 'City & streets', ['a city street with buildings', 'a town with houses and shops', 'skyscrapers in a city']],
 ['storm', '⚡', 'Lightning & storms', ['lightning bolts in a thunderstorm', 'crackling yellow electricity', 'dark storm clouds with lightning']],
 ['spooky', '👻', 'Spooky & dark', ['a dark spooky haunted scene', 'shadows and ghosts at night', 'a creepy purple and black atmosphere']],
 ['pastel', '🍬', 'Soft pastel', ['soft pastel pink and blue colors', 'a cute sweet pastel scene']],
 ['gold', '✨', 'Gold & shiny', ['a shiny gold metallic card', 'glittering gold sparkles']],
 ['rainbow', '🌈', 'Rainbow', ['bright rainbow colors', 'a colorful rainbow gradient']],
 ['mountain', '⛰️', 'Mountains & rocks', ['rocky mountains and cliffs', 'a canyon with big rocks', 'a desert with sand dunes']],
 ['cozy', '🏠', 'Cozy indoors', ['a cozy room inside a house', 'a bedroom with toys and furniture', 'a kitchen or living room indoors']],
 ['people', '🧑', 'Trainers & friends', ['a person standing with their pokemon', 'a girl and her pokemon together', 'a boy hugging his pokemon']],
 ['sleepy', '😴', 'Sleepy & relaxed', ['a pokemon sleeping peacefully', 'resting and relaxing in a calm scene']],
 ['food', '🍰', 'Food & treats', ['food and treats on a table', 'eating fruit and sweets']],
 ['autumn', '🍂', 'Autumn leaves', ['orange and red autumn leaves', 'a fall forest with falling leaves']],
];
const tok = await AutoTokenizer.from_pretrained(MODEL);
const model = await CLIPTextModelWithProjection.from_pretrained(MODEL, { dtype: 'fp32' });
const norm = v => { const s = Math.sqrt(v.reduce((a, x) => a + x * x, 0)) || 1; return v.map(x => x / s); };
const themes = [];
for (const [key, emoji, label, prompts] of T) {
  const texts = prompts.map(p => `pokemon card art of ${p}`);
  const { text_embeds } = await model(tok(texts, { padding: true, truncation: true }));
  const d = text_embeds.dims[1], data = text_embeds.data, acc = new Array(d).fill(0);
  for (let i = 0; i < texts.length; i++) norm(Array.from(data.slice(i * d, (i + 1) * d))).forEach((x, k) => { acc[k] += x; });
  themes.push({ key, emoji, label, v: norm(acc).map(x => Math.round(x * 1e4) / 1e4) });
}
fs.mkdirSync('out', { recursive: true });
fs.writeFileSync('out/themes.json', JSON.stringify({ model: MODEL, made: new Date().toISOString(), themes }));
console.log('wrote out/themes.json', fs.statSync('out/themes.json').size, 'themes', themes.length);
