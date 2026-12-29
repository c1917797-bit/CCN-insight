"""Check maintained UI delivery, local corpus/shards and exact report assets."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compression_store import ROOT,DATA,records,content_version

source=ROOT/'original-reader/site';target=ROOT/'dist';module=target/'business_insight/cloud_core'
meta=json.loads((module/'local-content/manifest.json').read_text(encoding='utf-8'))
assert meta['content_version']==content_version()
adapter=(ROOT/'content/original-content-adapter.js').read_bytes()
assert (module/'local-content-adapter.js').read_bytes()==adapter
adapter_sha=hashlib.sha256(adapter).hexdigest()[:16]
from scripts.build_original_reader import reader_fingerprint
release=json.loads((module/'compression-release.json').read_text(encoding='utf-8'))
ui_digest=reader_fingerprint(source,ROOT/'content/original-content-adapter.js',meta['content_version'],module/'local-content/monthly-digests')
assert release['ui_revision']==ui_digest and release['reader_revision']==meta['revision']
injection=f'\n<script src="local-content-adapter.js?v={meta["revision"]}&amp;script={adapter_sha}&amp;ui={ui_digest}"></script>'.encode()
checked=0
for path in source.rglob('*'):
    if not path.is_file():continue
    relative=path.relative_to(source);actual=(target/relative).read_bytes();expected=path.read_bytes()
    if path.suffix=='.html' and relative.parts[:2]==('business_insight','cloud_core'):
        assert injection in actual, 'Missing release-specific adapter: '+str(relative)
        actual=actual.replace(injection,b'',1)
    assert actual==expected,'Original UI changed: '+str(relative)
    checked+=1
for name,table in meta['tables'].items():
    values=json.loads((module/'local-content/tables'/(name+'.json')).read_text(encoding='utf-8'))
    assert values==records(name) and len(values)==table['count'],name
    if table.get('shards'):
        sharded=[r for prefix in table['shards'] for r in json.loads((module/'local-content/shards'/name/(prefix+'.json')).read_text(encoding='utf-8'))]
        assert sorted(sharded,key=lambda r:r['key'])==sorted(values,key=lambda r:r['key']),name
        for prefix in table['shards']:
            for row in json.loads((module/'local-content/shards'/name/(prefix+'.json')).read_text(encoding='utf-8')):
                assert hashlib.sha256(row['key'].encode()).hexdigest().startswith(prefix)
assets=json.loads((DATA/'assets.json').read_text(encoding='utf-8'))['assets']
for asset in assets:
    assert hashlib.sha256((target/asset['source_path'].lstrip('/')).read_bytes()).hexdigest()==asset['sha256']
print('PASS:',checked,'reader source files delivered with transport injection;',len(meta['tables']),'tables;',len(assets),'matching report assets')
