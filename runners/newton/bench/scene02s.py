"""Engaged cap only. Three independent coordinates in Newton SolverMuJoCo (CPU).
Two coaxial inertias (theta measured relative to the bottle), one sliding mass,
one linear joint equality, two limits, two torque-limited external drives.
The dry-friction law contributes forces only; no q or qd writes after t=0.
"""
import time
import numpy as np
import warp as wp
import newton as nt
from newton.solvers import SolverMuJoCo,mujoco

def assembly(c):
    b=nt.ModelBuilder(gravity=(0.,0.,0.))
    def link(m,I,label):
        return b.add_link(mass=m,inertia=wp.diag(wp.vec3(I,I,I)),label=label)
    bottle=link(.33,c['bottle_I_kgm2'],'bottle')
    collar=link(.001,c['cap_I_kgm2']-.0000006,'cap_rotation')
    cap=link(c['axial_mass_kg'],.0000006,'cap_lift')
    def r(a,b2,**kw):
        return b.add_joint_revolute(parent=a,child=b2,axis=nt.Axis.Z,armature=0.,**kw)
    rot=r(-1,bottle,label='base')
    theta=r(bottle,collar,label='theta',limit_lower=0.,limit_upper=1.5*np.pi,
            limit_ke=c['limit_ke'],limit_kd=c['limit_kd'])
    z=b.add_joint_prismatic(parent=collar,child=cap,axis=nt.Axis.Z,label='lift',armature=0.)
    b.add_articulation([rot,theta,z],label='screw')
    d=c['impedance']
    mujoco.add_equality_joint(b,z,theta,polycoef=(0.,c['lead_m']/(2*np.pi)),enabled=c['screw'],
            solref=(c['solref_s'],1.),solimp=(d,d,.001,.5,2.))
    model=b.finalize(device='cpu')
    sv=SolverMuJoCo(model,use_mujoco_cpu=True,disable_contacts=True,iterations=c['iterations'],
                    integrator='euler',update_data_interval=0,solver='newton',tolerance=1.e-12)
    return model,sv
def schedule(t):
    def S(u):
        r=np.clip(u,0.,1.)
        return r*r*(3.-2.*r)
    def move(x):
        u=(x-1.30)/1.36
        a=.75*np.pi*S(x/1.3)+(.75*np.pi+np.deg2rad(4))*S((x-2.66)/1.30)
        return a,1.-S(u/.28)*(1.-S((u-.72)/.28))
    o,c1=move(t-.25);z,c2=move(t-4.85)
    # The end stop, not the switch, determines whether the cap got to the target.
    goal=np.where(t<4.55,o,1.5*np.pi-z)
    grip=c1*c2*S(t/.15)*(1.-S((t-4.36)/.10)+S((t-4.63)/.15))*(1.-S((t-8.96)/.12))
    vel=np.gradient(goal,t)
    axial=S(t/.16)*(1.-S((t-8.95)/.15))
    return np.column_stack([goal,vel,grip,axial])
def run(case,c,device='cpu',use_graph=False):
    if device!='cpu':raise ValueError('02s uses Newton SolverMuJoCo CPU. Select --device cpu.')
    with wp.ScopedDevice(device):return advance(c)
def advance(c):
    begin=time.perf_counter()
    m,sv=assembly(c)
    a,b,u=m.state(),m.state(),m.control()
    md=sv.mj_model;d=sv.mj_data
    if list(md.jnt_type[:3])!=[3,3,2] or md.nv!=3 or np.any(d.qpos):raise ValueError('unexpected assembly or initial state')
    if not np.isclose(md.eq_data[0,1],c['lead_m']/(2*np.pi)) or (int(md.eq_obj1id[0]),int(md.eq_obj2id[0]))!=(2,1):
        raise ValueError('wrong equality coefficient or indices')
    nt.eval_fk(m,a.joint_q,a.joint_qd,a)
    hz=c['steps_per_s'];dt=1./hz
    steps=int(round(hz*c['duration_s']))
    t=np.arange(steps+1)/hz
    schedule_at_t=schedule(t)
    q=np.zeros((steps+1,3));v=np.zeros_like(q);direct=np.zeros_like(q)
    internal=np.zeros_like(q);aux=np.zeros((steps+1,6));rows=np.zeros((steps+1,2))
    state_errors=np.zeros((steps+1,2))
    ib=c['bottle_I_kgm2'];ic=c['cap_I_kgm2']
    Ired=ib*ic/(ib+ic)
    pitch=c['lead_m']/(2.*np.pi) if c['screw'] else 0.
    eff=Ired+c['axial_mass_kg']*pitch**2
    sf=c['break_Nm'];dyn=c['running_Nm'];df=c['viscous_Nms']
    def limit(x,y):return min(y,max(-y,x))
    ctrl=u.joint_f.numpy()
    tic=time.perf_counter()
    for j in range(1,steps+1):
        base,angle,z=q[j-1]
        wb,w,vz=v[j-1]
        target,rate,strength,fa=schedule_at_t[j-1]
        right=limit(.76*(target-base-angle)+.009*(rate-wb-w),strength*c['right_cap_Nm'])
        left=limit(-c['left_k_Nm']*base-c['left_d_Nms']*wb,c['left_cap_Nm'])
        load=fa*c['axial_N']
        # Approximate stiction budget for a sticking relative joint. Newton enforces
        # the actual soft equality and mechanical limits with the resulting forces.
        effort=Ired*(right/ic-left/ib)+pitch*load
        max_coulomb=(sf if angle<.07 else c['static_Nm']) if abs(w)<.025 else dyn
        friction=limit(eff*w/dt+effort-df*w,max_coulomb)+df*w
        ctrl[:]=[left+right,right-friction,load]
        sv.step(a,b,u,None,dt)
        a,b=b,a
        q[j]=d.qpos;v[j]=d.qvel
        internal[j]=d.qfrc_constraint;direct[j]=d.qfrc_applied
        aux[j]=[left,right,friction,load,effort,max_coulomb]
        if d.nefc:
            k=d.efc_type==0
            rows[j]=[int(k.sum()),float(d.efc_force[k].sum())]
        state_errors[j]=[np.max(abs(a.joint_q.numpy()-q[j])),np.max(abs(a.joint_qd.numpy()-v[j]))]
    end=time.perf_counter()
    stats=dict(steps=steps,dt_s=dt,iterations=c['iterations'],warm_steps=0,graph=False,
               build_and_warm_s=tic-begin,loop_s=end-tic,loop_steps_per_s=steps/(end-tic),
               particles=0,bodies=m.body_count,shapes=m.shape_count,body_drive_ids=[],particle_drive_ids=[],
               force_groups=['bottle yaw','relative cap angle','cap height'],
               nominal_precision='MuJoCo CPU integration fp64, Newton joint_f and state buffers fp32',
               force_clock='qfrc applied/constraint at input, q and v output at step end',
               constraints='Coaxial fixture only. Gravity absent, the prescribed axial force is a net load. No detachment.')
    result=dict(time_s=t,command=schedule_at_t,q=q,v=v,qfrc_applied=direct,qfrc_constraint=internal,
         eq_record=rows,actuators=aux,state_error=state_errors,eq_coeff=md.eq_data[0].copy(),
         runtime_imp=md.eq_solimp[0].copy(),runtime_ref=md.eq_solref[0].copy(),
         runtime_inertias=md.body_inertia[:,2].copy(),runtime_mass=md.body_mass.copy(),
         runtime_armature=md.dof_armature.copy(),warning_count=np.asarray([w.number for w in d.warning]))
    return result,stats
