"""Compact 103-tooth seam on the two actual R25 shoulders.
One loaded initial configuration. No force-state replay, pose writes or state-dependent locks.
Separate the rail from the flap, hand and liner. Compare stock VBD and the local quadrature prototype.
"""
import time
import numpy as np
import newton as nt
import warp as wp
from newton.solvers import SolverVBD,SolverBase
from scipy.spatial.transform import Rotation
from .soft import timeline,read_input,interp_pose
from .scene01 import _local,_sat,_rotvec,ease,build_mesh
from .engine import T,_advance,_store_bodies,_rigid_wrenches,_track_lists,_residual
from .area_contact import AreaSolver,SurfacePipeline
@wp.kernel(enable_backward=False)
def _apply_compact(counter:wp.array(dtype=int),q:wp.array(dtype=wp.transform),qd:wp.array(dtype=wp.spatial_vector),
        anchor:wp.array(dtype=wp.vec3),frame:wp.array(dtype=wp.quat),mount:wp.array(dtype=wp.quat),
        slider:wp.array(dtype=wp.transform),proof:wp.array(dtype=float),drive:wp.array(dtype=float),n:int,
        h:float,start:wp.vec3,end:wp.vec3,f:wp.array(dtype=wp.spatial_vector),saved:wp.array2d(dtype=wp.vec3),
        applied:wp.array2d(dtype=wp.vec3),motor_moment:wp.array(dtype=wp.vec3)):
    i=wp.tid()
    t=counter[0]
    pos=wp.transform_get_translation(q[i])
    rot=wp.transform_get_rotation(q[i])
    v=wp.spatial_top(qd[i])
    w=wp.spatial_bottom(qd[i])
    k3=h*h*h
    k5=k3*h*h
    F=wp.vec3(0.)
    torque=wp.vec3(0.)
    if i==0:
        dp=wp.transform_get_translation(slider[t])-pos
        dq=wp.transform_get_rotation(slider[t])*wp.quat_inverse(rot)
        F=drive[t]*_sat(k3*(1700.*dp-1.1*v),7.)
        torque=drive[t]*_sat(k5*(.12*_rotvec(dq)-.00070*w),.030)
        applied[t,0]=F
        motor_moment[t]=torque
        a=start-pos
        b=end-pos
        F+=wp.max(0.,1.-wp.length(a)/.004)*(42.*a-.12*v)
        F+=wp.max(0.,1.-wp.length(b)/.004)*(42.*b-.12*v)
    else:
        j=i-1
        u=_local(j,q,anchor,frame)
        vl=wp.quat_rotate_inv(frame[j],v)
        d=wp.cw_mul(wp.vec3(-2450.,-14.,-480.),u)-wp.cw_mul(wp.vec3(1.1,.42,.72),vl)
        sign=wp.where(j<n,1.,-1.)
        k=wp.vec3(110.,48.,70.)
        if j>0 and j!=n:
            d+=wp.cw_mul(k,_local(j-1,q,anchor,frame)-u)
        if j<2*n and j!=n-1:
            d+=wp.cw_mul(k,_local(j+1,q,anchor,frame)-u)
        applied[t,i]=wp.quat_rotate(frame[j],wp.vec3(0.,sign*proof[t],0.))
        F=k3*wp.quat_rotate(frame[j],d)+applied[t,i]
        torque=k5*(.004*_rotvec(mount[j]*wp.quat_inverse(rot))-.000021*w)
    f[i]=wp.spatial_vector(F,torque)
    saved[t,i]=F
def trajectory(p,c,t):
    a=p['path'][0];z=p['path'][-1]
    fraction=1.-ease((t-.17)/4.15)+ease((t-4.65)/4.15)
    station=np.clip(a+(z-a)*fraction,a,z)
    guide=interp_pose(p['path'],np.c_[p['guide'],p['orientation']],station)
    grip=(ease(t/.12)*(1.-ease((t-4.32)/.11))+ease((t-4.53)/.12)*(1.-ease((t-8.80)/.11))) if c['pull'] else np.zeros_like(t)
    proof=c['proof_N']*ease((t-8.98)/.06)
    return guide,station,grip,proof
def solids(p,c,initial,device):
    h=float(p['scale'])
    b=nt.ModelBuilder(gravity=(0,0,0))
    cfg=b.ShapeConfig(density=0.,ke=c['ke_N_m'],kd=c['kd_Ns_m'],mu=c['mu'],
            gap=c['gap_m'],margin=c['margin_m'],has_particle_collision=False)
    geo=[build_mesh(p,i,c,device) for i in range(8)]
    types=[]
    def shape(i,k):
        index=b.add_shape_mesh(i,mesh=geo[k],cfg=cfg)
        assert index==len(types)
        types.append(k)
        return index
    inj=lambda x:wp.diag(wp.vec3(x,x,x))
    slider=b.add_body(xform=T(initial[0,:3],initial[0,3:]),mass=.022*h**3,inertia=inj(4.e-6*h**5),label='slider')
    wall=[shape(slider,k) for k in range(3,8)]
    teeth=[];welts=[]
    for j,pose in enumerate(initial[1:]):
        i=b.add_body(xform=T(pose[:3],pose[3:]),mass=.0018*h**3,inertia=inj(6.e-8*h**5),label='tooth_'+str(j))
        assert i==j+1
        teeth.append(shape(i,int(c['plain'])))
        welts.append(shape(i,2))
    for j,y in enumerate(welts):
        for other in teeth+welts[:j]+[wall[0],wall[1],wall[-1]]:b.add_shape_collision_filter_pair(y,other)
        for k in range(j):
            if abs(p['station'][j]-p['station'][k])>1.51*p['pitch'] or not c['tooth_contact']:
                b.add_shape_collision_filter_pair(teeth[j],teeth[k])
    b.color(include_bending=True)
    return b.finalize(device=device),types
def run(case,c,device='cuda:0',use_graph=True):
    with wp.ScopedDevice(device):return advance(c,device,use_graph)
def advance(c,device,use_graph):
    begin=time.perf_counter()
    t=timeline(c);p=read_input('01b');n=(len(p['station'])-1)//2
    hz=c['steps_per_s'];dt=1./hz;size=len(t);steps=size-1
    goal,s,motor,load=trajectory(p,c,t)
    model,types=solids(p,c,p['initial'],device)
    nb=model.body_count
    assert nb==104
    args=dict(iterations=c['iterations'],rigid_body_contact_buffer_size=c['per_body'],friction_epsilon=.01)
    local=c['local_area']
    if local:
        cp=SurfacePipeline(model,p,c,types)
        sv=AreaSolver(model,**args);sv.area_ke=cp.ke
        ct=cp.ct
    else:
        cp=nt.CollisionPipeline(model,broad_phase='explicit',rigid_contact_max=c['capacity'],reduce_contacts=True)
        ct=cp.contacts()
        sv=SolverVBD(model,**args)
    def arr(x,dtype):return wp.array(x,dtype=dtype,device=device)
    fixed=[arr(p['support'],wp.vec3),arr(Rotation.from_matrix(p['fabric']).as_quat(),wp.quat),arr(p['mount'],wp.quat),
           arr(goal,wp.transform),arr(load,float),arr(motor,float),n,float(p['scale']),wp.vec3(*p['guide'][0]),wp.vec3(*p['guide'][-1])]
    saved=wp.zeros((size,nb),dtype=wp.vec3);applied=wp.zeros_like(saved);moment=wp.zeros(size,dtype=wp.vec3)
    obs=sv.observables(contacts=ct,kinds={SolverBase.ObservableKind.CONTACT_F,SolverBase.ObservableKind.SOLVER_RESIDUAL})
    s0,s1=model.state(),model.state();u=model.control()
    counter=wp.zeros(1,dtype=int);qc=wp.zeros((size,nb),dtype=wp.transform)
    fw=wp.zeros((size,nb),dtype=wp.vec3);mw=wp.zeros((size,nb),dtype=float)
    cc=wp.zeros((size,2),dtype=int);overflow=wp.zeros((size,2),dtype=int)
    residual=wp.zeros(size,dtype=float)
    def step(ia,ib):
        wp.launch(_advance,dim=1,inputs=[counter])
        ia.clear_forces()
        wp.launch(_apply_compact,dim=nb,inputs=[counter,ia.body_q,ia.body_qd,*fixed,ia.body_f,saved,applied,moment])
        if local:cp.collide(ia)
        else:cp.collide(ia,ct)
        sv.step(ia,ib,u,ct,dt,observables=obs)
        wp.launch(_residual,dim=obs.solver_residual.shape[0],inputs=[counter,obs.solver_residual,residual])
        wp.launch(_store_bodies,dim=nb,inputs=[counter,ib.body_q,qc])
        wp.launch(_track_lists,dim=1,inputs=[counter,sv.body_body_contact_overflow_max,sv.body_particle_contact_overflow_max,overflow])
        wp.launch(_rigid_wrenches,dim=ct.rigid_contact_max,inputs=[counter,ct.rigid_contact_count,
            ct.rigid_contact_shape0,ct.rigid_contact_shape1,obs.contact_f,model.shape_body,fw,cc,mw])
        if local:cp.observe(counter,obs,sv)
    wp.launch(_store_bodies,dim=nb,inputs=[counter,s0.body_q,qc])
    step(s0,s1);step(s1,s0)
    graph=None
    if wp.get_device().is_cuda and use_graph and steps>=4:
        with wp.ScopedCapture() as cap:step(s0,s1);step(s1,s0)
        graph=cap.graph
    wp.synchronize_device()
    tic=time.perf_counter()
    for it in range((steps-2)//2):
        if graph is not None:wp.capture_launch(graph)
        else:step(s0,s1);step(s1,s0)
        if it%500==499:
            wp.synchronize_device()
            print('compact steps',2*it+4,'/',steps,'time_s',round(time.perf_counter()-tic,1),flush=True)
    if steps%2:step(s0,s1)
    wp.synchronize_device()
    end=time.perf_counter()
    assert counter.numpy()[0]==steps
    result=dict(time_s=t,body_q=qc.numpy(),residual_J=residual.numpy(),body_list_overflow=overflow.numpy(),
               force_N=fw.numpy(),force_mags_N=mw.numpy(),contact_counts=cc.numpy(),capacities=np.array([ct.rigid_contact_max,0]),
               slider_goal=goal,command_s_m=s,load_N=load,external_N=saved.numpy(),drive_N=applied.numpy(),motor=motor,drive_Nm=moment.numpy())
    if local:result.update(**cp.export())
    result.update(**{k:p[k] for k in ('guide','station','side','fabric','path','support','scale','initial')})
    stats=dict(steps=steps,dt_s=dt,iterations=c['iterations'],warm_steps=2,graph=graph is not None,
        build_and_warm_s=tic-begin,loop_s=end-tic,loop_steps_per_s=(steps-2)/max(1e-10,end-tic),shape_pairs=len(model.shape_contact_pairs),
        area_candidates=cp.candidates if local else None,particles=0,bodies=nb,shapes=model.shape_count,
        body_drive_ids=[],particle_drive_ids=[],force_groups=['slider']+[f'T{j:02d}' for j in range(nb-1)],nominal_precision='fp32',
        force_clock='step end CONTACT_F. No driven bodies. Stored motor force excludes passive end detents and textile support.',
        collision_path='symmetric area prototype' if local else 'stock VBD mesh contacts')
    return result,stats
