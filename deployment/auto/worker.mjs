// Public traffic can only read the active static file set. GitHub never receives a Sites credential.
import {createRemoteJWKSet, jwtVerify} from 'jose';

const REPO = 'c1917797-bit/CCN-insight';
const REF = 'refs/heads/main';
const ISSUER = 'https://token.actions.githubusercontent.com';
const WORKFLOW = REPO + '/.github/workflows/build.yml@' + REF;
const keys = createRemoteJWKSet(new URL(ISSUER + '/.well-known/jwks'));
const hash = /^[a-f0-9]{64}$/;
const root = 'business_insight/cloud_core/agent_orchestration/';
const TYPES = {html:'text/html',css:'text/css',js:'text/javascript',json:'application/json',csv:'text/csv',
  txt:'text/plain',md:'text/markdown',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',webp:'image/webp',
  svg:'image/svg+xml',pdf:'application/pdf',pptx:'application/vnd.openxmlformats-officedocument.presentationml.presentation'};
const type = path => TYPES[path.split('.').pop()];
const json = (obj,status=200) => Response.json(obj,{status,headers:{'cache-control':'no-store'}});
const error = (status,code) => json({error:code},status);
const positive = n => Number.isSafeInteger(n) && n>0;
const digest = async data => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),
  b=>b.toString(16).padStart(2,'0')).join('');

export async function identity(req, origin, verifier=keys) {
  const token = req.headers.get('x-ccn-identity');
  if (!token || token.length>12000) return null;
  const {payload:p} = await jwtVerify(token,verifier,{
    issuer:ISSUER, audience:origin, algorithms:['RS256'], requiredClaims:['exp','iat','nbf','sha','run_id','run_attempt'],
    maxTokenAge:360,clockTolerance:5
  });
  if (p.repository!==REPO || String(p.repository_id)!=='1428360629' || String(p.repository_owner_id)!=='315787757' ||
      p.ref!==REF || p.workflow_ref!==WORKFLOW || p.workflow_sha!==p.sha ||
      !['push','workflow_dispatch'].includes(p.event_name) || !/^[a-f0-9]{40}$/.test(p.sha) ||
      !positive(+p.run_id) || !positive(+p.run_attempt)) return null;
  return {sha:p.sha,run:+p.run_id,attempt:+p.run_attempt};
}

function validPacks(packs) {
  const entries = Object.entries(packs||{});
  return entries.length>0 && entries.length<=120 && entries.every(([id,n])=>hash.test(id)&&positive(n)&&n<=20*1024*1024);
}

export function validManifest(m, site, owner) {
  if (!m || m.schema!==1 || m.site!==site || !validPacks(m.packs) ||
      !Object.keys(owner).every(k=>m[k]===owner[k]) || !m.files || !m.files['index.html']) return false;
  const required = site==='agent' ? [root+'index.html',root+'ccn-versions.json',root+'ccn-page.js'] :
    ['ccn-page.js','ccn-versions.json','business_insight/cloud_core/compression-release.json','ai-infra/index.html',root+'index.html'];
  if (required.some(k=>!m.files[k])) return false;
  for (const [file,entry] of Object.entries(m.files)) {
    if (!/^[\w-][\w.-]*(\/[\w-][\w.-]*)*$/.test(file) || !Object.hasOwn(TYPES,file.split('.').pop()) ||
        !Array.isArray(entry) || entry.length!==5) return false;
    if (site==='agent' && !file.startsWith(root) && !['robots.txt','index.html'].includes(file)) return false;
    const [key,start,len,format,etag]=entry;
    if (!hash.test(key) || !Object.hasOwn(m.packs,key) || !Number.isSafeInteger(start) || start<0 || !positive(len) ||
        start+len>m.packs[key] || !['raw','gzip'].includes(format) || !hash.test(etag)) return false;
  }
  return true;
}

async function missing(bucket,packs) {
  const ids = Object.keys(packs), result=[];
  for(let i=0;i<ids.length;i+=5) await Promise.all(ids.slice(i,i+5).map(async id=>{
    if ((await bucket.head('packs/'+id))?.size!==packs[id]) result.push(id);
  }));
  return result;
}

const LIVE='release/current.json';
async function activate(bucket,owner,id) {
  const current=await bucket.get(LIVE);
  const old=current && await current.json();
  if (old && (old.run>owner.run || (old.run===owner.run && old.attempt>=owner.attempt))) {
    return old.id===id ? json({ok:true}) : error(409,'stale-run');
  }
  const pointer={...owner,id,previous:old?.id||null};
  const onlyIf=current ? {etagMatches:current.etag} : {etagDoesNotMatch:'*'};
  const ok=await bucket.put(LIVE,JSON.stringify(pointer),{onlyIf});
  return ok ? json({ok:true}) : error(409,'newer-release');
}

async function publish(req, route, bucket, cfg, authenticate) {
  const owner=await authenticate(req,cfg.origin).catch(()=>null);
  if (!owner) return error(403,'unauthorized');
  const pack=route.match(/^pack\/([a-f0-9]{64})$/);
  const limit=pack?20*1024*1024:3*1024*1024;
  if (+req.headers.get('content-length')>limit) return error(413,'limit');
  const bytes=await req.arrayBuffer();
  if (!bytes.byteLength || bytes.byteLength>limit) return error(413,'limit');
  if (pack) {
    if (await digest(bytes)!==pack[1]) return error(422,'digest');
    await bucket.put('packs/'+pack[1],bytes);
    return json({ok:true});
  }
  let m;
  try {m=JSON.parse(new TextDecoder().decode(bytes));} catch {return error(400,'bad-json');}
  if (!validPacks(m?.packs)) return error(422,'pack-list');
  if (route==='plan') return json({missing:await missing(bucket,m.packs)});
  if (!validManifest(m,cfg.site,owner)) return error(422,'manifest');
  const id=await digest(bytes);
  if (route==='prepare') {
    if ((await missing(bucket,m.packs)).length) return error(409,'missing-packs');
    await bucket.put('index/'+id,bytes);
    return json({ok:true});
  }
  if (route==='activate' && await bucket.head('index/'+id)) return activate(bucket,owner,id);
  return error(409,'not-prepared');
}

export function createGateway(cfg, seed, authenticate=identity) {
  // Cache only immutable manifests, never the active pointer.
  let cached;
  async function index(bucket,id) {
    if(cached?.id===id) return cached.files;
    const data=await bucket.get('index/'+id);
    if (!data) throw Error('Index not available');
    const {files}=await data.json();
    cached={id,files};
    return files;
  }
  return {async fetch(req,env) {
    const url=new URL(req.url), bucket=env.BUCKET;
    try {
      if(url.pathname.startsWith('/__ccn/')) {
        const route=url.pathname.slice('/__ccn/'.length);
        if(route==='status' && req.method==='GET'){
          const state=await bucket.get(LIVE);
          const {sha,run,attempt}=state ? await state.json() : {sha:cfg.sha,run:0,attempt:0};
          return json({site:cfg.site,sha,run,attempt,ready:!!state});
        }
        if(req.method!=='POST' || !/^(?:prepare|activate|plan|pack\/[a-f0-9]{64})$/.test(route)) return error(404,'route');
        return await publish(req,route,bucket,cfg,authenticate);
      }
      if(!['GET','HEAD'].includes(req.method)) return error(405,'method');
      let path;
      try{path=decodeURIComponent(url.pathname.slice(1));}catch{return error(400,'path');}
      if(!path || path.endsWith('/')) path+='index.html';
      const pointer=bucket && await bucket.get(LIVE);
      const current=pointer && await pointer.json();
      const files=current ? await index(bucket,current.id) : seed;
      if(!Object.hasOwn(files,path)){
        if(Object.hasOwn(files,path+'/index.html')) {
          url.pathname+='/';
          return Response.redirect(url.href,308);
        }
        if(Object.hasOwn(files,path+'.html')) path+='.html';
        else if(!Object.hasOwn(seed,path) || !/\/draft\.[a-f0-9]{12}\.(css|js)$/.test(path)) return error(404,'file');
      }
      const entry=current && files[path];
      const mime=type(path);
      const etag='"'+(entry ? entry[4] : cfg.sha+'-bootstrap')+'"';
      const headers=new Headers({'Content-Type':mime+(/^(text\/|application\/json)/.test(mime)?'; charset=utf-8':''),
        'ETag':etag,'Cache-Control':path.endsWith('.html')||path.endsWith('.json')?'no-cache, must-revalidate':'public, max-age=0, must-revalidate',
        'X-Content-Type-Options':'nosniff','X-CCN-Revision':current?.sha||cfg.sha});
      if(req.headers.get('If-None-Match')===etag) return new Response(null,{status:304,headers});
      if(req.method==='HEAD') return new Response(null,{headers});
      if(!entry) {
        const local=seed[path];
        if(local) {
          const compressed=Uint8Array.from(atob(local),c=>c.charCodeAt(0));
          return new Response(new Response(compressed).body.pipeThrough(new DecompressionStream('gzip')),{headers});
        }
        const raw=await fetch('https://raw.githubusercontent.com/'+REPO+'/'+cfg.sha+'/dist/'+path,
          {redirect:'error',headers:{'User-Agent':'CCN-bootstrap'}});
        if(!raw.ok)return error(503,'bootstrap');
        return new Response(raw.body,{headers});
      }
      const [pack,start,length,encoding]=entry;
      let offset=0,len=length,status=200;
      if(encoding==='raw'){
        headers.set('Accept-Ranges','bytes');
        const range=req.headers.get('range')?.match(/^bytes=(\d*)-(\d*)$/);
        if(range && (range[1]||range[2])){
          offset=range[1]?+range[1]:Math.max(0,length-(+range[2]));
          const end=range[1]&&range[2]?Math.min(+range[2],length-1):length-1;
          if(offset>end)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+length}});
          len=end-offset+1;
          headers.set('Content-Range','bytes '+offset+'-'+end+'/'+length);
          status=206;
        }
      }
      const data=await bucket.get('packs/'+pack,{range:{offset:start+offset,length:len}});
      if(!data) return error(503,'unavailable');
      return new Response(encoding==='gzip'?data.body.pipeThrough(new DecompressionStream('gzip')):data.body,{headers,status});
    } catch {return error(503,'service-unavailable');}
  }};
}
