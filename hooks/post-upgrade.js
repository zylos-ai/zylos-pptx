#!/usr/bin/env node
/**
 * Post-upgrade hook for zylos-ppt-template.
 * Data (library/, config.json) is preserved by the CLI; nothing else to migrate.
 * Re-run dependency/toolchain checks via the post-install logic.
 */
import { execSync } from 'node:child_process';
import path from 'node:path';

const SKILL_DIR = path.join(process.env.HOME, 'zylos/.claude/skills/ppt-template');
try {
  execSync(`node ${path.join(SKILL_DIR, 'hooks/post-install.js')}`, { stdio: 'inherit' });
} catch {
  console.log('[post-upgrade] post-install checks failed; run them manually if needed.');
}
