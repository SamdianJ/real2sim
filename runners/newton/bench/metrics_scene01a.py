"""No revision of the baseline engagement or force requirements. Add geometric and momentum diagnostics."""
import numpy as np
from .metrics_scene01 import summarize as standard,lock_state,norm
def summarize(case,d,c):
    v,m=standard(case,d,c)
    t=d['time_s'];f=d['force_N'].astype(float)
    tool=d['slider_on_tooth_N'].astype(float)
    teeth=f-tool
    tap=d['external_N'].astype(float)
    y=d['body_q'][:,:,:3].astype(float)
    dx=np.diff(y,axis=0,prepend=y[:1])
    work=np.sum(dx[:,0]*tap[:,0],axis=1)
    impulse=np.diff(dx,axis=0,prepend=dx[:1])*np.r_[.022,np.full(27,.0018)][None,:,None]*c['steps_per_s']
    defect=norm(impulse-(f+tap)/c['steps_per_s']).sum(axis=1)
    pair_error=norm(f.sum(axis=1))
    lock,_=lock_state(d['body_q'],d['fabric'])
    windows=(t>=1.22)&(t<=1.36) if not c.get('loaded_restart') else t>=.10
    slices=['wing','cheek','teeth','divider']
    for i,name in enumerate(slices):
        v[name+'_l1_N']=d['pair_l1_N'][:,i]
        v[name+'_overlap_m']=d['depth_before_m'][:,i]
        m[name+'_max_overlap_m']=v[name+'_overlap_m'].max()
        m[name+'_peak_l1_N']=v[name+'_l1_N'].max()
    mask=t<=1.12
    v.update(slider_work_J=np.cumsum(work),pair_sum_error_N=pair_error,dynamic_defect_Ns=defect,
         worst_signed_overlap_m=d['depth_before_m'].max(axis=1),teeth_net_N=norm(teeth[:,1:]).sum(axis=1))
    m.update(force_pair_error_N=pair_error.max(),slider_force_error_N=norm(tool[:,0]-f[:,0]).max(),
        max_overlap_sample_m=v['worst_signed_overlap_m'].max(),integrated_impulse_defect=defect.sum()/(norm(f+tap).sum()/c['steps_per_s']+1.e-12),
        area_override_failures=int(d['area_override_failures'].sum()),positive_drive_work_J=np.maximum(work,0.).sum(),
        feed_work_J=work[mask].sum(),hold_l1_slider_N=d['pair_l1_N'][windows][:,[0,1,3]].sum(axis=1).max(),
        held_actual_sites=np.all(lock[windows],axis=0).astype(int).tolist())
    return v,m
