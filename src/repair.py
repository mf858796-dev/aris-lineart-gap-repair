"""Raster-only endpoint repair. Inference never accepts clean images or deletion labels."""
from dataclasses import dataclass
import itertools,time
import numpy as np
from scipy.ndimage import convolve, label, binary_dilation
from scipy.spatial.distance import cdist
from skimage.morphology import skeletonize, closing
from skimage.draw import line
import networkx as nx

NEIGH=[(dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx]
@dataclass(frozen=True)
class Config:
    max_distance:float=18.
    tangent_steps:int=8
    min_cosine:float=.5
    threshold:float=.25
    margin:float=.05
    closing_radius:int=3

def degree(s):return convolve(s.astype(np.uint8),np.ones((3,3),np.uint8),mode='constant')-s
def endpoints(s):return np.argwhere(s & (degree(s)==1))
def neighbors(s,p):
    y,x=p;h,w=s.shape
    return [(y+dy,x+dx) for dy,dx in NEIGH if 0<=y+dy<h and 0<=x+dx<w and s[y+dy,x+dx]]
def tangent(s,p,steps):
    points=[tuple(p)];prev=None;cur=tuple(p)
    for _ in range(steps):
        ns=[q for q in neighbors(s,cur) if q!=prev]
        if len(ns)!=1:break
        prev,cur=cur,ns[0];points.append(cur)
    if len(points)<3:return None
    tail=np.mean(points[max(1,len(points)//2):],axis=0)
    v=np.asarray(p,float)-tail;n=np.linalg.norm(v)
    return v/n if n>1e-6 else None
def bridge_pixels(a,b):return line(int(a[0]),int(a[1]),int(b[0]),int(b[1]))
def segments_intersect(a,b,c,d):
    def cross(p,q,r):return float((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))
    x1,x2,x3,x4=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
    if x1*x2<0 and x3*x4<0:return True
    for x,p,q,r in ((x1,a,b,c),(x2,a,b,d),(x3,c,d,a),(x4,c,d,b)):
        if abs(x)<1e-9 and np.all(np.minimum(p,q)<=r) and np.all(r<=np.maximum(p,q)):return True
    return False

def candidates(s,cfg,use_geometry=True,use_obstacles=True):
    ep=endpoints(s);n=len(ep)
    if n<2:return ep,[]
    tangents=[tangent(s,p,cfg.tangent_steps) for p in ep] if use_geometry else [None]*n
    dist=cdist(ep,ep);pairs=[];dil=binary_dilation(s,structure=np.ones((3,3))) if use_obstacles else None
    for i,j in zip(*np.where(np.triu((dist>1)&(dist<=cfg.max_distance),1))):
        d=float(dist[i,j]);u=(ep[j]-ep[i])/d
        a=float(np.dot(tangents[i],u)) if tangents[i] is not None else -1.
        b=float(np.dot(tangents[j],-u)) if tangents[j] is not None else -1.
        score=float(max(0,min(a,b))**2*np.exp(-d/(2*cfg.max_distance)))
        rr,cc=bridge_pixels(ep[i],ep[j]);mid=(np.hypot(rr-ep[i,0],cc-ep[i,1])>2.5)&(np.hypot(rr-ep[j,0],cc-ep[j,1])>2.5)
        obstacle=bool(np.any(dil[rr[mid],cc[mid]])) if use_obstacles else False
        pairs.append({'i':int(i),'j':int(j),'distance':d,'cosine':min(a,b),'score':score,'obstacle':obstacle})
    return ep,pairs

def _select(ep,pairs,cfg,method):
    if method=='distance':
        eligible=pairs;score=lambda p:1-p['distance']/(cfg.max_distance+1)
    else:
        eligible=[p for p in pairs if p['cosine']>=cfg.min_cosine and p['score']>=cfg.threshold]
        score=lambda p:p['score']
    obstacle=method in ('conservative','no_margin')
    if obstacle:eligible=[p for p in eligible if not p['obstacle']]
    if method in ('conservative','no_obstacle'):
        keep=[]
        for p in eligible:
            competitor=max([q['score'] for q in eligible if q is not p and ({q['i'],q['j']}&{p['i'],p['j']})],default=0)
            if p['score']-competitor>=cfg.margin:keep.append(p)
        eligible=keep
    if method=='mutual':
        best={}
        for p in sorted(eligible,key=lambda q:(-q['score'],q['i'],q['j'])):
            for k in (p['i'],p['j']):best.setdefault(k,p)
        eligible=[p for p in eligible if best[p['i']] is p and best[p['j']] is p]
    # Positive margin makes eligible edges endpoint-disjoint; main needs no global solver.
    if method in ('matching','no_margin'):
        g=nx.Graph()
        lookup={}
        for p in eligible:
            g.add_edge(p['i'],p['j'],weight=max(1e-9,score(p)-cfg.threshold));lookup[tuple(sorted((p['i'],p['j'])))]=p
        selected=[lookup[tuple(sorted(e))] for e in nx.max_weight_matching(g,maxcardinality=False)]
    else:
        used=set();selected=[]
        for p in sorted(eligible,key=lambda q:(-score(q),q['i'],q['j'])):
            if p['i'] not in used and p['j'] not in used:
                selected.append(p);used.update((p['i'],p['j']))
    selected.sort(key=lambda p:(-score(p),p['i'],p['j']))
    if obstacle:
        accepted=[];paint=np.zeros((int(ep[:,0].max())+2,int(ep[:,1].max())+2),bool) if len(ep) else np.zeros((1,1),bool)
        for p in selected:
            rr,cc=bridge_pixels(ep[p['i']],ep[p['j']])
            touches=np.any(binary_dilation(paint,structure=np.ones((3,3)))[rr,cc])
            crosses=any(segments_intersect(ep[p['i']],ep[p['j']],ep[q['i']],ep[q['j']]) for q in accepted)
            if touches or crosses:continue
            paint[rr,cc]=True;accepted.append(p)
        selected=accepted
    return selected

def infer(s,method='conservative',cfg=Config(),precomputed=None):
    """Return repaired pixels and explicit endpoint-pair bridges, without GT access."""
    s=np.asarray(s,dtype=bool)
    if method=='none':return s.copy(),[],np.empty((0,2),int)
    if method=='closing':
        ep=endpoints(s)
        # Union of four oriented line closings; a disk is ineffective on ideal 1px curves.
        k=2*cfg.closing_radius+1
        kernels=[np.ones((1,k),bool),np.ones((k,1),bool),np.eye(k,dtype=bool),np.fliplr(np.eye(k,dtype=bool))]
        closed=s.copy()
        for kernel in kernels:closed|=closing(s,footprint=kernel)
        added=closed&~s;labs,n=label(added,np.ones((3,3)))
        chosen=[]
        for k in range(1,n+1):
            near=binary_dilation(labs==k,structure=np.ones((3,3)))
            ids=[i for i,p in enumerate(ep) if near[tuple(p)]]
            for i,j in itertools.combinations(ids,2):
                chosen.append({'i':i,'j':j,'score':0.})
        return closed,chosen,ep
    ep,pairs=precomputed if precomputed is not None else candidates(s,cfg,use_geometry=method!='distance',use_obstacles=method in ('conservative','no_margin'))
    chosen=_select(ep,pairs,cfg,method);out=s.copy()
    for p in chosen:
        rr,cc=bridge_pixels(ep[p['i']],ep[p['j']]);out[rr,cc]=True
    return out,chosen,ep

def export_svg(s,path):
    """Trace graph chains as editable polylines, preserving junction termination."""
    s=skeletonize(s);pixels={tuple(p) for p in np.argwhere(s)}
    adj={p:[q for q in neighbors(s,p)] for p in pixels};visited=set();chains=[]
    def edge(a,b):return tuple(sorted((a,b)))
    def trace(p,q):
        chain=[p,q];visited.add(edge(p,q));prev,cur=p,q
        while len(adj[cur])==2:
            nxt=next(t for t in adj[cur] if t!=prev)
            if edge(cur,nxt) in visited:break
            visited.add(edge(cur,nxt));chain.append(nxt);prev,cur=cur,nxt
        return chain
    for p in sorted(pixels,key=lambda p:(len(adj[p])==2,p)):
        for q in adj[p]:
            if edge(p,q) not in visited:chains.append(trace(p,q))
    h,w=s.shape
    text=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">','<g fill="none" stroke="black" stroke-width="1" stroke-linecap="round" stroke-linejoin="round">']
    for c in chains:text.append('<polyline points="'+' '.join(f'{x},{y}' for y,x in c)+'"/>')
    text+=['</g>','</svg>'];path.write_text('\n'.join(text))
