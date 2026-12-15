"""Official Newton implicit MPM, no artificial tank projection or particle teleportation.
Variant inputs: closed-bottom, open-neck rigid carrier and a stationary receiving cup.
"""
import time
import numpy as np
import warp as wp
import newton as nt
from newton.solvers import SolverImplicitMPM
from scipy.spatial.transform import Rotation
from .engine import HERE,T
from .soft import profile_mesh,read_input,timeline
PROFILE=np.array([[.028,.002],[.033,.009],[.034,.034],[.030,.058],[.031,.085],[.033,.116],
    [.030,.130],[.018,.148],[.0125,.155],[.0125,.172]])
def hollow(profile,h,drain=False):
    outer=profile+np.array([h,0.])
    return np.vstack(([[0.,profile[0,1]-h],[outer[0,0],profile[0,1]-h]],outer,profile[::-1],
                      [[0.,profile[0,1]]])) if not drain else np.vstack((outer,profile[::-1]))
def ramp(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)
def angle(t,stop,c):
    if not c['tilt']:return 0.
    def tip(s):
        u=s-.5
        return np.deg2rad(90.*ramp(u/3.6)+12.*ramp((u-3.6)/5.))
    if stop is None or t<stop:return tip(t)
    return tip(stop)*(1.-ramp((t-stop)/.72))
def motion(t,stop,c):
    a=angle(t,stop,c);q=Rotation.from_euler('y',a)
    mouth=np.array([.097,0.,.281])+np.array([.061,0.,-.170])*ramp(a/np.deg2rad(88.))
    return np.r_[mouth-q.apply([0.,0.,.172]),q.as_quat()]
def travel(c,dt,x,y):
    return np.r_[(y[:3]-x[:3])/dt, (Rotation.from_quat(y[3:])*Rotation.from_quat(x[3:]).inv()).as_rotvec()/dt]
def configure(c):
    cfg=SolverImplicitMPM.Config()
    cfg.voxel_size=c['voxel_m'];cfg.max_iterations=c['iterations'];cfg.tolerance=c['tolerance']
    cfg.warmstart_mode='particles';cfg.strain_basis='P0';cfg.collider_basis='pic';cfg.velocity_basis='Q1'
    cfg.volume_recovery_time=c['recovery_s'];cfg.volume_recovery_measurement='grid'
    cfg.collider_velocity_mode='forward'
    return cfg
def run(case,c,device='cuda:0',**opt):
    with wp.ScopedDevice(device):return run_device(c,device)
def run_device(c,device):
    start=time.perf_counter()
    dt=1./c['steps_per_s']; t=timeline(c);n=len(t)
    data=read_input('02r-'+c['fill'])
    q0=motion(0.,None,c)
    initial=data['initial_water'].astype(float)+q0[:3]
    N=len(initial)
    b=nt.ModelBuilder(gravity=(0.,0.,-9.81))
    SolverImplicitMPM.register_custom_attributes(b)
    cfg=b.ShapeConfig(density=0.,mu=c['wall_mu'],ke=1.e5,kd=10.,margin=0.,
        has_shape_collision=False,has_particle_collision=True)
    carrier=b.add_body(xform=T(q0[:3],q0[3:]),is_kinematic=True,label='rigid_bottle')
    mouth=PROFILE.copy()
    bottle=hollow(mouth,c['wall_m'],c['drain'])
    cup=hollow(np.array([[.055,.004],[.055,.093]]),c['wall_m'])
    b.add_shape_mesh(carrier,mesh=profile_mesh(bottle,c['sectors']),cfg=cfg)
    b.add_shape_mesh(-1,xform=T((c['cup_x_m'],0.,0.)),mesh=profile_mesh(cup,c['sectors']),cfg=cfg)
    dm=c['density_kg_m3']*c['spacing_m']**3
    b.add_particles(initial.tolist(),np.zeros_like(initial).tolist(),mass=[dm]*N,radius=[c['spacing_m']/2]*N)
    model=b.finalize(device=device)
    model.mpm.friction.fill_(0.);model.mpm.tensile_yield_ratio.fill_(1.);model.mpm.viscosity.fill_(c['viscosity'])
    solver=SolverImplicitMPM(model,config=configure(c))
    body_ids=solver.collider_body_index.numpy()
    assert len(body_ids)==2 and set(body_ids.tolist())=={-1,0},body_ids
    solver.setup_collider(collider_projection_threshold=[c['projection_threshold_m']]*len(body_ids))
    body_ids=solver.collider_body_index.numpy()
    s0=model.state();s1=model.state()
    s0.mpm.particle_Jp.fill_(1.)
    positions=np.empty((n,N,3),np.float32);positions[0]=initial
    bodies=np.empty((n,1,7),np.float32);bodies[0,0]=q0
    force=np.zeros((n,2,3));torque=np.zeros_like(force)
    momentum=np.zeros((n,3))
    projection=np.zeros((n,3));corr=np.zeros(n)
    mean_Jp=np.ones(n);max_speed=np.zeros(n)
    outflow=np.zeros(n);control_rate=np.zeros(n)
    exited=np.zeros(N,dtype=bool)
    stop=None;last=0.;rate=0.
    vel0=np.zeros(3)
    tic=time.perf_counter()
    for j in range(1,n):
        if c['feedback'] and c['tilt'] and (j-1)%round(.01/dt)==0:
            loss=exited.mean()
            decay=np.exp(-.01/.16)
            rate=decay*rate+(1.-decay)*max(0.,(loss-last)/.01)
            if stop is None and loss+.185*rate>=.50 and t[j-1] <= 12.5:stop=t[j-1]
            last=loss
        a=motion(t[j-1],stop,c);q=motion(t[j],stop,c)
        bodies[j,0]=q
        vel=travel(c,dt,a,q)
        s0.body_q.assign(a[None].astype('f'))
        s0.body_qd.assign(vel[None].astype('f'))
        solver.step(s0,s1,None,None,dt)
        impulses,at,ids=solver.collect_collider_impulses(s1)
        ids=ids.numpy();value=impulses.numpy().astype(float);xyz=at.numpy().astype(float)
        for k,body_id in enumerate(body_ids):
            mask=ids==k;f=value[mask]/dt
            group=0 if body_id==0 else 1
            force[j,group]=np.sum(f,axis=0)
            pivot=q[:3] if group==0 else [c['cup_x_m'],0.,.004]
            torque[j,group]=np.cross(xyz[mask]-pivot,f).sum(axis=0)
        if c['project']:
            before=s1.particle_q.numpy().copy()
            v0=s1.particle_qd.numpy().astype(float).sum(axis=0)
            s1.body_q.assign(a[None].astype('f'));s1.body_qd.assign(vel[None].astype('f'))
            solver.project_outside(s1,s1,dt)
        x=s1.particle_q.numpy()
        v=s1.particle_qd.numpy().astype(float)
        if c['project']:
            projection[j]=dm*(v.sum(axis=0)-v0)
            corr[j]=np.linalg.norm(x-before,axis=1).max()
        if not np.isfinite(x).all() or not np.isfinite(v).all():raise FloatingPointError(f'nonfinite MPM state at step {j}')
        momentum[j]=dm*v.sum(axis=0);max_speed[j]=np.linalg.norm(v,axis=1).max()
        positions[j]=x
        local=(x-q[:3])@Rotation.from_quat(q[3:]).as_matrix()
        exited|=(local[:,2]>.172+.46*c['spacing_m'])&(np.sum(local[:,:2]**2,axis=1)<.018**2)
        outflow[j]=exited.mean();control_rate[j]=rate
        mean_Jp[j]=np.mean(s1.mpm.particle_Jp.numpy())
        s0,s1=s1,s0
        if j==1:tic=time.perf_counter()
        if j%400==0:print(f'MPM step {j}/{n-1}, mass through mouth {outflow[j]:.3f}, vmax {max_speed[j]:.3f} m/s',flush=True)
    end=time.perf_counter()
    result=dict(time_s=t,particle_q=positions,body_q=bodies,profile=PROFILE,cup_profile=cup,
        mass_kg=np.asarray(N*dm),force_N=force,torque_Nm=torque,momentum_Ns=momentum,project_Ns=projection,
        correction_m=corr,Jp_avg=mean_Jp,max_speed_m_s=max_speed,
        through_mouth=outflow,rate_s_inv=control_rate,stop_s=np.asarray(-1. if stop is None else stop))
    stats=dict(steps=n-1,dt_s=dt,iterations=c['iterations'],warm_steps=1,graph=False,
        build_and_warm_s=tic-start,loop_s=end-tic,loop_steps_per_s=(n-2)/max(1.e-8,end-tic),
        particles=N,bodies=1,shapes=2,body_drive_ids=[0],particle_drive_ids=[],
        force_groups=['carrier','cup'],nominal_precision='fp32',
        force_clock='t_i, sum collect_collider_impulses before any optional solver.project_outside, divided by dt. Row 0 is padding.')
    return result,stats
