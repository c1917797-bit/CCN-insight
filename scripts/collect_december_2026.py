"""Read the public directory and date-indexed research lists. Keep raw fetches local."""
from pathlib import Path
import sys, re, json, time, html, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
from urllib.request import Request, urlopen
import scan_november_public_sources as sweep
from refresh_registered_sources import ROOT
D=ROOT/'.tmp'/'december'
D.mkdir(exist_ok=True,parents=True)
def write(name,obj):
    (D/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
def get(url):
    for delay in (1,4,8):
        try:
            with urlopen(Request(url,headers={'User-Agent':'CCN-Insight-Source-Review/1.1'}),timeout=23) as r:
                return r.read(16_000_000)
        except Exception as e:
            print(url,str(e)[:80],flush=True)
            time.sleep(delay)
def fetch_hf(day):
    date='2026-12-%02d'%day
    url='https://huggingface.co/api/daily_papers?date='+date
    b=get(url)
    if not b:return
    items=[dict(id=x['paper']['id'],title=x['paper']['title'].strip(),date=x['paper'].get('publishedAt',''),abstract=x['paper'].get('summary','')) for x in json.loads(b) if 'paper' in x]
    write('hf-'+date+'.json',items)
    print(date,len(items),flush=True)
def listing(cat):
    recs={}
    for skip in range(0,20000,2000):
        url=f'https://arxiv.org/list/{cat}/2026-12?skip={skip}&show=2000'
        target=D/(cat+'-'+str(skip)+'.html')
        b=target.read_bytes() if target.exists() else get(url)
        if not b:break
        target.write_bytes(b)
        s=BeautifulSoup(b,'html.parser')
        ids=s.select('dt a[title="Abstract"]')
        titles=s.select('dd .list-title')
        dates=s.select('h3')
        print(cat,skip,len(ids),len(titles),[a.get_text(strip=True)[:55] for a in dates[:2]],flush=True)
        for link,t in zip(ids,titles):
            pid=link.get('href','').split('/')[-1]
            if re.fullmatch(r'2612\.\d{5}',pid):
                recs[pid]=re.sub('^Title: *','',' '.join(t.stripped_strings)).strip()
        if len(ids)<2000:break
        time.sleep(3)
    write(cat+'.json',recs)
if __name__=='__main__':
    if 'sources' in sys.argv:
        sweep.MONTH='2026-12'
        sweep.LEAD=re.compile(r'2026[-_/]12[-_/](?:0[1-9]|1\d|2[0-7])(?!\d)|\b(?:Dec(?:ember)?\.?\s+(?:0?[1-9]|1\d|2[0-7]),?\s+2026|(?:0?[1-9]|1\d|2[0-7])\s+Dec(?:ember)?\.?\s+2026)\b',re.I)
        file=D/'sweep.json'
        sweep.main(file,'retry' in sys.argv)
        data=json.loads(file.read_text(encoding='utf8'))
        data.update(schema='ccn.december-endpoint-recheck.v1',window_end='2026-12-27')
        write('sweep.json',data)
    if 'papers' in sys.argv:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(fetch_hf,[i for i in range(1,28) if not (D/('hf-2026-12-%02d.json'%i)).exists()]))
        for cat in 'cs.CL cs.LG cs.AI cs.DC cs.AR cs.CV cs.PF cs.SD cs.IR cs.MM'.split():
            listing(cat)
            time.sleep(2)
