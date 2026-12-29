// Local release tests. No network, runner credentials or production storage.
import {test, before, after} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {generateKeyPair, SignJWT} from 'jose';
import {createGateway, identity, validManifest} from './worker.mjs';

const origin = 'https://reader.example.test';
const cfg = {site:'ccn', origin, sha:'0'.repeat(40)};
const agent = 'business_insight/cloud_core/agent_orchestration/';
const checksum = bytes => createHash('sha256').update(bytes).digest('hex');
const owner = (run=1, attempt=1) => ({run, attempt, sha:String(run).padStart(40, 'a')});
const network = globalThis.fetch;
let pair;
before(async () => {
  globalThis.fetch = async () => { throw Error('Unexpected network request'); };
  pair = await generateKeyPair('RS256');
});
after(() => {globalThis.fetch = network;});

class Bucket {
  objects = new Map();
  async get(name, {range}={}) {
    let bytes = this.objects.get(name);
    if (!bytes) return null;
    if (range) bytes = bytes.subarray(range.offset, range.offset + range.length);
    return {size:bytes.length, etag:checksum(bytes), body:new Response(bytes).body,
            json:async () => JSON.parse(bytes.toString())};
  }
  async head(name) {
    const bytes = this.objects.get(name);
    return bytes ? {size:bytes.length, etag:checksum(bytes)} : null;
  }
  async put(name, data, {onlyIf}={}) {
    const current = this.objects.get(name);
    if (onlyIf?.etagDoesNotMatch === '*' && current) return null;
    if (onlyIf?.etagMatches && (!current || checksum(current)!==onlyIf.etagMatches)) return null;
    this.objects.set(name, Buffer.from(data));
    return this.head(name);
  }
}

function bundle(revision=owner(), site='ccn') {
  const values = {
    'index.html':'home '+revision.run, 'ccn-page.js':'boot()', 'ccn-versions.json':'{}',
    'business_insight/cloud_core/compression-release.json':'{}', 'ai-infra/index.html':'技术地图',
    'ai-infra/detail.html':'专题', 'asset.pdf':'0123456789', [agent+'index.html']:'Agent',
    [agent+'ccn-page.js']:'boot()', [agent+'ccn-versions.json']:'{}'
  };
  let blob = Buffer.alloc(0);
  const files = {};
  for (const [path, content] of Object.entries(values)) {
    if (site==='agent' && path!=='index.html' && !path.startsWith(agent)) continue;
    const raw = path.endsWith('.pdf');
    const data = raw ? Buffer.from(content) : gzipSync(content);
    files[path] = [null, blob.length, data.length, raw ? 'raw' : 'gzip', checksum(content)];
    blob = Buffer.concat([blob,data]);
  }
  const id = checksum(blob);
  for (const entry of Object.values(files)) entry[0] = id;
  return {blob, id, manifest:{schema:1,site,...revision,files,packs:{[id]:blob.length}}};
}

function setup(site='ccn', authenticate) {
  const bucket = new Bucket();
  const seed = {'index.html':gzipSync('bootstrap').toString('base64')};
  let activeOwner = owner();
  const gateway = createGateway({...cfg,site}, seed, authenticate || (async () => activeOwner));
  const read = (path,options={}) => gateway.fetch(new Request(origin+path,options), {BUCKET:bucket});
  const send = (op,body) => read('/__ccn/'+op, {method:'POST',
    body:Buffer.isBuffer(body) ? body : JSON.stringify(body)});
  async function stage(revision=owner()) {
    activeOwner = revision;
    const pack = bundle(revision,site);
    assert.equal((await send('pack/'+pack.id,pack.blob)).status,200);
    assert.equal((await send('prepare',pack.manifest)).status,200);
    return pack.manifest;
  }
  async function activate(manifest, status=200) {
    const {sha,run,attempt} = manifest;
    activeOwner={sha,run,attempt};
    assert.equal((await send('activate',manifest)).status,status);
  }
  return {bucket,read,send,stage,activate};
}

test('GitHub OIDC binds the job to this repository, workflow, branch, revision and site', async () => {
  const repo='c1917797-bit/CCN-insight';
  const base = {iss:'https://token.actions.githubusercontent.com', aud:origin, repository:repo,
    repository_id:'1428360629',repository_owner_id:'315787757',ref:'refs/heads/main',
    workflow_ref:repo+'/.github/workflows/build.yml@refs/heads/main', event_name:'push',
    workflow_sha:owner().sha, sha:owner().sha, run_id:'1',run_attempt:'1'};
  async function verify(overrides) {
    const t=Math.floor(Date.now()/1000);
    const token=await new SignJWT({...base,iat:t,nbf:t,exp:t+180,...overrides})
      .setProtectedHeader({alg:'RS256'}).sign(pair.privateKey);
    return identity(new Request(origin,{headers:{'x-ccn-identity':token}}),origin,pair.publicKey);
  }
  assert.deepEqual(await verify({}),owner());
  assert.deepEqual(await verify({event_name:'workflow_dispatch'}),owner());
  for (const bad of [{repository:'other/repo'},{repository_owner_id:'55'},{repository_id:'66'},
    {workflow_ref:repo+'/other.yml@refs/heads/main'},{workflow_sha:cfg.sha},{ref:'refs/heads/dev'},
    {event_name:'pull_request'},{run_attempt:'0'},{run_id:'-1'}]) {
    assert.equal(await verify(bad),null);
  }
  for (const bad of [{aud:'https://other.example.test'},{iss:'https://example.test'},{exp:1},{iat:1}]) {
    await assert.rejects(verify(bad));
  }
});

test('missing or invalid identity cannot publish anything',async () => {
  for (const auth of [identity, async () => { throw Error('bad identity'); }]) {
    const {send,read,bucket}=setup('ccn',auth);
    for(const action of ['plan','pack/'+'a'.repeat(64),'prepare','activate']) {
      assert.equal((await send(action,{})).status,403);
    }
    assert.equal(bucket.objects.size,0);
    assert.equal((await read('/__ccn/activate')).status,404);
    assert.equal((await read('/',{method:'POST'})).status,405);
    assert.equal((await read('/__ccn/status')).headers.get('cache-control'),'no-store');
  }
});

test('invalid manifest, corrupt or missing packs cannot change the active revision',async () => {
  const {send,read,activate}=setup();
  const {id,manifest}=bundle();
  const plan=await send('plan',{packs:manifest.packs});
  assert.deepEqual(await plan.json(),{missing:[id]});
  assert.equal((await send('pack/'+id,Buffer.from('bad'))).status,422);
  assert.equal((await send('prepare',manifest)).status,409);
  await activate(manifest,409);
  for(const change of [m=>{m.site='agent';},m=>{m.sha=cfg.sha;},m=>{m.schema=2;},
    m=>{delete m.files['index.html'];},m=>{m.files['../data.json']=m.files['ccn-page.js'];},
    m=>{m.files['file.py']=m.files['ccn-page.js'];},m=>{m.files['index.html'][1]=-1;},
    m=>{m.files['index.html'][2]=m.packs[id]+1;},m=>{m.files['index.html'][3]='bad';},
    m=>{m.packs[id]=21*1024**2;}]) {
    const bad=structuredClone(manifest);
    change(bad);
    assert.equal((await send('prepare',bad)).status,422);
  }
  assert.equal(await (await read('/')).text(),'bootstrap');
  assert.equal((await (await read('/__ccn/status')).json()).ready,false);
});

test('prepare is invisible, activation is atomic and stale runs cannot overwrite the release',async () => {
  const {bucket,read,stage,activate,send}=setup();
  const one=await stage();
  assert.equal(await (await read('/')).text(),'bootstrap');
  assert.deepEqual(await (await send('plan',{packs:one.packs})).json(),{missing:[]});
  await activate(one);
  const two=await stage(owner(2));
  assert.equal(await (await read('/')).text(),'home 1');
  await activate(two);
  assert.equal(await (await read('/')).text(),'home 2');
  await activate(two); // retried delivery
  await activate(one,409);
  const rerun=await stage(owner(2,2));
  await activate(rerun);
  await activate(two,409);
  assert.deepEqual(await (await read('/__ccn/status?check=now')).json(),{site:'ccn',...owner(2,2),ready:true});
  const third=await stage(owner(3));
  const put=bucket.put.bind(bucket);
  bucket.put=async (...args) => args[2]?.onlyIf ? null : put(...args);
  await activate(third,409);
  assert.equal(await (await read('/')).text(),'home 2');
});

test('serve canonical routes, anchors, gzip, cache validation and range reads within packs',async () => {
  const {read,stage,activate}=setup();
  await activate(await stage());
  const redirect=await read('/ai-infra?topic=kv');
  assert.equal(redirect.status,308);
  assert.equal(redirect.headers.get('location'),origin+'/ai-infra/?topic=kv');
  assert.equal(await (await read('/ai-infra/')).text(),'技术地图');
  const response=await read('/ai-infra/detail?version=1#anchor');
  assert.equal(response.status,200);
  assert.match(response.headers.get('content-type'),/^text\/html/);
  assert.match(response.headers.get('cache-control'),/must-revalidate/);
  assert.equal(response.headers.get('x-ccn-revision'),owner().sha);
  assert.equal(await response.text(),'专题');
  const etag=response.headers.get('etag');
  assert.equal((await read('/ai-infra/detail.html',{headers:{'if-none-match':etag}})).status,304);
  assert.equal((await read('/ccn-page.js',{method:'HEAD'})).body,null);
  assert.equal((await read('/.git/config')).status,404);
  assert.equal((await read('/%XX')).status,400);
  for (const [range,want] of [['2-6','23456'],['-3','789'],['8-','89']]) {
    const resp=await read('/asset.pdf',{headers:{range:'bytes='+range}});
    assert.equal(resp.status,206);
    assert.match(resp.headers.get('content-range'),/^bytes \d+-\d+\/10$/);
    assert.equal(await resp.text(),want);
  }
  assert.equal((await read('/asset.pdf',{headers:{range:'bytes=99-'}})).status,416);
});

test('Agent restricts paths to its own payload and serves its direct entry',async () => {
  const {read,stage,activate}=setup('agent');
  const data=await stage();
  await activate(data);
  assert.equal(await (await read('/'+agent+'#analysis')).text(),'Agent');
  data.files['other.html']=data.files['index.html'];
  assert.equal(validManifest(data,'agent',owner()),false);
});
