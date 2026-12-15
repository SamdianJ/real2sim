"""Independent area-penalty adapter over Newton 1.9.0 VBD for the 28-body zipper coupon.
No changes to the installed package or any legacy implementation. No tied tooth poses.
"""
from pathlib import Path
import time
import numpy as np
import warp as wp
import newton as nt
from newton.solvers import SolverBase
from scipy.spatial.transform import Rotation
from .engine import T,_advance,_store_bodies,_rigid_wrenches,_track_lists,_residual
from .scene01 import _drive_teeth,commands
from .soft import read_input,timeline
from .area_contact import AreaSolver,SurfacePipeline
def solids(p,c,initial,device):
    n=(len(initial)-2)//2
    b=nt.ModelBuilder(gravity=(0,0,0))
    cfg=b.ShapeConfig(density=0.,ke=600.,kd=c['kd_Ns_m'],mu=c['mu'],
            gap=c['gap_m'],margin=c['margin_m'],has_particle_collision=False)
    solids=[nt.Mesh(vertices=p[f'v{i}'].astype('f'),indices=p[f'f{i}'].astype('i').ravel(),compute_inertia=False) for i in range(8)]
    types=[]
    def shape(i,k):
        index=b.add_shape_mesh(i,mesh=solids[k],cfg=cfg)
        assert index==len(types)
        types.append(k)
        return index
    inj=lambda x:wp.diag(wp.vec3(x,x,x))
    slider=b.add_body(xform=T(initial[0,:3],initial[0,3:]),mass=.022,inertia=inj(4.e-6),label='puller')
    wall=[shape(slider,k) for k in range(3,8)]
    teeth=[];welts=[]
    for j,pose in enumerate(initial[1:]):
        i=b.add_body(xform=T(pose[:3],pose[3:]),mass=.0018,inertia=inj(6.e-8),label='tooth_'+str(j))
        assert i==j+1
        teeth.append(shape(i,int(c['plain'])))
        welts.append(shape(i,2))
    for j,y in enumerate(welts):
        for other in teeth+welts[:j]+[wall[0],wall[1],wall[-1]]:b.add_shape_collision_filter_pair(y,other)
        for k in range(j):
            if abs(p['station'][j]-p['station'][k])>1.51*p['pitch'] or not c['tooth_contact']:
                b.add_shape_collision_filter_pair(teeth[j],teeth[k])
    b.color(include_bending=True)
    model=b.finalize(device=device)
    return model,types
def run(case,c,device='cuda:0',use_graph=True):
    with wp.ScopedDevice(device):
        return advance(c,device,use_graph)
def advance(c,device,use_graph):
    begin=time.perf_counter()
    t=timeline(c);p=read_input('01')
    n=(len(p['station'])-1)//2
    hz=c['steps_per_s'];dt=1./hz;size=len(t);steps=size-1
    restart=c.get('loaded_restart',False)
    goal,abscissa,load=commands(t if not restart else np.full_like(t,1.29),p,c)
    initial=read_input('01-hold')['initial'] if restart else np.vstack((goal[0],np.c_[p['support'],p['mount']]))
    model,types=solids(p,c,initial,device)
    nb=model.body_count
    assert nb==28
    cp=SurfacePipeline(model,p,c,types)
    ct=cp.ct
    sv=AreaSolver(model,iterations=c['iterations'],rigid_body_contact_buffer_size=c['per_body'],friction_epsilon=.01)
    sv.area_ke=cp.ke
    def arr(x,dtype):return wp.array(x,dtype=dtype,device=device)
    fixed=[arr(p['support'],wp.vec3),arr(Rotation.from_matrix(p['fabric']).as_quat(),wp.quat),arr(p['mount'],wp.quat),
           arr(goal,wp.transform),arr(load,float),n,float(c['tape_ky_scale']),float(c['pull_limit_N'])]
    saved=wp.zeros((size,nb),dtype=wp.vec3)
    obs=sv.observables(contacts=ct,kinds={SolverBase.ObservableKind.CONTACT_F,SolverBase.ObservableKind.SOLVER_RESIDUAL})
    s0,s1=model.state(),model.state()
    u=model.control()
    counter=wp.zeros(1,dtype=int)
    qc=wp.zeros((size,nb),dtype=wp.transform)
    fw=wp.zeros((size,nb),dtype=wp.vec3);mw=wp.zeros((size,nb),dtype=float)
    cc=wp.zeros((size,2),dtype=int);overflow=wp.zeros((size,2),dtype=int)
    residual=wp.zeros(size,dtype=float)
    def step(ia,ib):
        wp.launch(_advance,dim=1,inputs=[counter])
        ia.clear_forces()
        wp.launch(_drive_teeth,dim=nb,inputs=[counter,ia.body_q,ia.body_qd,*fixed,ia.body_f,saved])
        cp.collide(ia)
        sv.step(ia,ib,u,ct,dt,observables=obs)
        wp.launch(_residual,dim=obs.solver_residual.shape[0],inputs=[counter,obs.solver_residual,residual])
        wp.launch(_store_bodies,dim=nb,inputs=[counter,ib.body_q,qc])
        wp.launch(_track_lists,dim=1,inputs=[counter,sv.body_body_contact_overflow_max,sv.body_particle_contact_overflow_max,overflow])
        wp.launch(_rigid_wrenches,dim=ct.rigid_contact_max,inputs=[counter,ct.rigid_contact_count,
            ct.rigid_contact_shape0,ct.rigid_contact_shape1,obs.contact_f,model.shape_body,fw,cc,mw])
        cp.observe(counter,obs,sv)
    wp.launch(_store_bodies,dim=nb,inputs=[counter,s0.body_q,qc])
    step(s0,s1);step(s1,s0)
    graph=None
    if wp.get_device().is_cuda and use_graph and steps>=4:
        with wp.ScopedCapture() as capture:
            step(s0,s1);step(s1,s0)
        graph=capture.graph
    wp.synchronize_device()
    tic=time.perf_counter()
    for _ in range((steps-2)//2):
        if graph is not None:wp.capture_launch(graph)
        else:step(s0,s1);step(s1,s0)
    if steps%2:step(s0,s1)
    wp.synchronize_device()
    end=time.perf_counter()
    assert counter.numpy()[0]==steps
    result=dict(time_s=t,body_q=qc.numpy(),residual_J=residual.numpy(),body_list_overflow=overflow.numpy(),
               force_N=fw.numpy(),force_mags_N=mw.numpy(),contact_counts=cc.numpy(),capacities=np.array([ct.rigid_contact_max,0]),
               slider_goal=goal,command_s_m=abscissa,load_N=load,external_N=saved.numpy(),**cp.export())
    result.update(**{k:p[k] for k in ('guide','station','side','fabric','path','support')})
    stats=dict(steps=steps,dt_s=dt,iterations=c['iterations'],warm_steps=2,graph=graph is not None,
        build_and_warm_s=tic-begin,loop_s=end-tic,loop_steps_per_s=(steps-2)/max(1e-10,end-tic),shape_pairs=cp.pairs,
        area_candidates=cp.candidates,particles=0,bodies=nb,shapes=model.shape_count,body_drive_ids=[],particle_drive_ids=[],
        force_groups=['slider']+[f'T{j:02d}' for j in range(nb-1)],nominal_precision='fp32',
        area_method='symmetric face quadrature, nearest surface, frozen normals during step. No legacy trajectory as drive.',
        force_clock='step end CONTACT_F with all pairs observed independently. Depth is measured at step start on selected oriented samples.')
    return result,stats
