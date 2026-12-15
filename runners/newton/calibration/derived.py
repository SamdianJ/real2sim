"""Derive additional bench signals with explicit sensor frames. The captured run stays immutable."""
from pathlib import Path
import numpy as np
from bench.score import sha
from bench.metrics_rods import material_points
def from_raw(source,run,trace,cache=None):
    """Return all signals computed from a trial. Requires the matching raw archive."""
    if source is None:raise ValueError('该通道需要原始轨迹，不能从合力模或控制量代替')
    path=Path(source)/'raw.npz'
    if cache is not None and 'results' in cache:return cache['results']
    if not path.is_file() or sha(path)!=run['raw_sha256']:raise ValueError('原始轨迹缺失或有改动 '+str(path))
    probe=run['id']
    results={}
    with np.load(path,allow_pickle=False) as d:
        if not np.allclose(d['time_s'],trace['time_s'],rtol=0.,atol=1e-8):raise ValueError('原始时间轴不一致')
        if probe in ('01','01a','01b','01c'):
            from scipy.spatial import cKDTree
            # Input pose at t[k-1], drive applied in the step that ends at t[k].
            guide=d['guide'].astype(float)
            tangent=np.gradient(guide,d['path'].astype(float),axis=0)
            tangent/=np.linalg.norm(tangent,axis=1)[:,None]
            pos=d['body_q'][:,0,:3].astype(float)
            idx=cKDTree(guide).query(pos)[1]
            force=d['drive_N' if probe in ('01b','01c') else 'external_N'][:,0].astype(float)
            if not np.allclose(np.linalg.norm(force,axis=-1),trace['pull_N'],atol=2e-6):raise ValueError('驱动力通道不一致')
            results['pull_N']=np.sum(force*tangent[np.r_[idx[0],idx[:-1]]],axis=1)
        elif probe=='02':
            x=d['body_q'][:,:,:2].astype(float)
            n=np.linalg.norm(x,axis=-1)
            if n.min()<.001:raise ValueError('指垫近轴，径向不确定')
            f=d['force_N'].astype(float)
            if f.shape[1]!=4:raise ValueError('指位数量异常')
            values=np.sum((x/n[:,:,None])*f[:,:,:2],axis=2)
            for j in range(4):
                if not np.allclose(np.linalg.norm(f[:,j],axis=1),trace[f'pad{j}_N'],rtol=3e-6,atol=2e-6):raise ValueError('指垫力不一致')
                results[f'pad_radial_N@{j}']=values[:,j]
        elif probe=='09':
            v=d['force_N'][:,:2,0].astype(float)
            if v.shape!=(len(trace),2) or not np.array_equal(d['tip_ids'][:2],[0,1]):raise ValueError('夹指索引异常')
            results['left_pair_x_N']=v.sum(axis=1)
        elif probe=='04':
            x=material_points(d['body_q'][:,d['rod_ids']],d['rest'])[2]
            results['left_terminal_x_m']=x[:,0,0]
        else:raise ValueError('没有对应的原始通道计算')
    if cache is not None:cache['results']=results
    return results
