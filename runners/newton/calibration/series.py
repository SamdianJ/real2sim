"""Create a separate, registered candidate study with an immutable parent and predeclared conditions.
This creates files only in a fresh destination. There is no solver patch, dynamic code or change to parent runs.
"""
from pathlib import Path
import sys, json, shutil, re, argparse
from .fit import Invalid,require,real,text,exact_keys,strict_file,FITTABLE,digest
from .mapping import CONDITION_FIELDS,mapping,channel_fields
from bench.case_io import load_case,protocol_of,score_run,simulate,local
from bench.score import ROOT,read,sha,dump,get_config
from jsonschema import Draft202012Validator
# The first example is an engineering exercise, not a recommended parameter or a field tolerance.
# Tag, base variant, parameter, values, excitation, levels, fit and holdout names, observable channels, caveat.
EXAMPLES={
 '01': ('01c-area','nominal','mu',[.06,.08,.10],'proof_N',[.020,.03308208],['light','loaded'],
        ['pull_N','sites','slider_m'],'只核面积法拉头对横载的敏感性。先过硬体交叠审计，不能把越齿当闭合。'),
 '02': ('02s-grid','nominal','lead_m',[.0058,.0060,.0062],'axial_N',[-2.,2.],['down','up'],
        ['cap_deg','cap_lift_m','thread_Nm'],'只核同轴啮合段。不给自由落盖结论。'),
 '03': ('03b','nominal','EI_Nm2',[.0045,.006,.0075],'travel_s',[2.05,1.6],['slow','fast'],
        ['lowest_m','joint_pair_z_N'],'先称重。反力为两端合力的动量估算，不能与单端称重比较。'),
 '04': ('04-grid','n54-hz2304-i40','EI_Nm2',[.00052,.00065,.00078],'waist_m',[.018,.019],['narrow','wide'],
        ['load_1_N','load_2_N','load_3_N'],'使用两个独立标定的柱腰半间距。必须复核变更后的实际柱面。'),
 '05': ('05p-rest','nominal','spring',[.85,1.,1.15],'press',[True,False],['pressed','idle'],
        ['tool_N','angle1_deg','angle2_deg'],'spring 为相对原回簧力矩的倍数。无压头只做排伪，另需新速度和实物回线。'),
 '06': ('06j','nominal','edge_ke_N',[.00065,.0013,.0026],'mode',['direct','progressive'],['direct','progressive'],
        ['all','opposing_min_N','gap_m'],'按网格冻结单边系数，再改变落料路径。'),
 '07': ('07m','nominal','E_Pa',[180000.,220000.,260000.],'press',[True,False],['press','idle'],
        ['sections','push_N','stretch'],'撤去推套动作只做排伪。需另做推速和公差留出，不能据此推断密封性。'),
 '08': ('08j-transfer','nominal','mu',[.16,.24,.32],'mode',['near','far'],['near','far'],
        ['gap_max_m','axial_N','slip_m','min_grip_N'],'只调接头。夹面、托板以及排布固定。按夹距留出。'),
 '09': ('09-fine','nominal','detent',[.8,1.,1.2],'press',[True,False],['close','open'],
        ['min_depth_m','lid_angle_deg','lid_sheet_z_N','left_pair_x_N'],'按合盖和开盖对照。detent 是原力矩函数倍数，另测预压力与扭矩回线。')
}
def example(k):
    tag,base,f,values,g,levels,labels,signals,note=EXAMPLES[k]
    return dict(case_id='MNT-'+k,protocol=tag,base_variant=base,purpose=note,
         candidates=[dict(label='P'+str(i+1),parameters={f:v}) for i,v in enumerate(values)],
         conditions=[dict(label=s,split=role,inputs={g:v}) for s,role,v in zip(labels,['fit','holdout'],levels,strict=True)],
         signals=signals)
def label(txt):
    text(txt,'label')
    require(bool(re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,49}',txt)),'请用简单的英文数字试验名')
    return txt
def candidate_fields(pid,nominal):
    keys=FITTABLE & set(nominal)
    if pid in ('01b','01c'):keys.discard('tape_ky_scale')
    if pid.startswith('01'):keys.discard('kd_Ns_m')
    return keys
def condition_fields(pid,nominal):
    keys=set(CONDITION_FIELDS[pid[:2]]) & set(nominal)
    if pid=='06j':keys.discard('closed_gap_m') # pad-carrier centre ignores the symmetric gap
    if pid=='06' and nominal.get('drive')=='archive':keys.discard('closed_gap_m')
    return keys
def validate_value(k,v,old,is_input):
    if type(old)==bool:
        require(is_input and type(v)==bool,'工况开关必须是布尔值');return
    if type(old)==str:
        allowed={'near','far'} if old in ('near','far') else {'direct','progressive'} if old in ('direct','progressive') else set()
        require(is_input and v in allowed,'工况名错误或该文本工况不支持自动扩展');return
    real(v,k)
    if k=='nu':require(0.<=v<.5,'当前材料支持 0 ≤ ν < 0.5')
    elif k in ('axial_N','right_z_offset_m','cup_x_m'):pass
    elif k in ('mu','jaw_mu','grip_mu','deck_mu','edge_kd','tri_kd','kd_Ns_m','viscosity','wall_mu','static_Nm','running_Nm','break_Nm','viscous_Nms','left_d_Nms','stroke_m','press_N','right_cap_Nm','left_cap_Nm','min_tip_gap_m','edge_ke_N','pinch_N'):real(v,k,minimum=0)
    else:real(v,k,positive=True)
def check_spec(src):
    exact_keys(src,['case_id','protocol','base_variant','purpose','candidates','conditions','signals'],'试验设计')
    k=text(src['case_id'],'case_id')[-2:]
    require(k in EXAMPLES,'未知场景')
    c=load_case(ROOT/'cases'/('C'+k));require(src['case_id']==c['id'],'场景编号无效')
    tag=text(src['protocol'],'protocol');p=protocol_of(c,tag)
    require(src['base_variant'] in p['variants'],'基准工况未注册')
    text(src['purpose'],'purpose')
    orig=read(local(p['config_path']))
    b=get_config(orig,src['base_variant'])
    require(set(b)==set(p['nominal']),'基础工况字段不同')
    channels=channel_fields(c)
    signals=src['signals'];require(type(signals)==list and signals and len(signals)==len(set(signals)),'缺少通道或通道重复')
    for s in signals:
        require(s in channels and mapping(p['key'],s)[0] is not None,'本协议不能提供 '+str(s))
    sets={}
    for role,field,allowed in [('candidates','parameters',candidate_fields(p['key'],b)),('conditions','inputs',condition_fields(p['key'],b))]:
        rows=src[role]
        require(type(rows)==list and rows,'缺少 '+role)
        for row in rows:
            exact_keys(row,['label','inputs','split'] if field=='inputs' else ['label','parameters'],role)
            label(row['label']);q=row[field]
            if field=='inputs':require(row['split'] in ('fit','holdout'),'工况分组错误')
            require(type(q)==dict and q and set(q)<=allowed,'不可改变的设置或未支持的参数 '+role)
            require(set(q)==sets.setdefault(role,set(q)),'各行的字段集合必须相同')
            for name,v in q.items():validate_value(name,v,b[name],field=='inputs')
            if p['key']=='04' and field=='inputs':require(q.get('waist_m',b['waist_m'])<b['peg_radius_m'],'柱腰间距不合法')
        require(len({x['label'].lower() for x in rows})==len(rows),'标签重名')
        require(len({tuple(sorted(x[field].items())) for x in rows})==len(rows),'参数或工况重复')
    require({a['split'] for a in src['conditions']}=={'fit','holdout'},'需要拟合和留出两组工况')
    require(not sets['candidates']&sets['conditions'],'参数和工况重叠')
    return k,c,p,orig,b,sets
def make(src,dest):
    k,c,p,origin,base,sets=check_spec(src)
    dest=Path(dest).resolve()
    if dest.exists():raise FileExistsError('目标已存在，请用新目录')
    case='cases/C'+k;tag=src['protocol']
    variants={};order=[];items=[]
    for i,item in enumerate(src['candidates']):
        runs={}
        for j,g in enumerate(src['conditions']):
            name='P%03d-C%03d'%(i+1,j+1)
            v=item['parameters']|g['inputs']
            assert not set(v)-set(base)
            variants[name]=v
            runs[g['label']]='results/'+name
            order.append(dict(variant=name,output=runs[g['label']],split=g['split'],condition=g['label'],candidate=item['label']))
        items.append(dict(label=item['label'],runs=runs))
    parent_sha=sha(ROOT/case/'case.json')
    task=origin|dict(nominal=base,variations=variants,parent_sha256=p['sha256'],series_sha=digest(src))
    # This intentionally contains no historical results under the new protocol.
    files=[ROOT/'requirements-lock.txt',ROOT/'schema/case.schema.json',ROOT/'evidence/audit/runtime.json',
           *sorted((ROOT/'bench').glob('*.py')),*sorted((ROOT/'calibration').glob('*.py')),
           *sorted((ROOT/'bench/inputs').glob(k+'*')),*sorted((ROOT/case).glob('*.py')),
           *sorted((ROOT/case/'lab').glob('*.csv')),
           *(local(v) for v in [c['source']['pts_map'],*c['source']['reviewed_frames']])]
    files=[f for f in files if f.is_file() and f.name!='force-windows.csv']
    dest.mkdir(parents=True,exist_ok=False)
    for f in files:
        to=dest/f.relative_to(ROOT);to.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(f,to)
    body=dest/p['config_path'];body.parent.mkdir(parents=True,exist_ok=True)
    dump(body,task)
    p.update(sha256=sha(body),nominal=base,variants=['nominal',*variants.keys()])
    c.update(version='1.1.0',probes=[p])
    Draft202012Validator(read(dest/'schema/case.schema.json')).validate(c)
    cf=dest/case/'case.json'
    dump(cf,c)
    dump(dest/case/'evidence.json',dict(parent_case=parent_sha,scope='Isolated experimental design, separate from the nine-case archive.',forward_runs=[]))
    dump(dest/'schema/catalog.json',dict(schema_sha256=sha(dest/'schema/case.schema.json'),
        cases=[dict(id=c['id'],title=c['title'],path=case+'/case.json',sha256=sha(cf),stages=len(c['stages']),channels=len(c['channels']),probes=1)]))
    (dest/'evidence/analysis').mkdir(parents=True,exist_ok=True)
    dump(dest/'evidence/analysis/trials.json',[])
    draft=read(ROOT/case/'lab/acceptance.template.json')
    draft.update(protocol=tag,purpose=src['purpose'],fit_fields=sorted(sets['candidates']),condition_fields=sorted(sets['conditions']),
        candidates=items,observable_limits=[r for r in draft['observable_limits'] if r['signal'] in src['signals']])
    for group in ('fit','holdout'):draft[group+'_conditions']=[g['label'] for g in src['conditions'] if g['split']==group]
    dump(dest/'plan.template.json',draft);dump(dest/'series.json',src)
    identity={f.relative_to(dest).as_posix():sha(f) for f in sorted(dest.rglob('*')) if f.is_file()}
    dump(dest/'schedule.json',dict(case=case,protocol=tag,source_case_sha=parent_sha,source_protocol_sha=task['parent_sha256'],
        outputs=order,identity=identity))
    return dest
def execute(split,device=None,selection=None):
    plan=read(ROOT/'schedule.json')
    for name,h in plan['identity'].items():require(sha(local(name))==h,'冻结文件改变 '+name)
    if split=='holdout':
        require(selection,'请先完成拟合并传入 --selection')
        lock=strict_file(selection)
        dg=lock.pop('lock_digest',None)
        require(dg==digest(lock) and lock['selection'] is not None and lock['stage']=='selection','拟合锁无效')
        cand=lock['selection']['label']
        require(lock['binding']['case_sha']==sha(local(plan['case'])/'case.json'),'拟合锁对应其他设计')
    out=[]
    for x in plan['outputs']:
        if x['split']!=split or (split=='holdout' and x['candidate']!=cand):continue
        here=local(x['output'])
        if here.exists():r=score_run(local(plan['case']),here)
        else:r=simulate(local(plan['case']),here,plan['protocol'],x['variant'],device=device)
        require(r.get('verified_origin')=='registered_run' and r['verdict'] in ('pass','fail') and r.get('variant')==x['variant'],'运行未完成或签出不符 '+x['variant'])
        out.append((x['variant'],r['verdict']))
        print(x['variant'],x['condition'],r['verdict'],flush=True)
    require(out,'无相应工况')
    return out
def main():
    p=argparse.ArgumentParser(description='冻结父协议，独立生成参数 × 工况试验目录。')
    sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('new');a.add_argument('--design',required=True);a.add_argument('--out',required=True)
    b=sub.add_parser('run');b.add_argument('--split',required=True,choices=['fit','holdout']);b.add_argument('--selection');b.add_argument('--device')
    a=p.parse_args()
    if a.action=='new':print(make(strict_file(a.design),a.out))
    else:execute(a.split,a.device,a.selection)
if __name__=='__main__':main()
