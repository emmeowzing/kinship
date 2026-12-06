import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Preserve supplied notices for runtime dependencies bundled into the static artifact.
console.error('INFO Collecting bundled dependency license notices');
const root = fileURLToPath(new URL('../', import.meta.url));
const lock = JSON.parse(await readFile(path.join(root, 'package-lock.json'), 'utf8'));
const notices = ['Third-party notices for the Kinship family explorer.\nOriginal packages retain their own licenses and copyrights.\n'];
notices.push('GitHub mark: GitHub Logos/SVG/GitHub_Invertocat_Black.svg from https://brand.github.com/GitHub_Logos.zip\nGitHub is a trademark of GitHub, Inc. Logo guidance: https://brand.github.com/foundations/logo\n');
for (const [directory, record] of Object.entries(lock.packages).sort(([a], [b]) => a.localeCompare(b))) {
  if (!directory.startsWith('node_modules/') || record.dev) continue;
  const location = path.join(root, directory);
  const metadata = JSON.parse(await readFile(path.join(location, 'package.json'), 'utf8'));
  const names = (await readdir(location)).filter(name => /^(licen[cs]e|copying|ofl)(\.|$)/i.test(name));
  notices.push(`\n${metadata.name} ${metadata.version}\nLicense: ${typeof metadata.license === 'string' ? metadata.license : JSON.stringify(metadata.license)}\n`);
  for (const name of names.sort()) notices.push(await readFile(path.join(location, name), 'utf8'));
}
await mkdir(path.join(root, 'public'), { recursive: true });
await writeFile(path.join(root, 'public', 'THIRD_PARTY_NOTICES.txt'), notices.join('\n'));
console.error('INFO Bundled dependency notices retained');
