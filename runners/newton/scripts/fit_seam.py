"""Exact static hard-pair clearance before any motion.
An engineering alternative to cloning overlapped compact tooth poses. The fabric
frames, anchor stations, pitch and slider geometry stay at the reference values.
"""
import numpy as np
import sys, json
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation as R
from inventory import ROOT,sha
sys.path.insert(0,str(ROOT))
from bench.score import dump,read
from bench.metrics_scene01 import lock_state
from bench.metrics_scene01c import hard_gaps
from zip_audit import parts,tgt
directory=ROOT/'bench/inputs'
def fit(p,nominal_mm=2.46,goal_mm=.035):
    mesh=parts(p)[0]['mesh']
    frames=p['fabric'];axis=frames[:,:,1]*p['side'][:,None]
    base=p['support']-axis*float(p['scale'])*.00385
    rot=R.from_quat(p['mount']).as_matrix()
    order=np.argsort(p['station']);i,j=order[:-1],order[1:]
    H=rot[i].transpose(0,2,1);D=H@rot[j];L=frames[:,:,0]
    tr=base*1000.+axis*.5*nominal_mm
    def gaps(dt):
        v=(H@dt[...,None])[...,0];X=np.concatenate([D,v[...,None]],axis=2)
        return np.array([mesh.transform(T).min_gap(mesh,.18) for T in X])
    s=np.zeros(103)
    def diff(s):
        r=tr+s[:,None]*L
        return r[j]-r[i]
    def pose(s):return np.vstack([p['initial'][0],np.c_[(tr+s[:,None]*L)/1000.,p['mount']]])
    nominal=pose(s);prior=gaps(diff(s))
    assert np.min(prior)>0.
    for it in range(4):
        T=diff(s);v=gaps(T);q=L*.00005;A=np.zeros((102,103))
        for k,direction in [(i,-1),(j,1)]:
            A[np.arange(102),k]=(gaps(T+q[k]*direction)-v)/.00005
        need=goal_mm-v+A@s
        res=minimize(lambda x:.5*x@x,s,jac=lambda x:x,method='SLSQP',
                   bounds=[(-.08,.08) if k not in order[[0,-1]] else (0,0) for k in range(103)],
                   constraints=[dict(type='ineq',fun=lambda x:A@x-need,jac=lambda x:A)],
                   options={'ftol':1.e-12})
        if not res.success:raise ValueError(res.message)
        s=res.x
        if np.min(gaps(diff(s)))>=goal_mm-1.e-8:break
    q=pose(s)
    states=[]
    for tag,z in [('published',p['initial']),('aligned',nominal),('placed',q),('placed_fp32',q.astype(np.float32).astype(float))]:
        seated,travel=lock_state(z[None],frames,float(p['scale']))
        h=hard_gaps(p,z)
        h.update(state=tag,locks=seated.sum(),minimum_interlock_mm=travel.min()*1000,
           peak_center_change_mm=np.linalg.norm(z[1:,:3]-p['initial'][1:,:3],axis=1).max()*1e3,
           max_angle_change_deg=np.rad2deg((R.from_quat(z[1:,3:])*R.from_quat(p['initial'][1:,3:]).inv()).magnitude().max()))
        states.append(h)
        if tag.startswith('placed'):assert h['min_gap_mm']>.03497 and h['intersecting']==0 and h['locks']==51
    return q,dict(reference_sha=sha(directory/'01b.npz'),method='Both banks re-aligned with their original mounting frames. Body origin offset from seam +/-1.23 mm in those frames. Keep the extreme endpoints and all supports unchanged. Only allow up to 0.08 mm tangent at interior stations. Minimize sum of squared tangent displacements with a local linearized gap constraint, recheck full 3D hard geometry on all pairs.',
        hypothesis='This is an alternative installation prior, not a measured free state. Initial overlap between the loaded tooth banks is removed. The dynamics, constraints, contact law, and force drive are unchanged. The stitched welt is separate from the hard teeth.',
        nominal_bank_spacing_mm=nominal_mm,desired_gap_mm=goal_mm,margin_per_body_mm=.015,
        max_tangent_correction_mm=np.abs(s).max(),tangent_correction_mm=s,
        all_hard_checks=states,ordered_rows=order+1,unshifted_gaps_mm=prior,final_gaps_mm=gaps(diff(s)))
def main():
    with np.load(directory/'01b.npz') as f:p=dict(f)
    q,data=fit(p);alt=directory/'01c.npz'
    p['initial']=q
    if alt.exists():
        with np.load(alt) as f:assert all(np.allclose(f[k],p[k],atol=1.e-10,rtol=1.e-10) for k in p)
    else:np.savez_compressed(alt,**p)
    data['input_sha']=sha(alt)
    dump(tgt/'seating.json',data)
    for k in data['all_hard_checks']:print(k)
    h=ROOT/'bench'
    # Keep the pre-existing engine and the recorded 01b trials untouched.
    src=(h/'scene01b.py').read_text(encoding='utf-8')
    imports=src[src.index('import time'):src.index('@wp.kernel')]
    loop=src[src.index('def run('):].replace("read_input('01b')","read_input('01c')")
    new='"""Generated from scene01b.py by fit_seam.py. Same stepping, clearance-checked initial assembly."""\n'+imports+(
        'from .scene01b import _apply_compact,trajectory,solids\n')+loop
    (h/'scene01c.py').write_text(new,encoding='utf-8')
    for tag in ('','-area'):
        g=read(h/'protocols'/('01b'+tag+'.json'));g['id']='01c';g['rev']=2
        g['source']='Same 103 compact teeth and fixed seam as 01b. Independently installed with profile and discrete seating optimization, scripts/fit_seam.py. Prior poses of teeth are not used as control.'
        g['motion']=g['motion'].replace('One loaded initial state.', 'Alternative assembly with positive geometric clearance for all hard pairs.')
        g['design_assumptions'][0]='Opposite mounting offsets of 1.23 mm in original material frames. Constrained tangential redistribution within 80 micrometres. Target static hard gap 35 micrometres (15 micrometres margin on each face plus 5 micrometres). No edit after t=0.'
        g['followup']='Geometric quality of initial assembly. All prior gates retained, add positive time-zero clearance and no hard overlap. Dynamic overlap analyzed separately.'
        g['rules'].extend([['protocol','initial_hard_intersections','==',0],['numerical_guard','initial_free_gap_m','>',0.]])
        g['rule_source']+=' 补充检查所有硬齿及拉头硬件的起始构型，要求扣除双边距后仍有正净距。'
        if tag=='-area':g['variations'].update(high4=dict(area_k_N_m3=2.4e9),high8=dict(area_k_N_m3=4.8e9),high4_half=dict(area_k_N_m3=2.4e9,steps_per_s=2000))
        dump(h/'protocols'/('01c'+tag+'.json'),g)
if __name__=='__main__':main()
