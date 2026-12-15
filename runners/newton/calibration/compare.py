"""Reproducible candidate screening on a fit group followed by a frozen, out-of-condition test.
Usage: python -m calibration.compare select|evaluate --plan ... --data ... --out ... [--lock ...]
"""
from pathlib import Path
import argparse,collections,json,math,sys,csv
import numpy as np
from .fit import (digest,strict_file,require,Invalid,ingest,plan_check,metric,source_run)
from .mapping import mapped_trace
from bench.case_io import load_case
from bench.score import ROOT,dump,read,sha
def capture_software():
    return {p.relative_to(ROOT).as_posix():sha(p) for p in [*sorted(Path(__file__).parent.glob('*.py')),
                  ROOT/'bench/score.py',ROOT/'bench/case_io.py',ROOT/'bench/metrics_rods.py']}
def split_summary(trials):
    return dict(trial_ids=sorted({x['trial'] for x in trials}),specimen_ids=sorted({x['specimen'] for x in trials}),
          conditions=sorted({x['condition'] for x in trials}))
def grouped(records):
    # Within-trial equal signal weights. Repeats of a specimen in the same condition averaged
    # before taking an unweighted mean over specimens (time samples never count as trials).
    s=collections.defaultdict(list)
    for r in records:s[(r['specimen'],r['condition'])].append(r['score'])
    x=collections.defaultdict(list)
    for (sid,cond),a in s.items():x[sid].append(np.mean(a))
    return np.asarray([np.mean(x[k]) for k in sorted(x)],dtype=float)
def bootstrap(scores,physical):
    # Cluster on independent specimen IDs. A percentile interval is descriptive and conditional
    # on the frozen parameter choice and observed conditions. No interval on 1 reference trajectory.
    if not physical or len(scores)<5:
        return dict(n=int(len(scores)),limits=None,reason='仅实物且至少五件独立试件时给出探索性重抽样区间。')
    rng=np.random.default_rng(20261215)
    means=np.array([np.mean(rng.choice(scores,len(scores),replace=True)) for _ in range(4000)])
    return dict(n=int(len(scores)),limits=np.percentile(means,[2.5,97.5]).tolist(),resamples=len(means),
                seed=20261215,scope='按试件聚类，固定候选和已测工况的描述性均分区间。不能作为产品总体置信保证。')
def signature(config,params,conditions):
    # Full model, numerical path and controller remain frozen, except for declared input differences.
    return dict(parameters={k:config[k] for k in params},input={k:config[k] for k in conditions},
         remaining=digest({k:v for k,v in config.items() if k not in params+conditions}),
         frozen=digest({k:v for k,v in config.items() if k not in conditions}))
def analyze(c,p,pro,candidate,observed,split,db):
    refs=candidate['runs'];sim={};signatures={};stamps={}
    for cond in p[split+'_conditions']:
        src=source_run(refs[cond],c,pro,db)
        sign=signature(src['raw']['config'],p['fit_fields'],p['condition_fields'])
        sim[cond]=src;stamps[cond]=src['stamp'];signatures[cond]=sign
    require(len({digest(s['input']) for s in signatures.values()})==len(signatures),'同一实际指令被当成多个工况')
    require(len({s['frozen'] for s in signatures.values()})==1,'同一候选在不同工况下修改了物理或数值设置')
    sig=next(iter(signatures.values()))
    base=dict(label=candidate['label'],runs=stamps,frozen_sha=sig['frozen'],remaining_sha=sig['remaining'],parameters=sig['parameters'],
         inputs={k:s['input'] for k,s in signatures.items()},eligible=all(a['eligible'] for a in sim.values()))
    if not base['eligible']:
        return base|dict(mean_error_score=None,all_within_limits=False,records=[],reason='协议或数值筛查失败，保留结果但不参加拟合。')
    records=[]
    for trial in observed:
        cond=trial['condition'];simu=sim[cond];trace=simu['trace']
        vals={}
        for limit in p['observable_limits']:
            key=limit['signal']
            if key=='spill_fraction':
                require(limit['start_s']>=simu['raw']['config']['duration_s']-.5,'杯外损失只在最后 0.5 s 的落稳段比较，需另行确认无飞行液体')
            vals[key]=metric(trace['time_s'],mapped_trace(trace,simu['raw'],simu['score'],key,simu['folder'],simu['cache']),trial['obs'][key],limit)
        records.append({k:trial[k] for k in ['trial','specimen','condition']}|dict(values=vals,
             score=float(np.mean([v['weighted_mse'] for v in vals.values()])),within_limits=all(v['within_limits'] for v in vals.values())))
    g=grouped(records)
    return base|dict(mean_error_score=float(g.mean()),all_within_limits=all(r['within_limits'] for r in records),
             records=records,uncertainty=bootstrap(g,p['source_kind']=='physical_measurement'))
def prepare(path,data,split):
    plan=strict_file(path)
    loc={r['id']:ROOT/r['path'] for r in read(ROOT/'schema/catalog.json')['cases']}
    require(isinstance(plan,dict),'计划必须是 JSON 对象')
    require(plan.get('case_id') in loc,'场景编号不存在')
    file=loc[plan['case_id']]
    c=load_case(file.parent)
    pro=plan_check(plan,c)
    obs=ingest(data,plan,split)
    db={r['id']:r for r in read(ROOT/'evidence/analysis/trials.json')}
    stamp=dict(case_id=c['id'],case_sha=sha(file),plan_sha=sha(path),protocol_sha=pro['sha256'],protocol=plan['protocol'],
            source_kind=plan['source_kind'],software=capture_software(),purpose=plan['purpose'])
    return plan,c,pro,obs,db,stamp
def select(plan_file,data_file):
    p,c,pro,obs,db,stamp=prepare(plan_file,data_file,'fit')
    comparisons=[]
    for candidate in p['candidates']:
        comparisons.append(analyze(c,p,pro,candidate,obs,'fit',db))
    require(len({v['remaining_sha'] for v in comparisons})==1,'候选之间改变了未声明参数，包括网格、时间步或驱动')
    require(len({digest(v['inputs']) for v in comparisons})==1,'不同候选对同一工况施加了不同指令')
    require(len({v['frozen_sha'] for v in comparisons})==len(comparisons),'重复候选配置，请合并或按独立复现处理')
    admissible=sorted([q for q in comparisons if q['eligible']],key=lambda r:r['mean_error_score'])
    result=dict(binding=stamp,stage='selection',data_sha=sha(data_file),groups=split_summary(obs),ranking=[r['label'] for r in admissible],
        candidates=comparisons,selection=None,fit_status='inconclusive',real_validation='inconclusive',rl='not_tested',
        note='只读拟合组。按试件等权排序，不按任务成败筛掉不利响应。演示使用的 sigma 是设计尺度。选中候选仍需独立留出并复核动力学和测量不确定度。')
    if not admissible:return result|dict(reason='无可用参数或数值试验。拒绝推荐。')
    winner=admissible[0]
    if len(admissible)>1 and math.isclose(winner['mean_error_score'],admissible[1]['mean_error_score'],abs_tol=1.e-10,rel_tol=1.e-6):
        return result|dict(reason='候选分数不可区分，需新的独立激励。')
    selected=next(row for row in p['candidates'] if row['label']==winner['label'])
    result.update(selection=dict(label=winner['label'],parameters=winner['parameters'],frozen_sha=winner['frozen_sha'],inputs=winner['inputs'],
          expected_holdout={cond:selected['runs'][cond] for cond in p['holdout_conditions']}),
          fit_status='within_limits' if winner['all_within_limits'] else 'rejected')
    result['lock_digest']=digest(result)
    return result
def evaluate(plan_file,data_file,lock_file):
    p,c,pro,obs,db,stamp=prepare(plan_file,data_file,'holdout')
    lock=strict_file(lock_file)
    require(isinstance(lock,dict),'锁记录必须是 JSON 对象')
    h=lock.pop('lock_digest',None)
    require(h==digest(lock),'拟合记录不完整或被改变')
    require(stamp==lock['binding'],'场景、计划、协议、程序或数据域在留出检验前发生变化')
    require(lock['stage']=='selection' and lock['selection'] is not None,'没有锁定的候选')
    require(sha(data_file)!=lock['data_sha'],'不能重用同一数据文件')
    current=split_summary(obs)
    for key in current:
        require(not set(current[key])&set(lock['groups'][key]),'拟合组和留出组有重复 '+key)
    select=lock['selection']
    candidate=next(row for row in p['candidates'] if row['label']==select['label'])
    require({k:candidate['runs'][k] for k in p['holdout_conditions']}==select['expected_holdout'],'留出集仿真被替换')
    # Check the selected model still has the exact fit hashes. No ranking or retuning here.
    prior=next(q for q in lock['candidates'] if q['label']==select['label'])
    for condition,old in prior['runs'].items():
        require(source_run(candidate['runs'][condition],c,pro,db)['stamp']==old,'选中模型的拟合运行发生变化')
    checked=analyze(c,p,pro,candidate,obs,'holdout',db)
    require(checked['frozen_sha']==select['frozen_sha'] and checked['parameters']==select['parameters'],'留出集改了已锁定的材料、驱动参数或求解器设置')
    if p['condition_fields']:
        a={digest(v) for v in select['inputs'].values()};b={digest(v) for v in checked['inputs'].values()}
        require(not a&b,'工况更名但实际输入没有改变')
    fit=lock['fit_status']=='within_limits'
    outcome='within_limits' if fit and checked['all_within_limits'] else 'rejected'
    if not checked['eligible']:outcome='inconclusive'
    return dict(binding=stamp,stage='holdout',groups=current,selection_sha=sha(lock_file),holdout_sha=sha(data_file),
         candidate=checked,fit_status=lock['fit_status'],comparison=outcome,physical_measurement_declared=p['source_kind']=='physical_measurement',
         real_validation='inconclusive',rl='not_tested',scope='只判登记通道的时窗误差。实物来源、测量系统、工况有效域与专家签核需独立复核。没有完整任务或实机自动通过。')
def main(args=None):
    ap=argparse.ArgumentParser(description='先按独立整件拟合，再锁定模型做跨工况验证。')
    ap.add_argument('action',choices=['select','evaluate']);ap.add_argument('--plan',type=Path,required=True)
    ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--lock',type=Path)
    a=ap.parse_args(args)
    if a.out.exists():ap.error('输出已存在，请改用新文件')
    try:
        if a.action=='select':
            require(not a.lock,'拟合阶段不读留出记录');r=select(a.plan,a.data)
        else:
            require(a.lock is not None,'留出检验需要 --lock');r=evaluate(a.plan,a.data,a.lock)
        a.out.parent.mkdir(parents=True,exist_ok=True);dump(a.out,r)
        status=r.get('comparison',r.get('fit_status'))
        print(status,'→',a.out)
        return {'within_limits':0,'rejected':1,'inconclusive':2}[status]
    except (KeyError,csv.Error,Invalid,OSError,ValueError,IndexError,TypeError,StopIteration,OverflowError,ArithmeticError) as e:
        print('inconclusive |',type(e).__name__,str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
