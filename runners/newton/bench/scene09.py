"""An unconstrained 275-node FFC, dynamic bistable flip-lock and three robot pads.
Only tip centres are prescribed, the angle sensor closes a passive torque law.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
import warp as wp
import newton as nt
from .engine import T,wxyz,simulate
from .soft import timeline,read_input,prescribed
HINGE=np.array([.0063,0.,.00059])
OPEN=.94
@wp.kernel(enable_backward=False)
def _passive(q:wp.array(dtype=wp.transform),lid:int,starts:wp.array(dtype=int),joint:int,
            scale:float,target:wp.array(dtype=float)):
    r=wp.transform_get_rotation(q[lid])
    a=2.*wp.atan2(r[1],r[3])
    x=a-.47
    torque=scale*.007*x*(1.-(x/.492)*(x/.492))
    target[starts[joint]]=a+torque/.0025
def paths(p,c,t):
    y=p['tip'].copy()
    if not c['press']:y[:,2]=p['open_right']
    y=PchipInterpolator(p['t'],y,axis=0)(np.clip(t,p['t'][0],p['t'][-1]))
    if not c['feed']:y[:,:2,0]=p['tip'][0,:2,0]
    # Only the prescribed sphere spacing is changed. No projection of the FFC or lever.
    if c['min_tip_gap_m'] is not None:
        delta=y[:,0]-y[:,1];dist=np.linalg.norm(delta,axis=1)
        shift=.5*np.maximum(.024+c['min_tip_gap_m']-dist,0)
        vec=shift[:,None]*delta/dist[:,None]
        y[:,0]+=vec;y[:,1]-=vec
    y[:,2,2]+=c['right_z_offset_m']
    return y
def run(case,c,device='cuda:0',**opt):
    p=read_input('09')
    t=timeline(c)
    tip=paths(p,c,t)
    b=nt.ModelBuilder(gravity=(0,0,-9.81))
    drives={};fg={}
    def shape(mu):
        return b.ShapeConfig(density=0.,ke=c['contact_ke_N_m'],kd=c['contact_kd_Ns_m'],
            mu=mu**2/.48,gap=c['gap_m'],margin=0.)
    cfg=shape(c['mu'])
    ids=[]
    for j,label in enumerate(('upper','lower','index')):
        q=wxyz(len(t));q[:,:3]=tip[:,j]
        body=prescribed(b,drives,q,label);ids.append(body)
        fg[label]=[b.add_shape_sphere(body,radius=.012,cfg=shape(c['grip_mu']))]
    lid=b.add_link(xform=T(HINGE,Rotation.from_euler('y',OPEN).as_quat()),
        mass=.0012,inertia=wp.diag(wp.vec3(1.2e-7,2.6e-8,1.2e-7)),com=(-.0038,0,0),label='passive_lid')
    joint=b.add_joint_revolute(-1,lid,axis=nt.Axis.Y,parent_xform=T(HINGE),
        target_ke=.0025,target_kd=.00005,armature=0.,damping=0.,friction=0.,
        actuator_mode=nt.JointTargetMode.POSITION_VELOCITY,
        limit_lower=-.045,limit_upper=OPEN+.05,limit_ke=.10,limit_kd=.00010)
    b.add_articulation([joint])
    b.joint_q[b.joint_q_start[joint]]=OPEN
    flap=b.add_shape_box(lid,xform=T((-.004,0,0)),hx=.004,hy=.01415,hz=.00048,cfg=cfg)
    fg['flap']=[flap]
    fg['fixture']=[]
    for pos,h in p['fixed']:
        k=b.add_shape_box(-1,xform=T(pos),hx=h[0],hy=h[1],hz=h[2],cfg=cfg)
        fg['fixture'].append(k)
        b.shape_collision_filter_pairs.append((flap,k))
    rest,faces=p['rest'],p['faces']
    b.add_cloth_mesh(pos=(0.,0.,0.),rot=wp.quat_identity(),scale=1.,vel=(0.,0.,0.),
        vertices=rest,indices=faces.ravel().tolist(),density=c['density_kg_m2'],
        tri_ke=c['tri_ke_N_m'],tri_ka=c['tri_ka_N_m'],tri_kd=c['tri_kd'],tri_lift=0.,tri_drag=0.,
        edge_ke=c['edge_ke_N'],edge_kd=c['edge_kd'],particle_radius=c['thick_m']*.5)
    for i in np.where(rest[faces,0].mean(axis=1)>=-.0505)[0]:
        a,h,*r=b.tri_materials[i]
        b.tri_materials[i]=(a*c['reinforce'],h*c['reinforce'],*r)
    assert len(b.tri_materials)==480 and min(b.particle_mass)>0 and b.particle_count==275
    def setup(m):
        m.soft_contact_mu=.48
        m.soft_contact_ke=float(c['contact_ke_N_m'])
        m.soft_contact_kd=float(c['contact_kd_Ns_m'])
    def drive(counter,m,s,u):
        wp.launch(_passive,dim=1,inputs=[s.body_q,lid,m.joint_target_q_start,joint,float(c['detent']),u.joint_target_q])
    cp=dict(soft_contact_max=c['capacity'],soft_contact_gap=c['gap_m'],rigid_contact_max=256,
        enable_rigid_soft_full_surface_contact=c['full_surface'],broad_phase='explicit')
    vbd=dict(friction_epsilon=c['eps_m_s'],rigid_joint_linear_ke=c['joint_ke_N_m'],
        rigid_joint_angular_ke=c['joint_ka_Nm'],rigid_body_particle_contact_buffer_size=2048)
    result,stats=simulate(builder=b,cfg=c,device=device,body_drives=drives,force_groups=fg,
        vbd=vbd,collision=cp,setup_model=setup,custom_drive=drive,split_forces=True,**opt)
    result.update(rest=rest,faces=faces,masses=np.asarray(b.particle_mass),hinge=HINGE,
        fixed=p['fixed'],tip_ids=np.array(ids),lid_id=np.asarray(lid))
    return result,stats
