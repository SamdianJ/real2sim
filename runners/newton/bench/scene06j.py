"""C06 intervention. Compliant pad DOFs, command offsets and gains taken from the original wrist law."""
import numpy as np
import warp as wp
import newton as nt
from .engine import T,simulate,wxyz
from .soft import timeline,read_input,collision_cfg
from .scene06 import trajectory,ramp
@wp.kernel(enable_backward=False)
def _actuate(counter:wp.array(dtype=int),joints:wp.array(dtype=int),ids:wp.array(dtype=int),
         q0:wp.array(dtype=int),qv0:wp.array(dtype=int),u:wp.array(dtype=wp.vec2),mass:wp.array(dtype=float),
         qtar:wp.array(dtype=float),vtar:wp.array(dtype=float),f:wp.array(dtype=wp.spatial_vector)):
    i=wp.tid()
    body=ids[i]
    qtar[q0[joints[i]]]=u[counter[0]][0]
    vtar[qv0[joints[i]]]=u[counter[0]][1]
    f[body]=wp.spatial_vector(0.,0.,9.81*mass[body],0.,0.,0.)
def subdivide(v,f):
    pairs=np.sort(f[:,[[0,1],[1,2],[2,0]]],axis=-1).reshape(-1,2)
    edge,inv=np.unique(pairs,axis=0,return_inverse=True)
    points=np.concatenate([v,v[edge].mean(axis=1)])
    i,j,k=f.T;ij,jk,ki=inv.reshape(-1,3).T+len(v)
    tri=np.r_[np.c_[i,ij,ki],np.c_[ij,j,jk],np.c_[ki,jk,k],np.c_[ij,jk,ki]].astype(np.int32)
    return points,tri
def run(case,c,device='cuda:0',**opt):
    p=read_input('06j');t=timeline(c)
    b=nt.ModelBuilder(gravity=(0,0,-9.81))
    drives={};fg={};signs=[1.,-1.,1.,-1.]
    hp=p['pad_half'];deck=p['deck_half'];sph=p['sphere']
    fg['cap']=[b.add_shape_sphere(-1,xform=T(sph[:3]),radius=float(sph[3]),cfg=collision_cfg(b,c))]
    fg['deck']=[b.add_shape_box(-1,xform=T((0,0,float(p['deck'])-deck[2])),hx=deck[0],hy=deck[1],hz=deck[2],cfg=collision_cfg(b,c))]
    ids=[];joints=[];parents=[]
    q_initial=hp[1]+.5*c['initial_gap_m']
    for side in range(2):
        a=trajectory(p,c,t,2*side);other=trajectory(p,c,t,2*side+1)
        cart=wxyz(len(t));cart[:,:3]=.5*(a[:,:3]+other[:,:3])
        base=b.add_link(xform=T(cart[0,:3]),is_kinematic=True,label=f'cart_{side}')
        drives[base]=cart
        js=[b.add_joint_free(base)]
        for j in [2*side,2*side+1]:
            mass=c['finger_mass_kg']; s=signs[j]
            xyz=cart[0,:3]+[0.,0.,s*q_initial]
            h=np.array([hp[2],hp[0],hp[1]])
            inertia=(np.sum(h*h)-h*h)*mass/3
            idx=b.add_link(xform=T(xyz),mass=mass,inertia=wp.diag(wp.vec3(*inertia)),label=f'pad_{j}')
            joint=b.add_joint_prismatic(base,idx,axis=(0.,0.,s),target_ke=c['kp_N_m'],target_kd=c['kd_Ns_m'],
                  target_q=q_initial,armature=0.,damping=0.,friction=0.,limit_lower=.002,limit_upper=.042,
                  limit_ke=1.e4,limit_kd=10.,actuator_mode=nt.JointTargetMode.POSITION_VELOCITY)
            b.joint_q[b.joint_q_start[joint]]=q_initial
            ids.append(idx);joints.append(joint);parents.append(base);js.append(joint)
            fg['pad'+str(j)]=[b.add_shape_box(idx,hx=h[0],hy=h[1],hz=h[2],cfg=collision_cfg(b,c,c['jaw_mu']))]
        b.add_articulation(js)
    rest=p['rest'];faces=p['faces']
    if c['refine_mesh']:rest,faces=subdivide(rest,faces)
    b.add_cloth_mesh(pos=(0,0,0),rot=wp.quat_identity(),scale=1.,vel=(0.,0.,0.),
        vertices=rest,indices=faces.ravel().tolist(),density=c['density_kg_m2'],
        tri_ke=c['tri_ke_N_m'],tri_ka=c['tri_ka_N_m'],tri_kd=c['tri_kd'],tri_lift=0.,tri_drag=0.,
        edge_ke=c['edge_ke_N'],edge_kd=c['edge_kd'],particle_radius=c['thick_m']*.5)
    assert b.particle_count==len(rest) and min(b.particle_mass)>0
    target=.002+c['grip_m']+(.016-c['grip_m'])*ramp(t,2.4,2.78)
    control=np.c_[target,np.diff(target,prepend=target[0])*c['steps_per_s']*float(c['feedforward'])]
    program=wp.array(control,dtype=wp.vec2,device=device)
    js=wp.array(joints,dtype=int,device=device);bs=wp.array(ids,dtype=int,device=device)
    def actuate(counter,m,s,u):
        wp.launch(_actuate,dim=4,inputs=[counter,js,bs,m.joint_target_q_start,m.joint_qd_start,program,m.body_mass,
                  u.joint_target_q,u.joint_target_qd,s.body_f])
    def setup(m):
        m.soft_contact_mu=1.
        m.soft_contact_ke=float(c['contact_ke_N_m'])
        m.soft_contact_kd=float(c['contact_kd_Ns_m'])
    cp=dict(soft_contact_max=c['capacity'],soft_contact_gap=c['gap_m'],rigid_contact_max=64,
            enable_rigid_soft_full_surface_contact=c['full_surface'])
    vbd=dict(friction_epsilon=c['eps_m_s'],rigid_joint_linear_ke=c['carrier_k'],
          rigid_joint_angular_ke=c['carrier_ka'],rigid_body_particle_contact_buffer_size=4096)
    y,stats=simulate(builder=b,cfg=c,device=device,body_drives=drives,force_groups=fg,setup_model=setup,
            vbd=vbd,custom_drive=actuate,collision=cp,**opt)
    y.update(rest=rest,faces=faces,masses=np.asarray(b.particle_mass),pad_ids=np.asarray(ids),
             parents=np.asarray(parents),control=control,**{k:p[k] for k in ('pad_half','sphere','deck','deck_half')})
    return y,stats
