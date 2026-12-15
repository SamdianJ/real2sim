"""Explicit initial cable placement. Uses 05's unchanged cable/clip mechanics and control."""
import itertools,json
import numpy as np
from scipy.spatial.transform import Rotation
import warp as wp
import newton as nt
from .engine import HERE,T,simulate,wxyz
from .rods import clamp,make_rod
from .soft import read_input,timeline
from .scene05 import convex,tcp_z,_cancel_gravity
def run(case,c,device='cuda:0',**opt):
    p=read_input('05');spec=json.loads((HERE/'inputs/05.json').read_text())
    t=timeline(c)
    b=nt.ModelBuilder(gravity=(0.,0.,-9.81))
    cfg=b.ShapeConfig(ke=c['ke_N_m'],kd=0.,mu=c['mu'],gap=c['gap_m'],margin=0.)
    placed=read_input('05p')['placed'] if c['place'] else p['rest']
    undeformed=placed if c['reform'] else p['rest']
    ids,_=make_rod(b,undeformed,c,cfg)
    record={}
    def set_initial_state(m):
        # In SolverVBD the ROD bend/twist rest cache is initialized from JOINT_REST_Q.
        # Preserve the material reference, changing only the initial placement of long remote spans.
        original=m.body_q.numpy().copy()
        ref=m.joint_rest_q.numpy().copy()
        moved=original.copy()
        if c['place'] and not c['reform']:
            u=np.diff(undeformed,axis=0);v=np.diff(placed,axis=0)
            if not np.allclose(np.linalg.norm(u,axis=1),np.linalg.norm(v,axis=1),rtol=1.e-8):raise ValueError('length drift')
            u/=np.linalg.norm(u,axis=1)[:,None];v/=np.linalg.norm(v,axis=1)[:,None]
            k=np.flatnonzero(np.linalg.norm(u-v,axis=1)>1.e-12)
            bidx=np.asarray(ids)[k]
            rot=Rotation.from_quat(np.c_[np.cross(u[k],v[k]),1.+np.sum(u[k]*v[k],axis=1)])
            moved[bidx,:3]=.5*(placed[k]+placed[k+1])
            moved[bidx,3:]=(rot*Rotation.from_quat(original[bidx,3:])).as_quat()
            m.body_q.assign(moved)
        if not np.array_equal(ref,m.joint_rest_q.numpy()):raise ValueError('material rest curve changed')
        record.update(reference_body=original,reference_joint_q=ref,placed=placed,undeformed=undeformed)

    for i in (ids[0],ids[-1]):clamp(b,i)
    first_fixture=b.shape_count
    cfg.density=0.
    fg={'flap0':[],'flap1':[],'gatebase':[],'guide':[],'plate':[],'press':[]}
    pivots=[];bodies=[]
    for row in spec['flaps']:
        j=row['body'];pivot=np.asarray(row['pivot']);mass=row['mass']
        points=np.vstack([p[o['key']] for o in spec['pieces'] if o['body']==j])
        lo,hi=points.min(axis=0),points.max(axis=0)
        com=.5*(lo+hi)
        inertia=(np.sum((hi-lo)**2)-(hi-lo)**2)*mass/12.
        I=float(inertia[0]+mass*np.sum(com[1:]**2))
        body=b.add_link(xform=T(pivot),mass=mass,com=wp.vec3(*com),inertia=wp.diag(wp.vec3(*inertia)),label=row['label'])
        joint=b.add_joint_revolute(-1,body,axis=nt.Axis.X,parent_xform=T(pivot),
            target_ke=row['ke']*I*c['spring'],target_kd=row['kd']*I,
            actuator_mode=nt.JointTargetMode.POSITION_VELOCITY,
            limit_lower=float(np.deg2rad(row['lo'])),limit_upper=float(np.deg2rad(row['hi'])),
            limit_ke=c['limit_ke_Nm'],limit_kd=.00005,damping=0.,armature=0.,friction=0.)
        b.add_articulation([joint])
        bodies.append(body);pivots.append(pivot)
    for o in spec['pieces']:
        j=o['body']
        tag=f'flap{j}' if j>=0 else ('gatebase' if o['holder']=='CableHolder001_01' else 'guide')
        idx=b.add_shape_convex_hull(bodies[j] if j>=0 else -1,mesh=convex(p[o['key']]),cfg=cfg)
        fg[tag].append(idx)
    fg['plate']=[b.add_shape_box(-1,xform=T((.068,.04675,-.0177)),hx=.1905,hy=.1905,hz=.005,cfg=cfg)]
    press=wxyz(len(t))
    press[:,2]=tcp_z(t if c['press'] else np.zeros_like(t))
    tool=b.add_body(xform=T(press[0,:3]),is_kinematic=True,label='fork')
    if c['contact']:
        for dx in [-.012,.012]:
            fg['press'].append(b.add_shape_box(tool,xform=T((dx,0,.009)),hx=.0035,hy=.0055,hz=.009,cfg=cfg))
    b.shape_collision_filter_pairs.extend(itertools.combinations(range(first_fixture),2))
    b.shape_collision_filter_pairs.extend(itertools.combinations(range(first_fixture,b.shape_count),2))
    hinge_ids=wp.array(bodies,dtype=int,device=device)
    def comp(counter,m,s,u):
        wp.launch(_cancel_gravity,dim=len(bodies),inputs=[hinge_ids,m.body_mass,s.body_f])
    result,stats=simulate(builder=b,cfg=c,device=device,body_drives={tool:press},force_groups=fg,
        collision=dict(rigid_contact_max=c['capacity'],broad_phase='explicit'),
        vbd=dict(rigid_joint_linear_ke=c['joint_ke_N_m'],rigid_joint_angular_ke=c['joint_ka_Nm']),
        custom_drive=comp,setup_model=set_initial_state,**opt)
    result.update(rest=p['rest'],window=p['window'],rod_ids=np.asarray(ids),hinge_ids=np.asarray(bodies),
        pivots=np.array(pivots),lips=p['lips'],tool_id=np.asarray(tool))
    result.update(**record)
    stats['initial_placement_only']=True
    return result,stats
