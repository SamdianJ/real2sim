"""Independent geometry, force balance and kinematics check of R25 in millimetres.
No Warp or Newton import. libigl signed surface distance and Manifold boolean volume.
Both outputs are sampled lower bounds on worst-case overlap. Gaps between times remain untested.
"""
import sys,time,io,csv
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
import igl
import manifold3d as md
from inventory import ROOT,dump,PROJECT,sha
sys.path.insert(0,str(ROOT))
from bench.score import read
from bench.metrics_scene01 import lock_state
tgt=ROOT/'evidence/analysis/zip';tgt.mkdir(parents=True,exist_ok=True)
def fetch(name):
    def arr(f):
        with np.load(f,allow_pickle=False) as d:return {k:d[k] for k in d.files}
    if name.startswith('orig/'):
        path=PROJECT/'tasks/zip_v2/evidence/spatial-r25'/(name.split('/')[-1]+'.npz')
        d=arr(path)
        origin=dict(path=path.relative_to(PROJECT).as_posix(),sha256=sha(path),source='archived_simulation')
        return dict(time_s=d['time'],body_q=d['poses'],force_N=d['contact'][:,:,:3],command_s_m=d['commands'][:,0]),'plain' in name,origin
    path=ROOT/'evidence/probes'/name
    if not path.is_dir():path=ROOT/'.local'/name
    run=read(path/'run.json')
    h=sha(path/'raw.npz');assert h==run['raw_sha256']
    return arr(path/'raw.npz'),run['config']['plain'],dict(path=name,source='simulation',sha256=h)
def parts(p):
    l=[]
    for k in range(8):
        v=np.ascontiguousarray(p[f'v{k}']*1.e3,float);f=np.ascontiguousarray(p[f'f{k}'],np.int64)
        m=md.Manifold(md.Mesh64(v,f.astype(np.uint64)))
        if m.status()!=md.Error.NoError or m.volume()<=0.:raise ValueError('bad solid')
        samples=np.einsum('ij,fjk->fik',np.eye(3)*.5+1./6,v[f]).reshape(-1,3)
        pts=np.vstack([v,samples])
        l.append(dict(v=v,f=f,vol=m.volume(),mesh=m,lo=v.min(0),hi=v.max(0),pts=pts,bc=(v.max(0)+v.min(0))/2,ext=(v.max(0)-v.min(0))/2))
    return l
def geometry(p,plain):
    solids=parts(p)
    # Map each logical shape directly to the owner body. Use all tooth pairs, including
    # distant ones filtered from collision generation. Exclude sewn welt pairs as modeled.
    count=len(p['station'])
    opts=[(3+i,0) for i in range(5)]+[(int(plain),i+1) for i in range(count)]+[(2,i+1) for i in range(count)]
    pairs=[]
    for i in range(5,5+count):
        for j in range(5):
            pairs.append((i,j,0 if j<2 else (1 if j<4 else 3)))
        for j in (2,3):pairs.append((i+count,j,1))
        for j in range(5,i):
            far=abs(p['station'][i-5]-p['station'][j-5])>1.51*float(p['pitch'])
            pairs.append((i,j,4 if far else 2))
    return solids,np.array(opts),np.array(pairs)
NAMES=['wing','cheek','tooth','divider','distant_tooth']
def geom_measure(p,t,q,plain,windows=None):
    solids,opts,pairs=geometry(p,plain)
    typ,body=opts.T
    mat=Rotation.from_quat(q[...,3:].reshape(-1,4)).as_matrix().reshape(len(q),q.shape[1],3,3)
    xyz=q[:,:,:3]*1000.
    pos=xyz[:,body,:];rot=mat[:,body]
    bc=np.stack([s['bc'] for s in solids])[typ]
    ext=np.stack([s['ext'] for s in solids])[typ]
    m=pos+np.einsum('tnij,nj->tni',rot,bc)
    e=np.einsum('tnij,nj->tni',abs(rot),ext)
    a,b,ch=pairs.T
    hits=[]
    for j0 in range(0,len(q),196):
        mi=m[j0:j0+196];ei=e[j0:j0+196]
        ii,pidx=np.where(np.all(abs(mi[:,a]-mi[:,b])<=ei[:,a]+ei[:,b]+1e-9,axis=-1))
        hits.append((ii+j0,pidx))
    time_idx,pi=[np.concatenate([v[i] for v in hits]) for i in (0,1)]
    ka=a[pi];kb=b[pi]
    counts=np.bincount(ch[pi],minlength=5)
    # Each direction sees the target solid in its own local coordinates.
    seq=np.arange(len(pi))
    depth=np.zeros(len(pi));witness=np.zeros(len(pi),dtype=int);direction=np.zeros(len(pi),dtype=int)
    query_count=0
    for flip,(s,d) in enumerate([(ka,kb),(kb,ka)]):
        for ts,td in np.unique(np.column_stack((typ[s],typ[d])),axis=0):
            mask=seq[(typ[s]==ts)&(typ[d]==td)]
            source=solids[ts];target=solids[td]
            for start in range(0,len(mask),768):
                ix=mask[start:start+768]
                tick=time_idx[ix];src=s[ix];dst=d[ix]
                R=rot[tick,dst].transpose(0,2,1)
                r=R@rot[tick,src]
                v=np.einsum('nij,nj->ni',R,pos[tick,src]-pos[tick,dst])
                x=source['pts']@r.transpose(0,2,1)+v[:,None]
                z,pid=np.where(np.all((x>target['lo'])&(x<target['hi']),axis=2))
                if len(z)==0:continue
                query_count+=len(z)
                dist=igl.signed_distance(np.ascontiguousarray(x[z,pid]),target['v'],target['f'],igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
                if not np.isfinite(dist).all():raise ValueError('nonfinite signed distance')
                cuts=np.r_[0,np.flatnonzero(np.diff(z))+1]
                top=-np.minimum.reduceat(dist,cuts)
                gather=ix[z[cuts]];use=top>depth[gather]
                targets=gather[use]
                depth[targets]=top[use]
                direction[targets]=flip
                # Choose a witness ID for the deepest actual sample, checked below with exact solid angle.
                nearest=np.full(len(ix),np.inf);np.minimum.at(nearest,z,dist)
                selected=(dist==nearest[z]) & (dist<0)
                winner=np.zeros(len(ix),dtype=int);winner[z[selected]]=pid[selected]
                witness[targets]=winner[z[cuts]][use]
    max_depth=np.zeros((len(t),len(NAMES)))
    np.maximum.at(max_depth,(time_idx,ch[pi]),depth)
    volumes=[];checks=[]
    # Exact closed-mesh boolean intersection at the 3 deepest sampled occurrences of
    # each contact group, plus one per distinct window. Avoid counting samples as trials.
    for group,name in enumerate(NAMES):
        group_ids=seq[ch[pi]==group]
        selected=[]
        for start,end in (windows or [(0.,1.12),(1.22,1.36),(1.43,2.60)]):
            idx=group_ids[(t[time_idx[group_ids]]>=start)&(t[time_idx[group_ids]]<=end)&(depth[group_ids]>0)]
            for j in idx[np.argsort(-depth[idx])[:3]]:
                tick=time_idx[j];src,dst=(ka[j],kb[j]) if not direction[j] else (kb[j],ka[j])
                i=typ[src];k=typ[dst]
                bias=rot[tick,dst].T@(pos[tick,src]-pos[tick,dst])
                trans=rot[tick,dst].T@rot[tick,src]
                X=np.column_stack([trans,bias])
                source=solids[i];target=solids[k]
                x=trans@source['pts'][witness[j]]+bias
                S,_,_,_=igl.signed_distance(np.ascontiguousarray(x[None]),target['v'],target['f'],igl.SIGNED_DISTANCE_TYPE_WINDING_NUMBER)
                if not np.allclose(-S,depth[j],atol=1e-6):raise ValueError('winding check disagrees')
                intersect=(source['mesh'].transform(X)^target['mesh'])
                vol=float(intersect.volume())
                if intersect.status()!=md.Error.NoError or vol<0.:raise ValueError('bad boolean')
                vmin=min(source['vol'],target['vol'])
                selected.append(dict(channel=name,body_ids=[int(body[src]),int(body[dst])],solid_types=[int(i),int(k)],
                   time_s=float(t[tick]),witness=int(witness[j]),signed_depth_mm=float(depth[j]),intersection_mm3=vol,intersection_over_smaller=vol/vmin))
        checks.append(dict(channel=name,peak_mm=float(max_depth[:,group].max()),aabb_pairs=int(counts[group]),
                    peak_time_s=float(t[max_depth[:,group].argmax()]),largest_checked_volume_mm3=max([c['intersection_mm3'] for c in selected],default=0.)))
        volumes.extend(selected)
    return max_depth,dict(frame_count=len(t),total_distance_queries=query_count,summary=checks,boolean_checks=volumes)
def kinetics(d):
    q=d['body_q'].astype(float)
    T=d['time_s'];dt=T[1]
    f=d['force_N'].astype(float);a=d['external_N'].astype(float)
    v=np.diff(q[:,:,:3],axis=0,prepend=q[:1,:,:3])/dt
    delta=np.diff(v,axis=0,prepend=v[:1])*np.r_[.022,np.full(27,.0018)][None,:,None]
    error=(delta-(a+f)*dt)
    norm=lambda v:np.linalg.norm(v,axis=-1)
    den=(norm(a)+norm(f))*dt
    return dict(net_step_force_error_over_applied=float(norm(error).sum()/max(1.e-16,den.sum())),
           max_single_body_force_error_N=float(norm(error).max()/dt),
           signed_net_episode_impulse_error_Ns=norm(error.sum(0)).max().item(),
           pair_force_cancellation_peak_N=float(norm(f.sum(1)).max()),norm_applied_impulses_Ns=float(den.sum()))
def analyse(name):
    out_file=tgt/(name.replace('/','--')+'.json')
    d,plain,origin=fetch(name)
    if out_file.is_file() and read(out_file)['origin']['sha256']==origin['sha256']:return read(out_file)
    p=np.load(ROOT/'bench/inputs/01.npz')
    t=d['time_s'];q=d['body_q'].astype(float);hz=round(1./t[1])
    take=max(1,hz//500);idx=np.arange(0,len(t),take)
    assert np.isclose(t[idx[-1]],t[-1])
    dep,check=geom_measure(p,t[idx],q[idx],plain)
    lock,_=lock_state(q,p['fabric'])
    hold=(t>=1.22)&(t<=1.36)
    err,j=cKDTree(p['guide']).query(q[:,0,:3])
    force=d['force_N'].astype(float)
    R=-np.einsum('tnj,nj->tn',force[:,1:],p['fabric'][:,:,1])*p['side']
    record=dict(id=name,origin=origin,plain=plain,step_hz=hz,geometry_hz=hz/take,max_track_error_m=float(err.max()),
       slide_peak_N=float(np.linalg.norm(force[:,0],axis=-1).max()),integrated_balance=kinetics(d) if 'external_N' in d else None,
       hold_min=int(lock[hold].sum(axis=1).min()) if hold.any() else None,weakest_N=float(R[hold].mean(axis=0).min()) if hold.any() else None,
       overlap=check,peak_any_mm=float(dep.max()),worst_volume_fraction_among_witnesses=max([a['intersection_over_smaller'] for a in check['boolean_checks']],default=0.))
    keys=['time_s','control_m','slider_s_m','track_error_m','slider_reaction_N','locked','weakest_N',*[k+'_mm' for k in NAMES]]
    z=np.column_stack([t[idx],d['command_s_m'][idx],p['path'][j[idx]],err[idx],np.linalg.norm(force[idx,0],axis=-1),lock[idx].sum(1),R[idx].min(1),dep])
    np.savetxt(out_file.with_suffix('.csv'),z,fmt='%.10g',header=','.join(keys),delimiter=',',comments='')
    dump(out_file,record)
    return record
def main():
    for key in sys.argv[1:] or ['orig/profiled','orig/plain','zipper-v1/01-nominal','area-feed/01a-nominal','area-feed/01a-plain']:
        start=time.time();q=analyse(key)
        print(key,round(time.time()-start,2),np.round([p['peak_mm'] for p in q['overlap']['summary']],4),
              round(q['worst_volume_fraction_among_witnesses'],5),q['integrated_balance'],flush=True)
if __name__=='__main__':main()
