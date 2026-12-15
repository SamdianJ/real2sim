"""Prototype surface-integrated contact for the R25 coupon. Separate from the release.
Closed, rigid, unit-scale mesh pairs with no shape offset only. All length units SI except
closest-point queries in mesh-local millimetres. Both directions pay half the area integral.
The solver still advances all 28 bodies in SolverVBD and reports its final contact forces.
"""
import numpy as np
import warp as wp
import newton as nt
from newton.solvers import SolverVBD
@wp.kernel(enable_backward=False)
def _rows(count:wp.array(dtype=int),weight:wp.array(dtype=float),stiff:wp.array(dtype=float)):
    i=wp.tid()
    if i<count[0]:
        stiff[i]=weight[i]
class AreaSolver(SolverVBD):
    """Replace the cached normal stiffness of each active row before VBD's conditioning pass.
    This one private call site is version-bound. It has no effect outside this adapter.
    """
    def _refresh_rigid_contact_state(self,contacts,refresh,*,restore_history=False):
        super()._refresh_rigid_contact_state(contacts,refresh,restore_history=restore_history)
        if refresh and contacts is not None and contacts.rigid_contact_max:
            wp.launch(_rows,dim=contacts.rigid_contact_max,
                inputs=[contacts.rigid_contact_count,self.area_ke,self.body_body_contact_material_ke],device=self.model.device)
@wp.func
def _gate(a:float,w:float):
    if a<=0.:
        return 1.
    if a>=w:
        return 0.
    u=a/w
    # Quintic, C2 falloff from parallel tangents toward the back of the target.
    z=1.-u
    return z*z*z*(1.+3.*u+6.*u*u)
@wp.kernel(enable_backward=False)
def _detect(bq:wp.array(dtype=wp.transform),bodies:wp.array(dtype=int),types:wp.array(dtype=int),
            meshids:wp.array(dtype=wp.uint64),box_lo:wp.array(dtype=wp.vec3),box_hi:wp.array(dtype=wp.vec3),
            rows:wp.array(dtype=wp.vec3i),points:wp.array(dtype=wp.vec3),normals:wp.array(dtype=wp.vec3),areas:wp.array(dtype=float),
            k_vol:float,margin:float,query:float,gate_width:float,
            count:wp.array(dtype=int),s0:wp.array(dtype=int),s1:wp.array(dtype=int),p0:wp.array(dtype=wp.vec3),p1:wp.array(dtype=wp.vec3),
            friction0:wp.array(dtype=wp.vec3),friction1:wp.array(dtype=wp.vec3),normal:wp.array(dtype=wp.vec3),
            m0:wp.array(dtype=float),m1:wp.array(dtype=float),ke:wp.array(dtype=float),distance:wp.array(dtype=float)):
    i=wp.tid()
    row=rows[i]
    a=row[0]
    b=row[1]
    idx=row[2]
    ta=bq[bodies[a]]
    tb=bq[bodies[b]]
    p=points[idx]
    pb=wp.transform_point(wp.transform_inverse(tb),wp.transform_point(ta,p))
    typ=types[b]
    r=wp.max(pb-box_hi[typ],box_lo[typ]-pb)
    if wp.max(r[0],wp.max(r[1],r[2]))>query:
        return
    mesh=meshids[typ]
    # A query over the target AABB must include its interior. A large maximum
    # avoids discarding samples that are already deeper than the surface band.
    xyz=pb*1000.
    res=wp.mesh_query_point_sign_normal(mesh,xyz,50.)
    if not res.result:
        return
    nearest=wp.mesh_eval_position(mesh,res.face,res.u,res.v)
    delta=xyz-nearest
    radius_mm=wp.length(delta)
    signed=radius_mm*res.sign*.001
    if signed>query:
        return
    outward=wp.mesh_eval_face_normal(mesh,res.face)
    if radius_mm>.000002:
        outward=(res.sign/radius_mm)*delta
    # Contact normals in Contacts are world A -> B. The force on A points the other way.
    v=wp.transform_vector(tb,outward)
    arm=wp.transform_vector(ta,normals[idx])
    mask=_gate(wp.dot(arm,v),gate_width)
    if mask<.00001:
        return
    k=.5*k_vol*areas[idx]*mask
    if k<.000001:
        return
    j=wp.atomic_add(count,0,1)
    if j>=s0.shape[0]:
        return
    s0[j]=a
    s1[j]=b
    p0[j]=p
    p1[j]=nearest*.001
    normal[j]=-v
    friction0[j]=-margin*wp.transform_vector(wp.transform_inverse(ta),v)
    friction1[j]=margin*outward
    m0[j]=margin
    m1[j]=margin
    ke[j]=k
    distance[j]=signed
@wp.kernel(enable_backward=False)
def _pair_details(counter:wp.array(dtype=int),count:wp.array(dtype=int),a:wp.array(dtype=int),b:wp.array(dtype=int),
            body:wp.array(dtype=int),force:wp.array(dtype=wp.spatial_vector),stiff:wp.array(dtype=float),ke:wp.array(dtype=float),
            dist:wp.array(dtype=float),log:wp.array2d(dtype=float),drive:wp.array2d(dtype=wp.vec3),
            margins:wp.array2d(dtype=float),bad:wp.array(dtype=int)):
    j=wp.tid()
    t=counter[0]
    if j>=count[0]:
        return
    ia=body[a[j]]
    ib=body[b[j]]
    if stiff[j]!=ke[j]:
        wp.atomic_add(bad,t,1)
    # Vector on each tooth due to the slider. Remainder is tooth-to-tooth.
    f=wp.spatial_top(force[j])
    channel=int(2)
    if ia==0 or ib==0:
        tooth=wp.max(ia,ib)
        ff=wp.where(ia==0,-f,f)
        slider=wp.where(ia==0,a[j],b[j])
        wp.atomic_add(drive,t,tooth,ff)
        wp.atomic_add(drive,t,0,-ff)
        if wp.min(a[j],b[j])<2:
            channel=0
        elif slider==4:
            channel=3
        else:
            channel=1
    wp.atomic_add(log,t,channel,wp.length(f))
    wp.atomic_max(margins,t,channel,-dist[j])
def subdivide(tri):
    a,b,c=tri.transpose(1,0,2)
    u,v,w=(a+b)/2,(b+c)/2,(c+a)/2
    return np.concatenate([np.stack(t,axis=1) for t in [(a,u,w),(u,b,v),(w,v,c),(u,v,w)]])
def quadrature(vertices,faces,level=0):
    tri=np.asarray(vertices,dtype=float)[faces]
    for _ in range(level):tri=subdivide(tri)
    area=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    ar=np.linalg.norm(area,axis=1)*.5
    if np.any(ar<=0):raise ValueError('non-positive face area')
    u=area/(2*ar[:,None])
    pts=np.einsum('ij,fjk->fik',np.eye(3)*.5+1./6,tri).reshape(-1,3)
    return pts,np.repeat(u,3,axis=0),np.repeat(ar/3,3)
class SurfacePipeline:
    def __init__(self,model,p,c,types):
        # The geometry array contains eight shared solids. Shape type 0 is the profiled tooth.
        self.model=model;self.cfg=c;device=model.device
        self.types=types
        assert model.shape_count==len(types)
        xf=model.shape_transform.numpy()
        assert np.allclose(xf[:,:6],0) and np.allclose(xf[:,6],1.)
        ids=[];meshes=[];mins=[];maxs=[];blocks=[];starts=[]
        def arr(x,dtype):return wp.array(x,dtype=dtype,device=device)
        for k in range(8):
            v=p[f'v{k}'].astype(float);f=p[f'f{k}'].astype(np.int32)
            m=wp.Mesh(points=arr(v*1000,wp.vec3),indices=arr(f.reshape(-1),int))
            meshes.append(m);ids.append(m.id);mins.append(v.min(0));maxs.append(v.max(0))
            lev=c['tooth_subdiv'] if k<=1 else c['tool_subdiv']
            starts.append(sum(len(block[0]) for block in blocks))
            blocks.append(quadrature(v,f,lev))
        self.meshes=meshes
        samples=[np.concatenate([part[i] for part in blocks]) for i in range(3)]
        pairs=model.shape_contact_pairs.numpy()
        rows=[]
        for i,j in pairs:
            for a,b in [(i,j),(j,i)]:
                ia=types[a]
                n=len(blocks[ia][0])
                rows.append(np.column_stack([np.full(n,a),np.full(n,b),np.arange(starts[ia],starts[ia]+n)]))
        dirs=np.vstack(rows).astype(np.int32)
        self.candidates=len(dirs);self.pairs=len(pairs)
        self.args=[model.shape_body,arr(types,int),arr(ids,wp.uint64),arr(mins,wp.vec3),arr(maxs,wp.vec3),
              arr(dirs,wp.vec3i),arr(samples[0],wp.vec3),arr(samples[1],wp.vec3),arr(samples[2],float),
              float(c['area_k_N_m3']),float(c['margin_m']),float(c['gap_m']+2*c['margin_m']),float(c['gate'])]
        cap=c['capacity']
        self.ke=wp.zeros(cap,dtype=float,device=device)
        self.dist=wp.zeros_like(self.ke)
        self.ct=nt.Contacts(rigid_contact_max=cap,soft_contact_max=0,device=device)
        self.length=int(round(c['duration_s']*c['steps_per_s']))+1
        self.pair=wp.zeros((self.length,4),dtype=float,device=device)
        self.margins=wp.zeros_like(self.pair)
        self.tool=wp.zeros((self.length,model.body_count),dtype=wp.vec3,device=device)
        self.bad=wp.zeros(self.length,dtype=int,device=device)
    def collide(self,s):
        ct=self.ct
        ct.clear()
        wp.launch(_detect,dim=self.candidates,inputs=[s.body_q,*self.args,ct.rigid_contact_count,
            ct.rigid_contact_shape0,ct.rigid_contact_shape1,ct.rigid_contact_point0,ct.rigid_contact_point1,
            ct.rigid_contact_offset0,ct.rigid_contact_offset1,ct.rigid_contact_normal,ct.rigid_contact_margin0,
            ct.rigid_contact_margin1,self.ke,self.dist],device=self.model.device)
    def observe(self,ctr,obs,solver):
        ct=self.ct
        wp.launch(_pair_details,dim=ct.rigid_contact_max,inputs=[ctr,ct.rigid_contact_count,ct.rigid_contact_shape0,
            ct.rigid_contact_shape1,self.model.shape_body,obs.contact_f,solver.body_body_contact_material_ke,self.ke,
            self.dist,self.pair,self.tool,self.margins,self.bad],device=self.model.device)
    def export(self):
        return dict(pair_l1_N=self.pair.numpy(),slider_on_tooth_N=self.tool.numpy(),depth_before_m=self.margins.numpy(),
                    area_override_failures=self.bad.numpy())
