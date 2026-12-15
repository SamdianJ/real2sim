"""Peak sampling under an unknown clock phase. Conditional on piecewise-linear recorded signals.

For a candidate threshold, project the closed super-level intervals of |f| onto one
sampling period. The fraction of the period covered is the fraction of phases for
which at least one sample reaches the threshold. Bisection on full coverage gives
the worst-phase sample peak without imposing a uniform distribution of test articles.
"""
import json,sys,csv,io
from pathlib import Path
import numpy as np
from inventory import ROOT,sha,dump
sys.path.insert(0,str(ROOT))
from calibration.mapping import mapping,mapped_trace
OUT=ROOT/'evidence/analysis'
PLAN=[
 ('01','zipper-seated-area/01c-half','raw/pull_N','pull_N','开链切向牵引','N',.17,4.32),
 ('01','zipper-seated-area/01c-half','raw/pull_N','pull_N','关链切向牵引','N',4.65,8.80),
 ('02','screw-stop/02s-k50-8000Hz','thread_Nm','thread_Nm','旋盖反扭矩','N·m',.25,4.21),
 ('02','screw-stop/02s-k50-8000Hz','thread_Nm','thread_Nm','复盖反扭矩','N·m',4.85,8.81),
 ('03','rod-boundary/03b-n144-hz4608','inferred_total_z_N','joint_pair_z_N','往返双端竖力合计','N',.60,5.30),
 ('04','stage3/04-n144-hz4608-i80','load_2_N','load_2_N','中柱载荷','N',0.,7.),
 ('05','clip-rest/05p-half','tool_N','tool_N','压头合力','N',0.,.46),
 ('05','clip-rest/05p-half','angle1_deg','angle1_deg','第一瓣角度','deg',0.,1.50),
 ('06','cloth-drive/06j-half','opposing_min_N','opposing_min_N','最弱夹面反力','N',.15,2.35),
 ('06','cloth-drive/06j-half','all','all','铺放近面率','1',0.,4.25),
 ('07','soft-refine/07-hz5760-i40','push_N','push_N','推套轴力','N',.25,1.35),
 ('08','hose-transfer/08j-nominal','axial_N','axial_N','近夹轴力','N',.32,1.53),
 ('08','hose-transfer/08j-far','axial_N','axial_N','远夹轴力','N',.32,1.53),
 ('09','ffc-fine/09-half','index_lid_N','index_lid_N','压指合力','N',1.09,1.75),
 ('09','ffc-fine/09-half','lid_sheet_z_N','lid_sheet_z_N','合盖时盖条受力','N',1.09,1.75),
 ('09','ffc-fine/09-half','tip_grip_N','tip_grip_N','送料时最弱指力','N',.34,1.01)]
def intervals(t,x,threshold):
    """Superlevel intervals including both signs; a zero crossing cannot be skipped."""
    if threshold<=0:return np.array([[t[0],t[-1]]])
    pieces=[]
    for q in (x,-x):
        above=q>=threshold
        idx=np.flatnonzero(above[:-1]!=above[1:])
        tc=t[idx]+(t[idx+1]-t[idx])*(threshold-q[idx])/(q[idx+1]-q[idx])
        if above[0]:tc=np.r_[t[0],tc]
        if above[-1]:tc=np.r_[tc,t[-1]]
        if len(tc):pieces.append(tc.reshape(-1,2))
    if not pieces:return np.empty((0,2))
    return np.vstack(pieces)
def coverage(t,x,threshold,hz):
    """Return the covered fraction of all sample phases for a finite observation window."""
    a=intervals(t,x,threshold)*hz
    if not len(a):return 0.
    length=a[:,1]-a[:,0]
    if length.max()>=1.:return 1.
    u=a[:,0]%1.
    v=u+length
    b=np.column_stack([u,np.minimum(v,1.)])
    if (v>1.).any():b=np.vstack([b,np.column_stack([np.zeros((v>1.).sum()),v[v>1.]-1])])
    b=b[np.argsort(b[:,0])]
    left=np.maximum(b[:,0],np.r_[0.,np.maximum.accumulate(b[:-1,1])])
    return float(np.clip(np.maximum(b[:,1]-left,0.).sum(),0.,1.))
def envelope(t,x,hz,precision=32):
    t=np.asarray(t,dtype=float);x=np.asarray(x,dtype=float)
    assert np.isfinite(t+x).all() and len(t)>1 and np.all(np.diff(t)>0) and hz>0 and (t[-1]-t[0])*hz>1.
    height=float(abs(x).max())
    if height==0:return dict(peak=0.,worst_peak=0.,worst_loss=0.,phase_90=1.)
    lo,hi=0.,height
    for _ in range(precision):
        mid=.5*(lo+hi)
        if coverage(t,x,mid,hz)>1.-1.e-10:lo=mid
        else:hi=mid
    return dict(peak=height,worst_peak=lo,worst_loss=1.-lo/height,phase_90=coverage(t,x,.9*height,hz))
def load(f):return json.loads(f.read_text(encoding='utf8'))
def extract(r,channel,start,end):
    path=ROOT/r['folder']/'trace.csv'
    assert sha(path)==r['trace_sha']
    field=channel.split('/')[-1]
    d=np.genfromtxt(path,delimiter=',',names=True,usecols=('time_s',field),encoding='utf8')
    t=d['time_s'].astype(float);x=d[field].astype(float)
    origin=path
    if channel.startswith('raw/'):
        run=load(path.parent/'run.json')
        x=mapped_trace(d,run,load(path.parent/'score.json'),field,path.parent)
        out=io.StringIO()
        w=csv.writer(out,lineterminator='\n');w.writerow(['time_s','drive_tangent_N','drive_norm_N'])
        w.writerows(zip(t,x,d[field],strict=True))
        origin=OUT/'01-tangent.csv'
        origin.write_text(out.getvalue(),encoding='utf8',newline='\n')
    assert t[0]<=start+1.e-7 and t[-1]>=end-1.e-7
    assert np.all(np.diff(t)>0.) and abs(np.median(np.diff(t))*r['hz']-1.)<.001
    sel=(t>start+1e-9)&(t<end-1e-9)
    out=np.r_[start,t[sel],end]
    return out,np.interp(out,t,x),origin
def measure(db,plan=PLAN):
    results=[]
    for k,rid,col,channel,title,unit,start,end in plan:
        channels=load(ROOT/f'cases/C{k}/case.json')['channels']
        tag=next(c for c in channels if c['key']==channel)
        r=db[rid]
        assert r['case']=='C'+k and r['version']=='1.9.0'
        nominal=tag['proposed_min_hz']
        assert unit==tag['unit'] and col==mapping(r['probe'],channel)[0],(k,col,channel,unit,tag)
        t,x,source=extract(r,col,start,end)
        assert nominal<=r['hz']
        for factor in (.5,1.,2.,4.):
            hz=nominal*factor
            if hz>r['hz']:continue
            y=envelope(t,x,hz)
            spans=intervals(t,x,.9*y['peak'])
            longest=float((spans[:,1]-spans[:,0]).max())
            # A single interval of one or more periods is sufficient (not necessary).
            if longest*hz>=1.:assert abs(1.-y['phase_90'])<1e-8
            results.append(dict(case='C'+k,trial=rid,label=title,channel=channel,series_column=col,unit=unit,
                 start_s=start,end_s=end,solver_hz=r['hz'],nominal_hz=nominal,sampled_hz=hz,ratio=factor,
                 **y,time_peak_s=float(t[np.argmax(abs(x))]),longest_90_s=longest,sufficient_hz_90=1/longest if longest>0 else None,
                 trace_sha=r['trace_sha'],trace=r['folder']+'/trace.csv',raw_sha=r['raw_sha'],data_path=source.relative_to(ROOT).as_posix(),data_sha=sha(source)))
        q=next(q for q in reversed(results) if q['label']==title and q['ratio']==1.)
        print(k,title,nominal,round(q['peak'],6),'worst drop %.2f%%, phase %.2f%%, width %.3f ms'%(q['worst_loss']*100.,q['phase_90']*100.,1e3*longest))
    return results
def main():
    db={r['id']:r for r in load(OUT/'trials.json')}
    rows=measure(db)
    dest=OUT/'sampling.json'
    dump(dest,dict(description='已算时程上的理想瞬时点采样。分段线性，周期相位未知，取绝对峰值。对阈值的超越时段取模并求并集长度。最坏值由 32 次二分得到。90% 仅作读数设计。未包含传感器滤波、噪声或步间真实峰。',script=sha(__file__),mapped_source=sha(ROOT/'calibration/derived.py'),rows=rows))
    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
    (OUT/'sampling.csv').write_bytes(('\ufeff'+buf.getvalue()).encode('utf8'))
    for k in sorted(set(q['case'] for q in rows)):
        dest=ROOT/'cases'/k/'lab/sampling-audit.csv'
        buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader()
        w.writerows([q for q in rows if q['case']==k])
        dest.write_bytes(('\ufeff'+buf.getvalue()).encode('utf8'))
if __name__=='__main__':main()
