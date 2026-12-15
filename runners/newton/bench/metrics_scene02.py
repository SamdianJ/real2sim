"""Radial dents and exact closest-point sphere/triangle gaps, in the bottle frame."""
import numpy as np
from .metrics_soft import norm
def dot(a,b):return np.sum(a*b,axis=-1)
def at_tip(x,tip,rest,faces,radius):
    # Batch all frames, but discard faces with z outside a conservative band based on actual coordinates.
    xyz=x[:,faces]
    area=np.cross(xyz[:,:,1]-xyz[:,:,0],xyz[:,:,2]-xyz[:,:,0])
    ref=rest[faces]
    rel=norm(area)/norm(np.cross(ref[:,1]-ref[:,0],ref[:,2]-ref[:,0]))
    oriented=dot(area[:,:,:2],xyz.mean(axis=2)[:,:,:2])
    overlaps=[];hits=[]
    for j in range(tip.shape[1]):
        c=tip[:,j:j+1]
        mask=np.any(((xyz[:,:,:,2].max(axis=2)>=c[:,:,2]-radius*1.3)&(xyz[:,:,:,2].min(axis=2)<=c[:,:,2]+radius*1.3)),axis=0)
        pts=xyz[:,mask];N=area[:,mask]
        a=pts[:,:,0];e=pts[:,:,1]-a;f=pts[:,:,2]-a
        D=np.maximum(dot(N,N),1.e-24)
        def inside(s):
            u=dot(np.cross(s,e),-N)/D
            v=dot(np.cross(s,f),N)/D
            return (u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
        # radial ray from axis, orthogonal projection onto face, closest point on each edge
        axis=c*np.array([0.,0.,1.])
        dr=(c-axis)/norm(c-axis)[:,:,None]
        den=dot(dr,N)
        distance=dot(a-axis,N)/np.where(abs(den)>1.e-16,den,1.)
        valid=(distance>0)&(abs(den)>1.e-16)&inside(axis+distance[:,:,None]*dr-a)
        hits.append(np.where(valid,distance,-1.).max(axis=1))
        dsq=np.where(inside(c-a),dot(c-a,N)**2/D,np.inf)
        for k in range(3):
            diff=c-pts[:,:,k];edge=pts[:,:,(k+1)%3]-pts[:,:,k]
            s=np.clip(dot(diff,edge)/np.maximum(dot(edge,edge),1.e-24),0.,1.)
            delta=diff-s[:,:,None]*edge
            dsq=np.minimum(dsq,dot(delta,delta))
        overlaps.append(np.maximum(0.,radius-np.sqrt(dsq.min(axis=1))))
    return np.array(hits).T,np.array(overlaps).T,rel.min(axis=1),rel.max(axis=1),oriented.min(axis=1)
def summarize(case,d,c):
    x=d['particle_q'];t=d['time_s'];tips=d['body_q'][:,:,:3].astype(float);ref=d['rest'].astype(float)
    faces=d['faces']
    rows=[]
    for i in range(0,len(t),64):
        xs=x[i:i+64].astype(float);r=c['thick_m']*.5+.012
        a=at_tip(xs,tips[i:i+64],ref,faces,r)
        b=at_tip(np.broadcast_to(ref,xs.shape),tips[i:i+64],ref,faces,r)[0]
        if np.any(a[0]<0) or np.any(b<0):raise ValueError('radial query missed the bottle')
        rows.append((b-a[0],*a[1:]))
    dent,over,ar,am,orient=[np.concatenate(row) for row in zip(*rows)]
    gentle=(t>=1.2)&(t<1.4);firm=(t>=2.1)&(t<2.9);eased=(t>=3.66)&(t<4.4)
    load=norm(d['force_N'])
    med=lambda a,m:np.median(a[m],axis=0)
    dif=med(dent,firm)-med(dent,gentle)
    cap=d['capacities'];counts=d['contact_counts']
    fixed=d['fixed'].astype(bool)
    v=dict(time_s=t,area_min=ar,area_max=am,min_outward=orient,overlap_m=over.max(axis=1),soft_contacts=counts[:,1])
    for j in range(4):
        v[f'dent{j}_m']=dent[:,j];v[f'pad{j}_N']=load[:,j]
    s=dict(fixed_err_m=abs(x[:,fixed]-ref[fixed]).max(),tip_margin_m=min(np.min(tips[:,:,2]),.086-np.max(tips[:,:,2])),
        min_firm_N=load[firm].min(),min_added_dent_m=dif.min(),recovery_vs_gentle_m=abs(med(dent,eased)-med(dent,gentle)).max(),
        released_N=load[t>=5.05].max(),release_rest_err_m=norm(x[-1]-ref).max(),
        area_ratio_min=ar.min(),area_ratio_max=am.max(),orientation_min=orient.min(),max_overlap_m=over.max(),
        max_step_m=norm(np.diff(x,axis=0)).max(),capacity_hit=int(np.any((counts>=cap)&(cap>0))),
        list_overflow=int(d['body_list_overflow'].max()),gentle_dent_m=med(dent,gentle),
        firm_dent_m=med(dent,firm),eased_dent_m=med(dent,eased),firm_N=med(load,firm),gentle_N=med(load,gentle),
        added_dent_m=dif,peak_N=load.max(axis=0),peak_load_time_s=t[load.argmax(axis=0)],
        peak_contacts=counts.max(axis=0),max_overlap_pad_m=over.max(axis=0),effective_shell_mass_kg=d['masses'].sum())
    return v,s
