// Runs in the existing Sites checkout. The previous edition remains in previous-static/.
import {readFileSync, mkdirSync, copyFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const manifest=JSON.parse(readFileSync('.openai/hosting.json','utf8'));
assert(!manifest.static && manifest.r2==='BUCKET' && manifest.project_id);
const app=(await import('./gateway.mjs')).default;
assert.equal(typeof app.fetch,'function');
mkdirSync('dist/server',{recursive:true});
mkdirSync('dist/.openai',{recursive:true});
copyFileSync('ccn-publish/gateway.mjs','dist/server/index.js');
copyFileSync('.openai/hosting.json','dist/.openai/hosting.json');
