"""Whole-line dynamic cable, CAD flaps and prescribed press head."""
import itertools,json
import numpy as np
from scipy.spatial import ConvexHull
import warp as wp
import newton as nt
from .engine import HERE,T,simulate,wxyz
from .rods import clamp,make_rod
from .soft import read_input,timeline
@wp.kernel(enable_backward=False)
def _cancel_gravity(ids:wp.array(dtype=int),m:wp.array(dtype=float),f:wp.array(dtype=wp.spatial_vector)):
    j=ids[wp.tid()]
    f[j]=wp.spatial_vector(0.,0.,9.81*m[j],0.,0.,0.)
def convex(v):
    hull=ConvexHull(v);ids=hull.simplices.copy()
    a,b,c=np.moveaxis(v[ids],1,0)
    rev=np.einsum('ij,ij->i',np.cross(b-a,c-a),hull.equations[:,:3])<0
    ids[rev]=ids[rev,::-1]
    return nt.Mesh(vertices=v.astype(np.float32),indices=ids.ravel().astype(np.int32),compute_inertia=False)
def tcp_z(t):
    def smooth(x):
        y=np.clip(x,0.,1.)
        return y*y*(3.-2.*y)
    return .0095+.0128*(1-np.clip(t/.105,0.,1.))**2-.0073*smooth((t-.15)/.31)+.103*smooth((t-1.50)/.72)
def run(case,c,device='cuda:0',**opt):
    p=read_input('05');spec=json.loads((HERE/'inputs/05.json').read_text())
    t=timeline(c)
    b=nt.ModelBuilder(gravity=(0.,0.,-9.81))
    cfg=b.ShapeConfig(ke=c['ke_N_m'],kd=0.,mu=c['mu'],gap=c['gap_m'],margin=0.)
    ids,_=make_rod(b,p['rest'],c,cfg)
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
        custom_drive=comp,**opt)
    result.update(rest=p['rest'],window=p['window'],rod_ids=np.asarray(ids),hinge_ids=np.asarray(bodies),
        pivots=np.array(pivots),lips=p['lips'],tool_id=np.asarray(tool))
    return result,stats
