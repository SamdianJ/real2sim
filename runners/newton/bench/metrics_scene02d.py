"""Detailed lag and exchange-energy diagnostics on the same shell and fluid coupon."""
import numpy as np
from .metrics_scene02c import summarize as reduce_base
def summarize(case,d,c):
    v,s=reduce_base(case,d,c)
    use=v['time_s']>=.60;mg=s['fluid_weight_N']
    n=len(d['rest'])
    x=d['particle_q'][:,:n].astype(float)
    dx=np.diff(x,axis=0,prepend=x[:1])
    A=d['applied_N'].astype(float);H=d['harvest_N'].astype(float)
    HA=np.abs(H-A)
    work_a=(A*dx).sum(axis=(1,2));work_h=(H*dx).sum(axis=(1,2));work_e=(d['external_N']*dx).sum(axis=(1,2))
    s.update(support_relative_error=abs(v['support_N'][use].mean()/mg-1),mean_support_N=v['support_N'][use].mean(),
        mean_applied_over_water_weight=-v['vbd_applied_z_N'][use].mean()/mg,
        mobile_vertex_transfer_N=v['mobile_load_l1_N'][use].mean(),
        late_level_change_m=abs(v['water_level_m'][use]-v['water_level_m'][0]).max(),
        late_mean_wall_motion_m=v['max_wall_motion_m'][use].mean(),
        clamped_mapped_fraction=-v['clamped_mapped_N'][use].mean()/mg,
        synchronous_transfer_defect=np.linalg.norm(H-A,axis=2).sum(axis=1)[1:].mean()/mg,
        late_speed_m_s=v['speed_m_s'][use].max(),cum_applied_work_J=work_a.sum(),
        cum_ext_work_J=work_e.sum(),cum_matched_harvest_work_J=work_h.sum(),
        abs_work_mismatch_J=abs(work_a-work_h).sum(),max_work_step_J=abs(work_a-work_h).max(),
        # Co-located discrete work diagnostic. Not a measured MPM energy balance.
        end_level_change_m=v['water_level_m'][-1]-v['water_level_m'][0])
    v.update(cum_ext_work_J=np.cumsum(work_e),cum_applied_work_J=np.cumsum(work_a),
        cum_matched_harvest_work_J=np.cumsum(work_h),same_step_delta_N=HA.sum(axis=(1,2)))
    return v,s
