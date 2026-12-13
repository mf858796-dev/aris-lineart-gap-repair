"""Validate final coverage, hashes, splits, metrics and manuscript citations."""
from pathlib import Path
import csv,json,re,hashlib
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    manifest=json.loads((ROOT/'data/manifest.json').read_text());dev={k for k,v in manifest['splits'].items() if v=='dev'};test={k for k,v in manifest['splits'].items() if v=='test'}
    assert len(dev)==100 and len(test)==300 and not dev&test
    rows=[]
    for p in sorted((ROOT/'results').glob('test_group*.csv')):
        meta=json.loads(p.with_suffix('.json').read_text())
        assert meta['protocol']=='v2-simple-path-audited'
        for n,h in meta['source_hashes'].items():assert hashlib.sha256((ROOT/'src'/n).read_bytes()).hexdigest()==h,n
        rows+=list(csv.DictReader(p.open()))
    assert len(rows)==27000
    keys={(r['key_id'],r['radius'],r['seed'],r['method']) for r in rows};assert len(keys)==27000
    for r in rows:
        assert r['key_id'] in test
        audit=json.loads(r['corruption_audit']);targets=json.loads(r['target_pairs']);assert len(targets)==int(r['targets'])==audit['accepted_sites']
        if int(r['radius'])>0:
            assert audit['examined_sites']==sum(audit.get(k,0) for k in ['accepted_sites','near_previous_cut','disconnected_removal','non_simple_path','not_two_local_ends','preexisting_end'])
    t=(ROOT/'paper/main.tex').read_text(encoding='utf8');b=(ROOT/'paper/references.bib').read_text(encoding='utf8')
    cited={k for g in re.findall(r'\\cite\{([^}]+)\}',t) for k in g.split(',')};bib=set(re.findall(r'@\w+\{([^,]+),',b));assert cited<=bib,cited-bib
    log=(ROOT/'paper/main.log').read_text(encoding='utf8');assert not re.search(r'Overfull|Citation .*undefined|Reference .*undefined',log)
    s=json.loads((ROOT/'results/summary.json').read_text());cer=s['damaged']['conservative'];assert (cer['tp'],cer['fp'],cer['fn'])==(7783,722,317)
    assert len(s['bootstrap'])==5 and s['corruption_totals']['accepted_sites']==8100
    out={'status':'passed','test_rows':len(rows),'unique_test_cases_with_method':len(keys),'source_drawings':300,'development_sources':100,'cited_references':len(cited),'actual_source_hashes_verified':True,'corruption_accounting_verified':True,'headline_counts':{k:cer[k] for k in ['tp','fp','fn','f1']},'core_tests':'python -m unittest discover -s tests','review_independence':'same-family','acceptance_status':'provisional'}
    (ROOT/'results/artifact_validation.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
