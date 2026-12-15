"""Compact-shoulder virtual bench. Only geometric tooth crossings can earn state credit."""
import numpy as np
from scipy.spatial import cKDTree
from .metrics_scene01 import norm,lock_state
def summarize(case,d,c):
    q=d['body_q'].astype(float);t=d['time_s'];f=d['force_N'].astype(float)
    ext=d['external_N'].astype(float);drive=d['drive_N'].astype(float);dt=1./c['steps_per_s']
    initial=d['initial'].astype(float);h=float(d['scale']);n=51
    if np.max(abs(q[0]-initial))>1.e-6:raise ValueError('wrong initial state')
    if q.shape[1]!=104 or not np.isclose(h,.82):raise ValueError('wrong scale')
    lock,y=lock_state(q,d['fabric'],scale=h)
    count=lock.sum(1)
    err,idx=cKDTree(d['guide']).query(q[:,0,:3])
    s=d['path'][idx]
    pull=norm(drive[:,0])
    def first(flags,start,end,sign):
        use=(t>=start)&(t<=end)
        cond=flags&use[:,None]
        present=cond.any(axis=0)
        hit=cond.argmax(axis=0)
        order=int(present.all() and np.all(sign*np.diff(hit)>0))
        return order,[float(t[i]) if exists else None for i,exists in zip(hit,present,strict=True)]
    op,openings=first(~lock,.17,4.43,-1)
    cl,closures=first(lock,4.53,8.91,1)
    empty=(t>=4.44)&(t<=4.52);proof=t>=9.05
    carry=-np.einsum('tnj,nj->tn',f[:,1:],d['fabric'][:,:,1])*d['side']
    hv0=int(np.flatnonzero(proof)[0])
    hit=int(np.any((d['contact_counts']>=d['capacities'])&(d['capacities']>0)))
    dx=np.diff(q[:,:,:3],axis=0,prepend=q[:1,:,:3]);v=dx/dt
    m=h**3*np.r_[.022,np.full(2*n+1,.0018)]
    impulse=m[None,:,None]*np.diff(v,axis=0,prepend=v[:1])
    defect=impulse-(ext+f)*dt
    ratio=norm(defect).sum()/((norm(ext)+norm(f)).sum()*dt+1.e-12)
    proof_balance=norm(defect[hv0+1:,1:].mean(axis=0))/dt/c['proof_N']
    P=d['force_mags_N'][:,0]
    program=np.where(empty)[0]
    result=dict(initial_locked=int(count[0]),proof_ok=int(np.allclose(norm(drive[proof,1:]),c['proof_N'],rtol=1.e-5)),
       locked_preopening_min=int(count[t<.17].min()),unzipped_max=int(count[empty].max()),opened_order=op,closed_order=cl,
       first_open_s=openings,first_close_s=closures,
       opening_reach_m=float(s[0]-s[empty].max()),closing_reach_m=float(s[proof].min()-s[empty].max()),
       max_track_error_m=err.max(),end_error_m=norm(q[proof,0,:3]-d['guide'][-1]).max(),
       relocked_min=int(count[proof].min()),min_locked=int(count.min()),last_locked=int(count[-1]),
       proof_weakest_N=carry[proof].mean(axis=0).min(),pull_under_proof_N=pull[proof].max(),slider_l1_under_proof_N=P[proof].max(),
       capacity_hit=hit,list_overflow=int(d['body_list_overflow'].max()),max_tooth_step_m=norm(dx[:,1:]).max(),
       pair_sum_force_error_N=norm(f.sum(1)).max(),normalized_impulse_error=float(ratio),hold_defect_over_proof=proof_balance.max(),
       peak_contacts=int(d['contact_counts'][:,0].max()),pull_peak_N=pull.max(),max_slider_N=norm(f[:,0]).max(),
       late_overlap_m=y[proof].min(),first_lost_any_s=t[np.flatnonzero(count<n)[0]] if (count<n).any() else None)
    data=dict(time_s=t,command_m=d['command_s_m'],slider_s_m=s,track_error_m=err,locked=count,force_peak_tooth_N=norm(f[:,1:]).max(axis=1),
         slider_reaction_N=norm(f[:,0]),weakest_cross_N=carry.min(axis=1),pull_N=pull,load_N=d['load_N'],
         pull_torque_Nm=norm(d['drive_Nm']),trajectory_work_J=np.cumsum((dx[:,0]*drive[:,0]).sum(axis=1)),
         contacts=d['contact_counts'][:,0],force_balance_N=norm(defect).sum(axis=1)/dt)
    if c['local_area']:
        result.update(area_override_failures=int(d['area_override_failures'].sum()),max_overlap_sample_m=d['depth_before_m'].max(),
                slider_pair_error_N=norm(d['slider_on_tooth_N'][:,0]-f[:,0]).max())
        data['peak_overlap_m']=d['depth_before_m'].max(axis=1)
    return data,result
