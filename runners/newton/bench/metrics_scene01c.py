"""Independent geometric screen on every hard pair at time zero. Lengths in mm for booleans."""
import numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation
from .metrics_scene01b import summarize as original
def hard_gaps(p,initial,typ=0):
    import manifold3d as md
    pieces=[typ,3,4,5,6,7]
    mesh={i:md.Manifold(md.Mesh64(np.ascontiguousarray(1e3*p['v'+str(i)],dtype=np.float64),
                                np.ascontiguousarray(p['f'+str(i)],dtype=np.uint64))) for i in pieces}
    assert all(s.status()==md.Error.NoError and s.volume()>0 for s in mesh.values())
    volumes=mesh[typ].volume()
    rotations=Rotation.from_quat(initial[:,3:]).as_matrix()
    table=[(j,typ) for j in range(1,len(initial))]+[(0,i) for i in pieces[1:]]
    obj=[mesh[i].transform(np.c_[rotations[j],1000*initial[j,:3]]) for j,i in table]
    bbox=np.array([s.bounding_box() for s in obj]);lo=bbox[:,:3];hi=bbox[:,3:]
    i,j=np.triu_indices(len(obj),1);valid=i<len(initial)-1;i=i[valid];j=j[valid]
    keep=np.all(np.maximum(lo[i]-hi[j],lo[j]-hi[i])<.20,axis=1)
    record=[];inter=0
    for a,b in zip(i[keep],j[keep],strict=True):
        gap=obj[a].min_gap(obj[b],.20)
        vol=0.
        if gap<1.e-6:
            part=obj[a]^obj[b]
            if part.status()!=md.Error.NoError:raise ValueError('boolean failed')
            vol=part.volume()
            if vol>1.e-10:inter+=1
        record.append((gap,vol/volumes,table[a][0],table[b][0],table[b][1]))
    return dict(pairs=len(i),evaluated=int(keep.sum()),intersecting=inter,
                min_gap_mm=min(r[0] for r in record),max_fraction=max(r[1] for r in record),
                closest=min(record,key=lambda r:(r[0],-r[1])),maximum=max(record,key=lambda r:r[1]))
def summarize(case,d,c):
    v,m=original(case,d,c)
    with np.load(Path(__file__).resolve().parent/'inputs/01c.npz',allow_pickle=False) as q:
        if not np.array_equal(d['initial'],q['initial']):raise ValueError('initial state replaced')
        init=hard_gaps(q,d['body_q'][0].astype(float),int(c['plain']))
    m.update(initial_hard_pairs=init['pairs'],initial_hard_intersections=init['intersecting'],
             initial_gap_m=init['min_gap_mm']*1.e-3,initial_free_gap_m=init['min_gap_mm']*1.e-3-2*c['margin_m'])
    return v,m
