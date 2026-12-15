"""C02: independent static load screen on the recorded deformed mesh.
Pressure is an analytic comparison, never a fitted force or physical acceptance score.
"""
from pathlib import Path
import csv,io,sys,json,argparse
import numpy as np
from scipy.optimize import brentq
from inventory import ROOT,sha,dump
sys.path.insert(0,str(ROOT))
from bench.score import read
D=ROOT/'evidence/diagnostics'
SPEC=ROOT/'specs/hydrostatic_reference.json'
PLAN=read(SPEC)
N=PLAN['sectors'];R=PLAN['rings'];G=PLAN['gravity_m_s2']
def closed_base(f,sectors=N):
    # Exterior normals, including the base. Top ring is open, above the free surface.
    return np.vstack([f,np.array([[0,j+1,j] for j in range(1,sectors-1)])]).astype(int)
def cut(x,f,h):
    """Wet-subtriangle vertices represented by barycentric coordinates in the original face."""
    tri=x[f]
    z=tri[:,:,2]
    wet=z<h
    n=wet.sum(1)
    idx=np.flatnonzero(n==3)
    eye=np.eye(3)
    ids=[idx]
    pieces=[np.broadcast_to(eye,(len(idx),3,3))]
    for count in (1,2):
        ids0=np.flatnonzero(n==count)
        if not len(ids0):continue
        # Cycle the exceptional vertex to position zero. Cyclic order preserves the exterior normal.
        a0=np.argmax(wet[ids0] if count==1 else ~wet[ids0],axis=1)
        a1=(a0+1)%3;a2=(a0+2)%3
        t0=z[ids0,a0]
        def along(j):
            w=((h-t0)/(z[ids0,j]-t0))[:,None]
            return eye[a0]*(1.-w)+eye[j]*w
        b=along(a1);c=along(a2)
        if count==1:
            ids.append(ids0)
            pieces.append(np.stack([eye[a0],b,c],axis=1))
        else:
            ids.extend([ids0,ids0])
            pieces.extend([np.stack([b,eye[a1],eye[a2]],axis=1),np.stack([b,eye[a2],c],axis=1)])
    ids=np.concatenate(ids)
    shape=np.concatenate(pieces)
    q=shape@tri[ids]
    area=.5*np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    return f[ids],q,shape,area
def volume(x,f,h):
    # Flux of (x/2,y/2,0), so no horizontal cap or liquid height factor enters.
    _,q,_,area=cut(x,f,h)
    return float(np.sum(q[:,:,:2].mean(axis=1)*area[:,:2])*.5)
def integrate(x,f,h,rho):
    """Exact consistent force for affine pressure times each linear basis on the clipped triangle."""
    ind,q,shape,avec=cut(x,f,h)
    p=rho*G*np.maximum(h-q[:,:,2],0.)
    nodal=(p.sum(axis=1,keepdims=True)+p)/12.
    w=np.einsum('ni,nij->nj',nodal,shape)
    out=np.zeros_like(x,dtype=float)
    np.add.at(out,ind,w[:,:,None]*avec[:,None,:])
    return out
def reference(x,f,mass,rho,top=N):
    target=mass/rho
    h=brentq(lambda w:volume(x,f,w)-target,x[:,2].min(),x[-top:,2].min(),xtol=1.e-14)
    a=integrate(x,f,h,rho)
    residual=np.linalg.norm(a.sum(0)+np.array([0,0,mass*G]))/(mass*G)
    assert residual<1.e-9,residual
    return h,a,residual
def polygonal_volume(x,h,sectors=N):
    """Independent frustum formula. Only applicable to horizontal regular polygon rings."""
    ring=x.reshape(-1,sectors,3)
    z=ring[:,:,2].mean(axis=1)
    r=np.linalg.norm(ring[:,:,:2],axis=2).mean(axis=1)
    assert np.max(abs(ring[:,:,2]-z[:,None]))<1.e-7
    assert np.max(abs(np.linalg.norm(ring[:,:,:2],axis=2)-r[:,None]))<1.e-7
    dz=np.clip(h-z[:-1],0,np.diff(z))
    b=r[:-1]+np.diff(r)*dz/np.diff(z)
    return float(sectors*.5*np.sin(2.*np.pi/sectors)*np.sum(dz*(r[:-1]**2+r[:-1]*b+b*b)/3))
def radial_force(x,force):
    er=x[...,:2]/np.linalg.norm(x[...,:2],axis=-1,keepdims=True)
    return (er*force[...,:2]).sum(axis=-1).reshape(x.shape[:-2]+(R,N)).sum(axis=-1)
def trial(folder):
    s=read(folder/'score.json');r=read(folder/'run.json');c=r['config']
    raw=folder/'raw.npz'
    assert sha(raw)==r['raw_sha256']==s['hashes']['raw'] and sha(folder/'run.json')==s['hashes']['run']
    assert c['base_cap'] and c['feedback'] and c['mass_scale']==1. and not c['reverse']
    clock=PLAN['unloaded_long' if c['duration_s']==.8 else 'unloaded_short']
    with np.load(raw) as d:
        t=d['time_s'];rest=d['rest'].astype(float)
        f=closed_base(d['faces'])
        fixed=d['fixed'].astype(bool).reshape(R,N)
        assert fixed[0].all() and fixed[11:].all() and not fixed[1:11].any()
        idx=np.where((t>=clock['start_s'])&(t<=clock['end_s']+1.e-8))[0]
        states=d['particle_q']
        assert states.shape==(len(t),R*N+3973,3)
        x=states[idx,:R*N].astype(float)
        load=d['harvest_N'][idx].astype(float)
        mass=float(d['dm_kg'])*3973
        speed=d['fluid_max_v'][idx]
        p99=np.percentile(states[idx,R*N:,2],99,axis=1)
        force=-load[:,:,2].sum(1)
    assert len(idx)>10
    rho=c['density_kg_m3']
    assert .29<mass<.32 and rho==1030.
    def screen(keep,geom=None):
        mean=x[keep].mean(axis=0) if geom is None else geom
        h,a,resid=reference(mean,f,mass,rho)
        wet=radial_force(mean,a)
        act=radial_force(x[keep],load[keep]).mean(0)
        diff=act[1:11]-wet[1:11]
        err=np.linalg.norm(diff,ord=1)/np.linalg.norm(wet[1:11],ord=1)
        return dict(h_m=h,radial_prediction_N=wet.tolist(),radial_observed_N=act.tolist(),
            relative_sum_absolute_deviation=err,weight_identity=resid,vertical_support_N=float(force[keep].mean()),
            z_m=mean[:,2].reshape(R,N).mean(1).tolist(),
            axial_support_relative_deviation=float(abs(force[keep].mean()/mass/G-1.)),
            peak_abs_discrepancy_ring=int(np.argmax(abs(diff))+1))
    full=screen(slice(None))
    h=full['h_m']
    alt=x.mean(axis=0)
    off=c['skin_m']
    assert abs(off-.00035)<1.e-8
    alt[:,:2]*=1.-off/np.linalg.norm(alt[:,:2],axis=1)[:,None]
    alt[:N,2]+=off
    before=t[idx]<clock['split_s']
    variations=dict(first=screen(before),second=screen(~before),undeformed=screen(slice(None),rest),
             inset=screen(slice(None),alt))
    rh=variations['undeformed']['h_m']
    independent=abs(polygonal_volume(rest,rh)*rho/mass-1.)
    assert independent<3.e-6
    return dict(path=folder.relative_to(ROOT).as_posix(),key=folder.name,group=folder.parent.name,
        raw_sha256=r['raw_sha256'],score_sha256=sha(folder/'score.json'),verdict=s['verdict'],
        duration_s=c['duration_s'],step_ms=1e3/c['steps_per_s'],press_N=c['press_N'],
        window=[float(t[idx[0]]),float(t[idx[-1]])],frames=len(idx),nominal_mass_kg=mass,density_kg_m3=rho,
        late_max_particle_speed_m_s=float(speed.max()),late_mean_q99_m=float(p99.mean()),nominal_thickness_m=c['thick_m'],
        peak_deformation_m=float(np.max(np.linalg.norm(x-rest,axis=2))),
        relative_analytic_volume_difference=independent,peak_leak_particles=s['metrics']['max_leak_count'],
        mean=full,alternatives=variations)
def paths():
    for m in PLAN['groups']:
        for k in PLAN['long_conditions']:
            yield D/('grid-mask' if 'mask' in m else 'grid-gate')/m/k
    for f in PLAN['also']:yield (D.parent if f.startswith('recent/') else D)/f
def flat(r):
    b=r['mean']
    return dict(folder=r['path'],dt_ms=r['step_ms'],side_N=r['press_N'],verdict=r['verdict'],
        peak_leak=r['peak_leak_particles'],support_error_pct=b['axial_support_relative_deviation']*100.,
        radial_L1_pct=b['relative_sum_absolute_deviation']*100.,h_ref_mm=b['h_m']*1000.,
        q99_mm=r['late_mean_q99_m']*1000.,max_speed_mm_s=r['late_max_particle_speed_m_s']*1000.,
        **{k+'_radial_L1_pct':s['relative_sum_absolute_deviation']*100. for k,s in r['alternatives'].items()})
def export(rs):
    assert len(rs)==28
    data=dict(analysis_only=True,plan=PLAN,plan_sha256=sha(SPEC),script_sha256=sha(__file__),rows=rs)
    dump(D/'hydrostatic.json',data)
    q=io.StringIO();w=csv.DictWriter(q,fieldnames=list(flat(rs[0])),lineterminator='\n')
    w.writeheader()
    for r in rs:w.writerow(flat(r))
    (D/'hydrostatic.csv').write_bytes(('\ufeff'+q.getvalue()).encode('utf8'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check-available',action='store_true',help='Compare only retained raw records. Write nothing.')
    o=p.parse_args()
    if (ROOT/'PORTABLE.json').is_file() and not o.check_available:raise SystemExit('Use --check-available on a review package.')
    records=[]
    if o.check_available:refs={r['path']:r for r in read(D/'hydrostatic.json')['rows']}
    for f in paths():
        if o.check_available and not (f/'raw.npz').is_file():continue
        r=trial(f);records.append(r)
        if o.check_available:assert refs[r['path']]==r
        fr=flat(r)
        print(r['group'],r['key'],*[f"{fr[k]:.5f}" for k in ('support_error_pct','radial_L1_pct','h_ref_mm')],flush=True)
    if not records:raise SystemExit('No retained raw states in this edition.')
    if not o.check_available:export(records)
    print('hydrostatic profiles',len(records))
