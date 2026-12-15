"""Independent physical-space diagnostics for shell and tet cases."""
import numpy as np
from scipy.spatial.transform import Rotation
def norm(p):return np.sqrt((p*p).sum(-1))
def boxgap(x,h):
    d=abs(x)-h
    return norm(np.maximum(d,0))+np.minimum(d.max(axis=-1),0.)
def sample_indices(faces):
    return np.unique(np.sort(faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
def samples(x,faces,edges):
    return np.concatenate((x,x[:,faces].mean(axis=2),x[:,edges].mean(axis=2)),axis=1)
def det3(x,tet):
    a=x[...,tet[:,1],:]-x[...,tet[:,0],:]
    b=x[...,tet[:,2],:]-x[...,tet[:,0],:]
    c=x[...,tet[:,3],:]-x[...,tet[:,0],:]
    return np.sum(a*np.cross(b,c),axis=-1)
def tets(d,c):
    x=d['particle_q'];tet=d['tets'];ref=det3(d['rest'].astype(float),tet)
    mass=np.bincount(tet.ravel(),weights=np.repeat(np.abs(ref)*(c['rho_kg_m3']/24),4),minlength=x.shape[1])
    Jmin=[];vol=[]
    for i in range(0,len(x),24):
        v=det3(x[i:i+24].astype(float),tet)
        Jmin.extend((v/ref).min(axis=1))
        vol.extend(v.sum(axis=1)/ref.sum())
    return mass,np.asarray(Jmin),np.asarray(vol)
def balance(d,c,mass,hold):
    """Vertical force on the object = -sum(force on all fixtures)."""
    t=d['time_s'];mg=mass.sum()*9.81
    com=np.einsum('tij,i->tj',d['particle_q'],mass)/mass.sum()
    momentum=np.diff(com,axis=0,prepend=com[:1])*(mass.sum()*c['steps_per_s'])
    support=-d['force_N'].astype(float).sum(axis=1)
    net=support.copy()
    net[:,2]-=mg
    net[0]=0
    intervals=np.where(hold)[0]
    i,j=intervals[0],intervals[-1]
    mean_force=support[i+1:j+1].mean(axis=0)
    err=(momentum[j]-momentum[i])/(t[j]-t[i])-net[i+1:j+1].mean(axis=0)
    total=momentum[-1]-net.sum(axis=0)/c['steps_per_s']
    # Max-capacity is a conservative rejection even if the last slot was just filled.
    cap=d['capacities']; counts=d['contact_counts']
    hit=np.any((counts>=cap[None,:]) & (cap[None,:]>0))
    return (dict(height_com_m=com[:,2],support_z_N=support[:,2],
                 soft_contacts=counts[:,1],momentum_z_kg_m_s=momentum[:,2]),
            dict(mass_kg=mass.sum(),weight_N=mg,mean_hold_support_N=mean_force,
              hold_force_error_over_weight=norm(err)/mg,integrated_force_defect_Ns=total,
              peak_contacts=counts.max(axis=0),capacity_hit=int(hit)))
def signed_profile(r,z,profile):
    """Signed distance to closed physical meridian polygon, axis itself excluded."""
    inside=np.zeros(r.shape,dtype=bool)
    d2=np.full(r.shape,np.inf)
    for (a,b),(c,d) in zip(profile,np.roll(profile,-1,axis=0)):
        if a==0 and c==0:continue
        dx=c-a;dy=d-b
        if dx*dx+dy*dy==0:continue
        u=np.clip(((r-a)*dx+(z-b)*dy)/(dx*dx+dy*dy),0.,1.)
        d2=np.minimum(d2,(r-a-u*dx)**2+(z-b-u*dy)**2)
        if dy!=0:inside^=((b>z)!=(d>z))&(r<a+(z-b)*dx/dy)
    return np.where(inside,-1.,1.)*np.sqrt(d2)
def localvec(points,b):
    n=len(b)
    rot=Rotation.from_quat(b[:,3:]).as_matrix()
    return np.einsum('tvj,tjk->tvk',points-b[:,None,:3],rot)
def solid_signals(d,c,hold):
    mass,J,vol=tets(d,c)
    v,s=balance(d,c,mass,hold)
    v.update(time_s=d['time_s'],J_min=J,volume_ratio=vol)
    s.update(J_min=J.min(),peak_volume_change=max(abs(vol-1)),J_min_s=d['time_s'][np.argmin(J)])
    return v,s
