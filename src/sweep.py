from pathlib import Path
import json,csv,subprocess,sys,collections
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    selection=json.loads((ROOT/'configs/selection.json').read_text());base=json.loads((ROOT/selection['conservative']['config']).read_text());results=[]
    for i,tau in enumerate(np.linspace(0,.8,9)):
        cfg=dict(base,threshold=float(tau));cp=ROOT/'configs'/f'sweep_{i}.json';cp.write_text(json.dumps(cfg,indent=2));out=ROOT/'results'/f'sweep_{i}.csv'
        cmd=[sys.executable,str(ROOT/'src/benchmark.py'),'--split','test','--workers','6','--config',cp.relative_to(ROOT).as_posix(),'--output',out.relative_to(ROOT).as_posix(),'--radii','4','--seeds','0','--methods','tangent,mutual,conservative']
        with out.with_suffix('.log').open('w') as f:subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
        group=collections.defaultdict(lambda:np.zeros(3,int))
        for r in csv.DictReader(out.open()):group[r['method']]+=np.array([int(r[x]) for x in ['tp','fp','fn']])
        for m,(t,f,n) in group.items():results.append({'method':m,'threshold':float(tau),'tp':int(t),'fp':int(f),'fn':int(n),'precision':float(t/max(1,t+f)),'recall':float(t/max(1,t+n))})
        print('Threshold',tau,'done',flush=True)
    summary={'protocol':'held-out descriptive operating-point sweep, common geometry; radius4 seed0, 300 sources; no test-selected headline settings','fixed_geometry':base,'points':results,'precision_at_recall_80':{}}
    fig,ax=plt.subplots(figsize=(3.4,2.7))
    for m,name in [('tangent','Tangent greedy'),('mutual','Mutual best'),('conservative','CER')]:
        pts=sorted([r for r in results if r['method']==m],key=lambda p:p['recall']);x=[r['recall'] for r in pts];y=[r['precision'] for r in pts]
        if min(x)<=.8<=max(x):summary['precision_at_recall_80'][m]=float(np.interp(.8,x,y))
        ax.plot(np.array(x)*100,np.array(y)*100,'-o',ms=3,label=name)
    ax.set(xlabel='Exact-pair recall (%)',ylabel='Exact-pair precision (%)');ax.grid(alpha=.2);ax.legend(fontsize=8,frameon=False);fig.tight_layout();fig.savefig(ROOT/'figures/operating_points.pdf')
    (ROOT/'results/operating_points.json').write_text(json.dumps(summary,indent=2))
