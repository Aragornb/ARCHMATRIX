import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import esbuild from 'esbuild';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const DIST = path.join(ROOT, 'dist');

fs.mkdirSync(DIST, { recursive: true });

// 1. Bundle UI JS into memory and inline into template.html -> dist/app.html
const uiResult = await esbuild.build({
  entryPoints: [path.join(ROOT, 'src', 'ui', 'app.js')],
  bundle: true,
  minify: true,
  format: 'iife',
  platform: 'browser',
  target: ['es2022'],
  write: false,
});

const bundledJs = uiResult.outputFiles[0].text;
const cssText = fs.readFileSync(path.join(ROOT, 'src', 'ui', 'styles.css'), 'utf8');
const templateHtml = fs.readFileSync(path.join(ROOT, 'src', 'ui', 'template.html'), 'utf8');

const finalHtml = templateHtml
  .replace('/* __INLINE_CSS__ */', cssText)
  .replace('/* __INLINE_JS__ */', () => bundledJs);

const appHtmlPath = path.join(DIST, 'app.html');
fs.writeFileSync(appHtmlPath, finalHtml, 'utf8');

// 2. Copy server.mjs & telemetry.mjs to dist/ (preserving node_modules & node:sqlite ESM imports cleanly)
fs.copyFileSync(path.join(ROOT, 'src', 'telemetry.mjs'), path.join(DIST, 'telemetry.mjs'));
fs.copyFileSync(path.join(ROOT, 'src', 'server.mjs'), path.join(DIST, 'server.mjs'));

const sizeKb = (Buffer.byteLength(finalHtml, 'utf8') / 1024).toFixed(1);
console.log(`Built dist/app.html (${sizeKb} KiB), dist/server.mjs, dist/telemetry.mjs`);
