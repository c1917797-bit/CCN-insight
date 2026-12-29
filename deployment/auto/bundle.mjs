// Pin a read-only boot edition for the short window before first activation.
import {build} from 'esbuild';
import {readFileSync,writeFileSync,readdirSync,statSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

const [site, dir, sha, output] = process.argv.slice(2);
const hosts = {ccn:'ccn-insight-four', agent:'cloud-core-agent-scheduling-preview'};
assert(Object.hasOwn(hosts,site) && /^[a-f0-9]{40}$/.test(sha));
const cfg={site,sha,origin:'https://'+hosts[site]+'.sunshinepmy.chatgpt.site'};
const files={};
for (const name of readdirSync(dir,{recursive:true}).sort()) {
  const full=path.join(dir,name);
  if (!statSync(full).isFile()) continue;
  const key=name.split(path.sep).join('/');
  if (!/^[\w-][\w.-]*(\/[\w-][\w.-]*)*$/.test(key)) throw Error('Invalid bootstrap path: '+key);
  const inline=site==='agent' || key.endsWith('ccn-versions.json') || key.endsWith('compression-release.json') ||
    (/\.(css|js|html)$/.test(key) && !key.startsWith('assets/') && !key.startsWith('ai-infra/compression-migration/'));
  files[key]=inline?gzipSync(readFileSync(full),{level:9}).toString('base64'):null;
}
assert(files['index.html']);
const entry='import {createGateway} from "./worker.mjs";export default createGateway('+
    JSON.stringify(cfg)+','+JSON.stringify(files)+');';
const result=await build({stdin:{contents:entry,resolveDir:path.dirname(fileURLToPath(import.meta.url))},
  bundle:true,format:'esm',target:'es2022',platform:'browser',minify:true,write:false});
const code=result.outputFiles[0].contents;
const gateway=(await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'))).default;
const page=await gateway.fetch(new Request(cfg.origin+'/'),{});
assert.equal(page.status,200);
assert.deepEqual(Buffer.from(await page.arrayBuffer()),readFileSync(path.join(dir,'index.html')));
writeFileSync(output,code);
console.log(site,Object.keys(files).length,'files in boot edition;',code.length,'bytes, gzip',gzipSync(code).length);
