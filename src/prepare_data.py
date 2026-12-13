"""Fetch a reproducible prefix of public QuickDraw sketches (CC BY 4.0)."""
from pathlib import Path
import json,hashlib,argparse,requests,concurrent.futures
ROOT=Path(__file__).resolve().parents[1]
CATEGORIES=['flower','butterfly','fish','bicycle','cat']
def fetch(category,n):
    out=ROOT/'data'/f'{category}.ndjson'
    if out.exists() and len(out.read_text().splitlines())>=n:return category,'cached'
    url=f'https://storage.googleapis.com/quickdraw_dataset/full/simplified/{category}.ndjson'
    records=[]
    with requests.get(url,stream=True,timeout=30) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line:continue
            r=json.loads(line)
            if r.get('recognized') and len(r.get('drawing',[]))>0:
                # Omit geographic/time metadata: only geometry and public drawing ID needed.
                records.append({'key_id':r['key_id'],'word':category,'drawing':r['drawing']})
            if len(records)>=n:break
    out.write_text('\n'.join(json.dumps(r,separators=(',',':')) for r in records)+'\n')
    return category,len(records)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--per-category',type=int,default=80);args=ap.parse_args()
    (ROOT/'data').mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        print(list(pool.map(lambda c:fetch(c,args.per_category),CATEGORIES)))
    manifest={'source':'https://github.com/googlecreativelab/quickdraw-dataset','license':'CC BY 4.0','sampling':'first recognized records in each category stream, then deterministic SHA256 ordering','per_category':args.per_category,'categories':CATEGORIES,'splits':{}}
    for c in CATEGORIES:
        rows=[json.loads(x) for x in (ROOT/'data'/f'{c}.ndjson').read_text().splitlines()][:args.per_category]
        rows.sort(key=lambda r:hashlib.sha256(('split-v1:'+r['key_id']).encode()).hexdigest())
        for i,r in enumerate(rows):manifest['splits'][r['key_id']]='dev' if i<20 else 'test'
        manifest[c+'_sha256']=hashlib.sha256((ROOT/'data'/f'{c}.ndjson').read_bytes()).hexdigest()
    (ROOT/'data/manifest.json').write_text(json.dumps(manifest,indent=2))
    print('Sources',len(manifest['splits']))
