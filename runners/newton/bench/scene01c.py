"""Generated from scene01b.py by fit_seam.py. Same stepping, clearance-checked initial assembly."""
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
from .scene01b import _apply_compact,trajectory,solids
def run(case,c,device='cuda:0',use_graph=True):
    with wp.ScopedDevice(device):return advance(c,device,use_graph)
def advance(c,device,use_graph):
    begin=time.perf_counter()
    t=timeline(c);p=read_input('01c');n=(len(p['station'])-1)//2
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
