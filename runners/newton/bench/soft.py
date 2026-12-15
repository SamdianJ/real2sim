"""Construction helpers for deformable probes. Newton handles the contact dynamics."""
from pathlib import Path
import numpy as np
import warp as wp
import newton as nt
from scipy.spatial.transform import Rotation,Slerp
from scipy.interpolate import PchipInterpolator
from .engine import HERE,T,simulate

def interp_pose(t0,q,t):
    x=PchipInterpolator(t0,q[:,:3],axis=0)(np.clip(t,t0[0],t0[-1]))
    quat=Slerp(t0,Rotation.from_quat(q[:,3:]))(np.clip(t,t0[0],t0[-1])).as_quat()
    return np.c_[x,quat]
def profile_mesh(profile,sectors,axis=2):
    angle=2*np.pi*np.arange(sectors)/sectors
    cs=np.stack([np.cos(angle),np.sin(angle)],axis=1)
    v=[];rows=[];tri=[]
    for r,z in profile:
        if r==0:
            rows.append(np.full(sectors,len(v)))
            v.append([0.,0.,z])
        else:
            rows.append(np.arange(sectors)+len(v))
            v.extend(np.c_[r*cs,np.full(sectors,z)])
    for row,nxt in zip(rows,rows[1:]+rows[:1]):
        for i in range(sectors):
            j=(i+1)%sectors
            if row[i]!=row[j]: tri.append([row[i],row[j],nxt[j]])
            if nxt[i]!=nxt[j]: tri.append([row[i],nxt[j],nxt[i]])
    v=np.asarray(v,dtype=np.float32)
    if axis==0:v=v[:,[2,0,1]]
    return nt.Mesh(vertices=np.ascontiguousarray(v),indices=np.asarray(tri,dtype=np.int32).ravel(),compute_inertia=False)
def collision_cfg(b,c,mu=None):
    # model.soft_contact_mu = 1, geometric mean gives requested mu.
    return b.ShapeConfig(density=0.,margin=0.,gap=0.,has_shape_collision=False,
        has_particle_collision=True,ke=c['contact_ke_N_m'],kd=c['contact_kd_Ns_m'],
        mu=(c['mu'] if mu is None else mu)**2)
def add_tets(b,p,c):
    E,nu=c['E_Pa'],c['nu']
    b.add_soft_mesh(pos=(0.,0.,0.),rot=wp.quat_identity(),scale=1.,vel=(0.,0.,0.),
        vertices=p['rest'],indices=p['tets'].ravel().tolist(),density=float(c['rho_kg_m3']),
        k_mu=E/(2*(1+nu)),k_lambda=E*nu/((1+nu)*(1-2*nu)),k_damp=c['tet_damping'],
        particle_radius=c['radius_m'],add_surface_mesh_edges=c['full_surface'],tri_ke=0.,tri_ka=0.,tri_kd=0.,
        tri_drag=0.,tri_lift=0.)
    assert b.tet_count==len(p['tets']) and b.particle_count==len(p['rest']) and np.min(b.particle_mass)>0
def prescribed(b,drives,q,label):
    body=b.add_body(xform=T(q[0,:3],q[0,3:]),is_kinematic=True,label=label)
    drives[body]=q
    return body
def run_soft(b,c,device,drives,fg,extra,**opt):
    def setup(m):
        m.soft_contact_mu=1.
        m.soft_contact_ke=float(c['contact_ke_N_m'])
        m.soft_contact_kd=float(c['contact_kd_Ns_m'])
    cp=dict(soft_contact_max=c['capacity'],soft_contact_gap=c['gap_m'],rigid_contact_max=64,
            enable_rigid_soft_full_surface_contact=c['full_surface'])
    vbd=dict(friction_epsilon=c['eps_m_s'])
    result,stats=simulate(builder=b,cfg=c,device=device,body_drives=drives,force_groups=fg,
                   vbd=vbd,collision=cp,setup_model=setup,**opt)
    result.update(extra)
    return result,stats
def timeline(c):
    return np.arange(round(c['duration_s']*c['steps_per_s'])+1)/c['steps_per_s']
def read_input(key):
    with np.load(HERE/'inputs'/(key+'.npz'),allow_pickle=False) as p:return {k:p[k] for k in p.files}
