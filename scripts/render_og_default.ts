/**
 * Default Open Graph card. Regenerates public/og-default.png.
 *
 * The mark is the six-petal path from public/logo-lockup.svg. The wordmark
 * colors are that file's ink (#1d2a1c) and rust (#b8513a). The card background
 * is the manifest cream (#EFE6D2) already used by the previous default image.
 * Instrument Serif and Cormorant Garamond are not shipped in this repo, so
 * the type is Liberation Serif, the installed metric-compatible serif.
 *
 * Run: npx tsx scripts/render_og_default.ts
 */
import { writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import sharp from "sharp";

const WIDTH = 1200;
const HEIGHT = 630;
const TAGLINE = "State inspection records for licensed care homes";

const PETAL =
  "M0,-44 C 5.4,-30 5.4,-14 1.6,-2 C 0.8,-0.6 -0.8,-0.6 -1.6,-2 C -5.4,-14 -5.4,-30 0,-44 Z";

const svg = `<?xml version="1.0" encoding="UTF-8"?>
<svg width="${WIDTH}" height="${HEIGHT}" viewBox="0 0 ${WIDTH} ${HEIGHT}" xmlns="http://www.w3.org/2000/svg">
  <rect width="${WIDTH}" height="${HEIGHT}" fill="#EFE6D2"/>
  <g transform="translate(600 188) scale(1.55)" fill="#1d2a1c">
    <g transform="rotate(0)"><path d="${PETAL}"/></g>
    <g transform="rotate(60)"><path d="${PETAL}"/></g>
    <g transform="rotate(120)"><path d="${PETAL}"/></g>
    <g transform="rotate(180)"><path d="${PETAL}"/></g>
    <g transform="rotate(240)"><path d="${PETAL}"/></g>
    <g transform="rotate(300)"><path d="${PETAL}"/></g>
    <circle r="3.2"/>
  </g>
  <text x="600" y="360" text-anchor="middle" font-family="Liberation Serif, Georgia, 'Times New Roman', serif" font-size="68" font-weight="600" fill="#1d2a1c" letter-spacing="-0.5">Starlynn<tspan font-style="italic" font-weight="500" fill="#b8513a">Care</tspan></text>
  <text x="600" y="448" text-anchor="middle" font-family="Liberation Serif, Georgia, 'Times New Roman', serif" font-size="30" font-style="italic" fill="#777161">${TAGLINE}</text>
</svg>`;

async function main(): Promise<void> {
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
  const out = path.join(root, "public/og-default.png");
  const png = await sharp(Buffer.from(svg)).png().toBuffer();
  const meta = await sharp(png).metadata();
  if (meta.width !== WIDTH || meta.height !== HEIGHT) {
    throw new Error(`expected ${WIDTH}x${HEIGHT}, got ${meta.width}x${meta.height}`);
  }
  writeFileSync(out, png);
  console.log(`wrote ${out} ${meta.width}x${meta.height} ${png.length} bytes`);
  console.log(`text: ${TAGLINE}`);
  console.log("colors: background #EFE6D2, ink #1d2a1c, rust #b8513a, tagline #777161");
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
