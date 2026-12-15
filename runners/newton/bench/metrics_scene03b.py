"""Total resultant required at both clamps, estimated via momentum of free rigid capsules."""
import numpy as np
from .metrics_rods import summarize as baseline
def summarize(case,d,c):
    v,s=baseline('03',d,c);t=v['time_s'];dt=1./c['steps_per_s']
    x=d['body_q'][:,d['rod_ids'][1:-1],:3].astype(float)
    mass=d['segment_mass_kg'][1:-1]
    assert abs(mass.sum()-c['rhoL_kg_m']*np.linalg.norm(np.diff(d['rest'],axis=0),axis=1)[1:-1].sum())<1.e-6
    P=np.einsum('tik,i->tk',np.diff(x,axis=0,prepend=x[:1]),mass)/dt
    F=np.diff(P,axis=0,prepend=P[:1])/dt
    F[:,2]+=mass.sum()*c['gravity_m_s2'];F[0]=0.
    tail=t>5.5
    s.update(clamp_length_error_m=float(np.max(abs(np.linalg.norm(np.diff(d['rest'],axis=0),axis=-1)[[0,-1]]-c['clamp_length_m']))),
        free_mass_kg=mass.sum(),free_weight_N=mass.sum()*c['gravity_m_s2'],
        inferred_reaction_mean_z_N=F[tail,2].mean(),inferred_reaction_mean_x_N=F[tail,0].mean(),
        max_signed_lateral_error_m=np.max(abs(x[:,:,1]+.09)))
    v.update(inferred_total_x_N=F[:,0],inferred_total_z_N=F[:,2])
    return v,s
