"""Iteration-level ledger, distinguished from fluid balance and final-receipt mismatch."""
import numpy as np
from .metrics_scene02c import summarize as base
def summarize(case,d,c):
    v,s=base(case,d,c)
    r=d['pass_receipt_N'].astype(float);h=d['pass_reaction_N'].astype(float)
    if r.shape!=h.shape or r.shape[1]!=c['proxy_iterations'] or r.shape[2]!=len(d['rest']):raise ValueError('incomplete per-pass ledger')
    if not np.array_equal(r[:,-1],d['applied_N']) or not np.array_equal(h[:,-1],d['harvest_N']):raise ValueError('last pass differs')
    n=r.shape[2];A=r[1:].reshape(-1,n,3);H=h[1:].reshape(-1,n,3)
    w=float(c['relaxation']);g=s['fluid_weight_N']
    expected=(1.-w)*A+(w*H if c['feedback'] else 0.)
    transition=np.linalg.norm(A-np.concatenate([np.zeros_like(A[:1]),expected[:-1]]),axis=2).sum(1)/g
    defect=np.linalg.norm(r-h,axis=3).sum(axis=2)/g
    net=np.linalg.norm((r-h).sum(axis=2),axis=2)/g
    late=v['time_s']>=.32
    x=d['particle_q'][:,:n].astype(float)
    dx=np.diff(x,axis=0,prepend=x[:1])
    work=((r[:,-1]-h[:,-1])*dx).sum(axis=(1,2))
    s.update(pass_transfer_defect=float(transition.mean()),pass_transfer_worst=float(transition.max()),
         late_interface_imbalance=float(defect[late,-1].mean()),late_net_imbalance=float(net[late,-1].mean()),
         late_per_pass=defect[late].mean(axis=0),all_per_pass=defect[1:].mean(axis=0),
         abs_work_mismatch_J=float(abs(work).sum()),work_balance_J=float(work.sum()))
    v.update(interface_imbalance=defect[:,-1],net_imbalance=net[:,-1],work_mismatch_J=work)
    for i in range(r.shape[1]):v['iteration_'+str(i+1)+'_defect']=defect[:,i]
    return v,s
