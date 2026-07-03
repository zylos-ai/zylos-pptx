#!/usr/bin/env node
/**
 * Post-install hook for zylos-ppt-template
 *
 * - Creates data directories (library/)
 * - Creates default config.json
 * - Fetches the official Anthropic pptx toolchain (sparse clone, best-effort)
 * - Checks system dependencies and prints install hints
 */

import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';

const HOME = process.env.HOME;
const DATA_DIR = path.join(HOME, 'zylos/components/ppt-template');
const SKILL_DIR = path.join(HOME, 'zylos/.claude/skills/ppt-template');

console.log('[post-install] Running ppt-template setup...\n');

fs.mkdirSync(path.join(DATA_DIR, 'library'), { recursive: true });
console.log('  - library/');

const configPath = path.join(DATA_DIR, 'config.json');
if (!fs.existsSync(configPath)) {
  fs.writeFileSync(configPath, JSON.stringify({ default_template: null }, null, 2));
  console.log('  - config.json created');
}

// Fetch official toolchain (best-effort; skill re-runs bootstrap on first use)
try {
  execSync(`bash ${path.join(SKILL_DIR, 'scripts/bootstrap_official.sh')}`, {
    stdio: 'inherit', timeout: 120000,
  });
} catch {
  console.log('  ! Could not fetch the official pptx toolchain now (network?).');
  console.log('    It will be fetched on first use via scripts/bootstrap_official.sh');
}

// Dependency checks
const checks = [
  ['python3 -c "import PIL, defusedxml"', 'python deps missing → pip3 install --user --break-system-packages pillow defusedxml'],
  ['soffice --version', 'LibreOffice missing → sudo apt-get install -y libreoffice-impress'],
  ['pdftoppm -v', 'poppler missing → sudo apt-get install -y poppler-utils'],
  ['python3 -c "import pptx"', 'python-pptx missing (optional, used for quick inspection) → pip3 install --user --break-system-packages python-pptx'],
];
console.log('\nDependency checks:');
for (const [cmd, hint] of checks) {
  try {
    execSync(cmd, { stdio: 'ignore' });
    console.log(`  ok: ${cmd.split(' ')[0]} (${cmd.includes('import') ? cmd.match(/import (.*)"/)[1] : 'binary'})`);
  } catch {
    console.log(`  MISSING: ${hint}`);
  }
}

console.log('\n[post-install] Complete!');
