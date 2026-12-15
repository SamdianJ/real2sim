"""Public Newton 1.9 VBD stepper. State is always advanced by Newton.

Only declared fixture bodies are written. q, particle points and contact
wrenches are sampled at every substep. CONTACT_F [0:3] is the force on
side 0. Soft rows start at rigid_contact_max and act on the rigid shape.
"""
import time
from pathlib import Path
import numpy as np
import warp as wp
import newton as nt
from scipy.spatial.transform import Rotation
from newton.solvers import SolverBase, SolverVBD

HERE=Path(__file__).resolve().parent
def motion_velocity(motion,dt):
    v=np.zeros(motion.shape[:2]+(6,),np.float32)
    v[1:,:,:3]=np.diff(motion[:,:,:3],axis=0)/dt
    if motion.shape[1]:
        q=Rotation.from_quat(motion[:,:,3:].reshape(-1,4))
        m=motion.shape[1]
        v[1:,:,3:]=(q[m:]*q[:-m].inv()).as_rotvec().reshape(-1,m,3)/dt
    return v

def T(xyz=(0,0,0),quat=(0,0,0,1)):
    return wp.transform(wp.vec3(*map(float,xyz)),wp.quat(*map(float,quat)))

def wxyz(identity_count):
    q=np.zeros((identity_count,7),np.float32);q[:,6]=1.
    return q

@wp.kernel(enable_backward=False)
def _advance(counter:wp.array(dtype=int)):
    counter[0]+=1

@wp.kernel(enable_backward=False)
def _track_lists(counter:wp.array(dtype=int), bb:wp.array(dtype=int),
                 bp:wp.array(dtype=int),log:wp.array2d(dtype=int)):
    log[counter[0],0]=bb[0]
    log[counter[0],1]=bp[0]

@wp.kernel(enable_backward=False)
def _residual(counter:wp.array(dtype=int),values:wp.array(dtype=float),history:wp.array(dtype=float)):
    i=wp.tid()
    wp.atomic_max(history,counter[0],values[i])

@wp.kernel(enable_backward=False)
def _drive(counter:wp.array(dtype=int), indices:wp.array(dtype=int),
           traj:wp.array2d(dtype=wp.transform),qd:wp.array2d(dtype=wp.spatial_vector),
           bq:wp.array(dtype=wp.transform), bqd:wp.array(dtype=wp.spatial_vector)):
    i=wp.tid()
    j=indices[i]
    t=counter[0]
    bq[j]=traj[t,i]
    bqd[j]=qd[t,i]

@wp.kernel(enable_backward=False)
def _drive_particles(counter:wp.array(dtype=int),indices:wp.array(dtype=int),
           traj:wp.array2d(dtype=wp.vec3),v:wp.array2d(dtype=wp.vec3),
           q:wp.array(dtype=wp.vec3), qd:wp.array(dtype=wp.vec3)):
    i=wp.tid()
    j=indices[i]
    t=counter[0]
    q[j]=traj[t,i]
    qd[j]=v[t,i]

@wp.kernel(enable_backward=False)
def _store_bodies(counter:wp.array(dtype=int), bq:wp.array(dtype=wp.transform),
                  out:wp.array2d(dtype=wp.transform)):
    i=wp.tid()
    out[counter[0],i]=bq[i]

@wp.kernel(enable_backward=False)
def _store_points(counter:wp.array(dtype=int), q:wp.array(dtype=wp.vec3),
                  out:wp.array2d(dtype=wp.vec3)):
    i=wp.tid()
    out[counter[0],i]=q[i]

@wp.kernel(enable_backward=False)
def _rigid_wrenches(counter:wp.array(dtype=int),count:wp.array(dtype=int),
          a:wp.array(dtype=int),b:wp.array(dtype=int),
          wrench:wp.array(dtype=wp.spatial_vector),
          fg:wp.array(dtype=int),out:wp.array2d(dtype=wp.vec3),
          counts:wp.array2d(dtype=int), mags:wp.array2d(dtype=float)):
    i=wp.tid()
    if i==0:
        counts[counter[0],0]=count[0]
    if i<count[0]:
        t=counter[0]
        g0=fg[a[i]]
        g1=fg[b[i]]
        f=wp.spatial_top(wrench[i])
        if g0!=g1:
            if g0>=0:
                wp.atomic_add(out,t,g0,f)
                wp.atomic_add(mags,t,g0,wp.length(f))
            if g1>=0:
                wp.atomic_add(out,t,g1,-f)
                wp.atomic_add(mags,t,g1,wp.length(f))

@wp.kernel(enable_backward=False)
def _soft_wrenches(counter:wp.array(dtype=int),count:wp.array(dtype=int),offset:int,
          shp:wp.array(dtype=int),wrench:wp.array(dtype=wp.spatial_vector),
          fg:wp.array(dtype=int),out:wp.array2d(dtype=wp.vec3),
          counts:wp.array2d(dtype=int),mags:wp.array2d(dtype=float)):
    i=wp.tid()
    if i==0:
        counts[counter[0],1]=count[0]
    if i<count[0]:
        t=counter[0]
        g=fg[shp[i]]
        if g>=0:
            f=wp.spatial_top(wrench[i+offset])
            wp.atomic_add(out,t,g,f)
            wp.atomic_add(mags,t,g,wp.length(f))

def simulate(*,builder,cfg,device,body_drives=None,particle_drives=None,
             force_groups=None,vbd=None,collision=None,use_graph=True,
             custom_drive=None,custom_store=None,extra_data=None,setup_model=None,
             split_forces=False):
    """body_drives/particle_drives are id->trajectory dictionaries with initial sample."""
    begin=time.perf_counter()
    hz=cfg['steps_per_s'];dt=1/hz;steps=round(cfg['duration_s']*hz); size=steps+1
    assert abs(cfg['duration_s']-steps/hz) < 1e-7
    body_drives=body_drives or {}
    particle_drives=particle_drives or {}
    force_groups=force_groups or {}
    group_names=list(force_groups)
    with wp.ScopedDevice(device):
        builder.color(include_bending=True)
        model=builder.finalize(device=device)
        if setup_model:setup_model(model)
        nb,nq,ns=model.body_count,model.particle_count,model.shape_count
        m=np.array(model.body_mass.numpy()) if nb else np.array([])
        flags=model.body_flags.numpy() if nb else []
        assert all(m[k]==0 or flags[k]&nt.BodyFlags.KINEMATIC for k in body_drives)
        if particle_drives: assert np.all(model.particle_mass.numpy()[list(particle_drives)]==0)
        solver_args=dict(iterations=cfg["iterations"])
        solver_args.update(vbd or {})
        cp=None;ct=None;obs=None
        if collision is not None:
            cp=nt.CollisionPipeline(model,**collision)
            ct=cp.contacts()
        sv=SolverVBD(model,**solver_args)
        s0,s1=model.state(),model.state()
        u=model.control()
        counter=wp.zeros(1, dtype=int)
        pc=wp.zeros((size,nq),dtype=wp.vec3) if nq else None
        qc=wp.zeros((size,nb),dtype=wp.transform) if nb else None
        rg=np.full(ns,-1,dtype=np.int32)
        for j,shapes in enumerate(force_groups.values()):
            for k in shapes:
                assert rg[k]==-1 and 0<=k<ns
                rg[k]=j
        residual=wp.zeros(size,dtype=float)
        kinds={SolverBase.ObservableKind.SOLVER_RESIDUAL}
        if force_groups:kinds.add(SolverBase.ObservableKind.CONTACT_F)
        obs=sv.observables(contacts=ct,kinds=kinds)
        if force_groups:
            assert ct is not None
            fw=wp.zeros((size,len(force_groups)),dtype=wp.vec3)
            if split_forces:rfw=wp.zeros_like(fw)
            mw=wp.zeros((size,len(force_groups)),dtype=float)
            cc=wp.zeros((size,2),dtype=int)
            g=wp.array(rg,dtype=int)
        track_lists=hasattr(sv,'body_body_contact_overflow_max') and hasattr(sv,'body_particle_contact_overflow_max')
        if track_lists: overflow=wp.zeros((size,2),dtype=int)
        if body_drives:
            drive_arr=np.stack(list(body_drives.values()),axis=1)
            assert drive_arr.shape==(size,len(body_drives),7)
            ix=wp.array(list(body_drives),dtype=int)
            dv=wp.array(motion_velocity(drive_arr,dt),dtype=wp.spatial_vector)
            dq=wp.array(drive_arr.astype(np.float32),dtype=wp.transform)
        if particle_drives:
            xp=np.stack(list(particle_drives.values()),axis=1)
            assert xp.shape==(size,len(particle_drives),3)
            pix=wp.array(list(particle_drives),dtype=int)
            pv=wp.array(np.diff(xp,axis=0,prepend=xp[:1])/dt,dtype=wp.vec3)
            pq=wp.array(xp,dtype=wp.vec3)
        def record(s):
            if nb: wp.launch(_store_bodies,dim=nb,inputs=[counter,s.body_q,qc])
            if nq: wp.launch(_store_points,dim=nq,inputs=[counter,s.particle_q,pc])
            if custom_store: custom_store(counter,s)
        def step(ia,ib):
            wp.launch(_advance,dim=1,inputs=[counter])
            ia.clear_forces()
            if body_drives:
                wp.launch(_drive,dim=len(body_drives),inputs=[counter,ix,dq,dv,ia.body_q,ia.body_qd])
            if particle_drives:
                wp.launch(_drive_particles,dim=len(particle_drives),inputs=[counter,pix,pq,pv,ia.particle_q,ia.particle_qd])
            if custom_drive: custom_drive(counter,model,ia,u)
            if cp is not None: cp.collide(ia,ct)
            sv.step(ia,ib,u,ct,dt,observables=obs)
            wp.launch(_residual,dim=obs.solver_residual.shape[0],inputs=[counter,obs.solver_residual,residual])
            record(ib)
            if track_lists:
                wp.launch(_track_lists,dim=1,inputs=[counter,sv.body_body_contact_overflow_max,sv.body_particle_contact_overflow_max,overflow])
            if force_groups:
                if ct.rigid_contact_max:
                    wp.launch(_rigid_wrenches,dim=ct.rigid_contact_max,inputs=[counter,ct.rigid_contact_count,
                       ct.rigid_contact_shape0,ct.rigid_contact_shape1,obs.contact_f,g,fw,cc,mw])
                if split_forces:
                    wp.launch(_save_forces,dim=len(force_groups),inputs=[counter,fw,rfw])
                if ct.soft_contact_max:
                    wp.launch(_soft_wrenches,dim=ct.soft_contact_max,inputs=[counter,ct.soft_contact_count,
                        ct.rigid_contact_max,ct.soft_contact_shape,obs.contact_f,g,fw,cc,mw])
        record(s0)
        step(s0,s1)
        step(s1,s0)
        graph=None
        if wp.get_device().is_cuda and use_graph and steps>=4:
            with wp.ScopedCapture() as cap:
                step(s0,s1);step(s1,s0)
            graph=cap.graph
        wp.synchronize_device()
        tic=time.perf_counter()
        for _ in range((steps-2)//2):
            if graph is not None:wp.capture_launch(graph)
            else:
                step(s0,s1);step(s1,s0)
        if steps%2:step(s0,s1)
        wp.synchronize_device()
        end=time.perf_counter()
        assert counter.numpy()[0]==steps
        result={'time_s':np.arange(size)/hz,'residual_J':residual.numpy()}
        if nb:result['body_q']=qc.numpy()
        if nq:result['particle_q']=pc.numpy()
        if track_lists:result['body_list_overflow']=overflow.numpy()
        if force_groups:
            if split_forces:result['rigid_force_N']=rfw.numpy()
            result.update(force_N=fw.numpy(),force_mags_N=mw.numpy(),contact_counts=cc.numpy(),
                capacities=np.array([ct.rigid_contact_max,ct.soft_contact_max],int))
        if extra_data: result.update(extra_data())
        stats=dict(steps=steps,dt_s=dt,iterations=cfg['iterations'],warm_steps=2,graph=graph is not None,
            build_and_warm_s=tic-begin,loop_s=end-tic,loop_steps_per_s=(steps-2)/max(1e-10,end-tic),
            particles=nq,bodies=nb,shapes=ns,body_drive_ids=list(map(int,body_drives)),
            particle_drive_ids=list(map(int,particle_drives)),force_groups=group_names,
            cp_args=collision,vbd_args=solver_args,nominal_precision="fp32",
            force_clock="t_i, VBD CONTACT_F on side 0, step-end law, pre-step candidates. Row 0 is padding (no integration).")
        return result,stats

@wp.kernel(enable_backward=False)
def _save_forces(counter:wp.array(dtype=int),source:wp.array2d(dtype=wp.vec3),
                  target:wp.array2d(dtype=wp.vec3)):
    j=wp.tid()
    target[counter[0],j]=source[counter[0],j]
