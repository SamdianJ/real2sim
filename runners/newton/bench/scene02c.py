"""Thin moving sidewall, fixed base ring and liquid via the released lagged particle proxy path.
The probes expose the source's actually applied load and destination's raw transfer separately.
No modifications to Newton. Mirrors the API use in upstream example_vbd_mpm_coupled_solver.py.
"""
import time
import numpy as np
import newton as nt
import warp as wp
from newton.solvers import SolverImplicitMPM,SolverVBD
from newton.solvers.experimental.coupled import SolverCoupledProxy
from .soft import read_input,timeline
from .scene02 import shell
from .scene02w import configure,ramp
class RecordWall(SolverVBD):
    def step(self,state_in,state_out,control,contacts,dt,**kw):
        self.observed=state_in.particle_f.numpy().copy()
        return super().step(state_in,state_out,control,contacts,dt,**kw)
class RecordFluid(SolverImplicitMPM):
    def coupling_harvest_proxy_particle_forces(self,particle_local_to_proxy_global,out_particle_f,**kw):
        super().coupling_harvest_proxy_particle_forces(particle_local_to_proxy_global,out_particle_f,**kw)
        self.harvest=out_particle_f.numpy().copy()
        wm,positions,cid=self.collect_collider_impulses(kw['state'])
        case=cid.numpy()>=0
        impulses=wm.numpy()[case].astype(float)
        self.total=impulses.sum(axis=0)
        self.torque=np.cross(positions.numpy()[case].astype(float),impulses).sum(axis=0)
        if not self.enabled:out_particle_f.zero_()
def mesh_of(p,device,reverse=False,with_base=True):
    # A contact domain seen from inside the bottle. VBD elastic normals are unchanged.
    f=p['faces'][:,::-1]
    if with_base:
        # Bottom is a flat cap joining 24 actual clamped vertices, no fabricated center node.
        bottom=[[0,i,i+1] for i in range(1,23)]
        f=np.concatenate([f,np.asarray(bottom,dtype=np.int32)])
    if reverse:f=f[:,::-1]
    return wp.Mesh(points=wp.array(p['rest'],dtype=wp.vec3,device=device),
                velocities=wp.zeros(len(p['rest']),dtype=wp.vec3,device=device),
                indices=wp.array(np.ascontiguousarray(f).reshape(-1),dtype=int,device=device))
def run(case,c,device='cuda:0',**opt):
    with wp.ScopedDevice(device):return forward(c,device)
def forward(c,device):
    start=time.perf_counter()
    p=read_input('02c');fixed=p['fixed'].astype(bool)
    x=p['initial_water'];n=len(p['rest']);nw=len(x)
    b=nt.ModelBuilder(gravity=(0,0,-9.81))
    SolverImplicitMPM.register_custom_attributes(b)
    m=shell(b,p,c)
    dm=c['spacing_m']**3*c['density_kg_m3']
    b.add_particles(x.tolist(),np.zeros_like(x).tolist(),[dm]*nw,radius=[c['spacing_m']/2]*nw)
    b.color(include_bending=True)
    model=b.finalize(device=device)
    model.mpm.friction.fill_(0.);model.mpm.tensile_yield_ratio.fill_(1.);model.mpm.viscosity.fill_(c['viscosity'])
    cfg=configure(c|dict(iterations=c['mpm_iterations']))
    ids=list(range(n));fluid=list(range(n,n+nw))
    entries=[SolverCoupledProxy.Entry(name='wall',solver=lambda v: RecordWall(v,iterations=c['iterations'],particle_enable_self_contact=False),particles=ids),
             SolverCoupledProxy.Entry(name='fluid',solver=lambda v: RecordFluid(model=v,config=cfg),particles=fluid)]
    coupling=SolverCoupledProxy.Config(iterations=c['proxy_iterations'],proxies=[SolverCoupledProxy.Proxy(
        source='wall',destination='fluid',particles=ids,proxy_particles=ids,mass_scale=c['mass_scale'],mode='lagged')])
    cp=SolverCoupledProxy(model=model,entries=entries,coupling=coupling)
    mpm=cp.solver('fluid');vbd=cp.solver('wall')
    mpm.enabled=c['feedback']
    collider=mesh_of(p,device,c['reverse'],c['base_cap'])
    mpm.setup_collider(collider_meshes=[collider],collider_body_ids=[None],collider_margins=[c['skin_m']],
        collider_friction=[c['wall_mu']],collider_particle_ids=[ids],model=cp.view('fluid'))
    dt=1/c['steps_per_s'];t=timeline(c)
    s0=model.state();s1=model.state()
    s0.mpm.particle_Jp.fill_(1.)
    control=model.control()
    pos=np.zeros((len(t),n+nw,3),np.float32);pos[0]=s0.particle_q.numpy()
    proxy=np.zeros((len(t),n,3),np.float32);actual=np.zeros_like(proxy);ext=np.zeros_like(proxy)
    total=np.zeros((len(t),3));moment=np.zeros_like(total);mom=np.zeros_like(total)
    speeds=np.zeros(len(t));x0=pos[0,:n].astype(float)
    assert np.allclose(x0,p['rest']) and np.allclose(pos[0,n:],x)
    pads=np.zeros_like(x0);mx=(abs(x0[:,2]-.058)<.014)&(abs(x0[:,1])<.010)
    assert np.any(mx)
    pads[mx,0]=-np.sign(x0[mx,0])*2./mx.sum()
    # The sphere-free fixture uses distributed pressure with zero net lateral bias.
    assert np.linalg.norm(pads.sum(0))<1.e-8
    tic=time.perf_counter()
    for j in range(1,len(t)):
        s0.clear_forces()
        forcing=np.zeros((n+nw,3),np.float32)
        forcing[:n]=pads*c['press_N']*ramp((t[j]-.10)/.08)*(1-ramp((t[j]-.24)/.08))
        if c['gamma_s']>0:
            # Cancel additional gravity due to the implicit mass scaling from the wall coupon.
            forcing[:n]-=m[:,None]*c['gamma_s']*(s0.particle_qd.numpy()[:n]+np.array([0,0,-9.81*dt]))
        forcing[:n][fixed]=0.
        s0.particle_f.assign(forcing)
        ext[j]=forcing[:n]
        cp.step(s0,s1,control,None,dt)
        pos[j]=s1.particle_q.numpy()
        proxy[j]=mpm.harvest[:n]
        actual[j]=vbd.observed[:n]-forcing[:n]
        total[j]=mpm.total;moment[j]=mpm.torque
        velocity=s1.particle_qd.numpy()[n:].astype(float)
        mom[j]=velocity.sum(axis=0)*dm;speeds[j]=np.linalg.norm(velocity,axis=1).max()
        if not np.isfinite(pos[j]).all():raise FloatingPointError('coupled trajectory became nonfinite at '+str(j))
        if j==1:tic=time.perf_counter()
        if j in (1,10) or j%100==0:print('proxy step',j,'from MPM',np.round(total[j]/dt,5),'harvest',np.round(proxy[j].sum(0),5),'to VBD',np.round(actual[j].sum(0),5),'max speed',speeds[j],flush=True)
        s0,s1=s1,s0
    end=time.perf_counter()
    data=dict(time_s=t,particle_q=pos,harvest_N=proxy,applied_N=actual,external_N=ext,
        impulse_Ns=total,moment_Nms=moment,fluid_momentum_Ns=mom,fluid_max_v=speeds,
        fixed=fixed,rest=p['rest'],faces=p['faces'],shell_kg=m,dm_kg=np.asarray(dm))
    stats=dict(steps=len(t)-1,dt_s=dt,iterations=c['iterations'],mpm_iterations=c['mpm_iterations'],warm_steps=1,graph=False,
              build_and_warm_s=tic-start,loop_s=end-tic,loop_steps_per_s=(len(t)-2)/max(1.e-8,end-tic),
              bodies=0,shapes=0,particles=n+nw,body_drive_ids=[],particle_drive_ids=np.flatnonzero(fixed).tolist(),
              force_groups=['mpm_to_proxy','actual_proxy_to_vbd'],nominal_precision='fp32',
              force_clock='impulse t_n -> destination harvest, lagged feedback to source next input. Actual wall measurements before source solve.')
    return data,stats
