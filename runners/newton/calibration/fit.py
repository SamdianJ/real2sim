"""Two-stage grouped calibration. Keeps the three evidence domains distinct. No parameter is applied to a robot.
All comparisons use physical time and explicitly recorded units. No warping, smoothing, extrapolation or gain fit.
"""
from pathlib import Path
import csv,sys,io,math,hashlib,json,collections,platform,argparse
import numpy as np
from bench.score import ROOT,sha,read,dump
from bench.case_io import load_case,protocol_of,check_conditions,score_run,local
from .mapping import channel_fields,CONDITION_FIELDS,mapped_trace,mapping
COLUMNS='trial_id specimen_id condition split source_kind signal unit time_s value sigma valid instrument_id calibration_ref sync_uncertainty_s'.split()
PLANK='case_id status reviewed_by source_kind purpose protocol observable_limits fit_conditions holdout_conditions condition_fields fit_fields candidates'.split()
LIMITS='signal unit start_s end_s max_dt_s rmse_limit peak_abs_error_limit limit_basis'.split()
TOL=1.e-8
# Do not tune mesh, dt, penalty guesses, iteration counts or contacts on/off switches as physical properties.
FITTABLE=set('rhoL_kg_m EA_N kGA_N EI_Nm2 GJ_Nm2 E_Pa nu thick_m rho_kg_m3 bend_scale mu jaw_mu grip_mu deck_mu finger_mass_kg kp_N_m kd_Ns_m edge_ke_N edge_kd tri_ke_N_m tri_ka_N_m tri_kd density_kg_m2 density_kg_m3 viscosity wall_mu tape_ky_scale lead_m break_Nm static_Nm running_Nm viscous_Nms bottle_I_kgm2 cap_I_kgm2 axial_mass_kg left_k_Nm left_d_Nms spring detent reinforce'.split())
class Invalid(ValueError):pass
def require(test,reason):
    if not test:raise Invalid(reason)
def text(x,name):
    require(isinstance(x,str) and x.strip() and x==x.strip(),name+' 必须为非空字符串且首尾没有空格')
    return x
def real(x,name,minimum=None,positive=False):
    require(type(x) in (int,float) and math.isfinite(x),name+' 必须是有限数')
    if minimum is not None:require(x>=minimum,name+' 低于允许值')
    if positive:require(x>0,name+' 必须为正')
    return x
def exact_keys(x,names,name):
    require(isinstance(x,dict) and set(x)==set(names),name+' 字段必须为 '+','.join(names))
def unique(v,name,needed=True):
    require(isinstance(v,list) and (v or not needed),name+' 需要列表')
    names=[text(x,name) for x in v]
    require(len(set(names))==len(names),name+' 有重复')
    return set(names)
def as_number(x,name,**kw):
    try:q=float(x)
    except (ValueError,TypeError) as e:raise Invalid(name+' 为空或非法数') from e
    return float(real(q,name,**kw))
def strict_file(p):
    def unique_pairs(pairs):
        items={}
        for k,v in pairs:
            if k in items:raise Invalid('JSON 重复键 '+k)
            items[k]=v
        return items
    def bad(x):raise Invalid('JSON 不能包含非有限量 '+str(x))
    return json.loads(Path(p).read_text(encoding='utf-8-sig'),object_pairs_hook=unique_pairs,parse_constant=bad)
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def plan_check(p,c):
    exact_keys(p,PLANK,'计划')
    require(p['case_id']==c['id'],'计划编号不符')
    require(p['source_kind'] in ('physical_measurement','archived_simulation','synthetic_fixture'),'不能混淆实测、存档仿真与合成单测')
    status='reviewed' if p['source_kind']=='physical_measurement' else 'demonstration'
    require(p['status']==status,'草案或来源和计划状态不一致，未锁定的阈值禁止使用')
    text(p['reviewed_by'],'reviewed_by');text(p['purpose'],'purpose')
    proto=protocol_of(c,text(p['protocol'],'protocol'))
    fit=unique(p['fit_conditions'],'fit_conditions')
    test=unique(p['holdout_conditions'],'holdout_conditions')
    require(not fit & test,'拟合与留出工况相同')
    changes=unique(p['condition_fields'],'condition_fields')
    adjustable=unique(p['fit_fields'],'fit_fields',False)
    require(changes.issubset(CONDITION_FIELDS[c['id'][-2:]]) and not changes & adjustable,'非法工况字段或与待拟合字段重叠')
    require(adjustable.issubset(FITTABLE),'候选字段含数值设置或未支持项')
    require((changes|adjustable).issubset(proto['nominal']),'协议没有相应参数')
    for k in adjustable:real(proto['nominal'][k],k)
    require(p['observable_limits'] and type(p['observable_limits'])==list,'至少需要一项观测')
    valid=channel_fields(c)
    keys=[]
    for r in p['observable_limits']:
        exact_keys(r,LIMITS,'限值')
        key=text(r['signal'],'signal');keys.append(key)
        require(valid.get(key)==r['unit'] and key in valid,'非法通道或单位 '+key)
        field,note=mapping(proto['key'],key)
        require(field is not None,'协议无法比较 '+key+' '+note)
        real(r['start_s'],'开始时间',minimum=0)
        real(r['end_s'],'结束时间',minimum=0)
        require(r['start_s']<r['end_s']<=proto['nominal']['duration_s']+TOL,'采样窗口超出协议')
        for k in ['max_dt_s','rmse_limit','peak_abs_error_limit']:real(r[k],k,positive=True)
        text(r['limit_basis'],'阈值依据')
    require(len(set(keys))==len(keys),'重复通道')
    require(isinstance(p['candidates'],list) and len(p['candidates'])>0,'缺候选')
    names=[]
    for row in p['candidates']:
        exact_keys(row,['label','runs'],'候选')
        names.append(text(row['label'],'label'))
        exact_keys(row['runs'],sorted(fit|test),'工况与仿真的对应')
        for k in row['runs'].values():text(k,'仿真路径')
        require(len(set(row['runs'].values()))==len(row['runs']),'同一次仿真跨工况复用')
    require(len(set(names))==len(names),'候选重名')
    return proto
def ingest(path,plan,split):
    """No fabricated zeros. An invalid reading within the frozen window is a hard data rejection."""
    conds=set(plan[split+'_conditions'])
    limits={a['signal']:a for a in plan['observable_limits']}
    meta={};readings=collections.defaultdict(list);instrument={}
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        src=csv.DictReader(f,strict=True)
        require(src.fieldnames==COLUMNS,'CSV 表头必须和采样模板相同')
        for ln,row in enumerate(src,2):
            prefix='CSV 第 '+str(ln)+' 行 '
            require(None not in row and all(v is not None for v in row.values()),prefix+'列数不符')
            u,v,cond,kind=[text(row[k],prefix+k) for k in ['trial_id','specimen_id','condition','source_kind']]
            require(row['split']==split and cond in conds,prefix+'出现其他分组或未知工况')
            require(kind==plan['source_kind'],prefix+'数据来源与预设不符')
            require(meta.setdefault(u,(v,cond))==(v,cond),prefix+'同一试验出现多个试件或工况')
            k=row['signal']
            require(k in limits and row['unit']==limits[k]['unit'],prefix+'通道或单位不符 '+k)
            instr=tuple(text(row[field],prefix+field) for field in ['instrument_id','calibration_ref'])
            require(instrument.setdefault((u,k),instr)==instr,prefix+'同一通道量具或标定凭据改变')
            ts=as_number(row['time_s'],prefix+'time_s',minimum=0.)
            sync=as_number(row['sync_uncertainty_s'],prefix+'同步误差',minimum=0.)
            require(row['valid'] in ('0','1'),prefix+'valid 只允许 0 或 1')
            ok=row['valid']=='1'
            if ok:
                value=as_number(row['value'],prefix+'value')
                sigma=as_number(row['sigma'],prefix+'sigma',positive=True)
                if row['unit']=='count':require(value==int(value) and value>=0,prefix+'计数必须为非负整数')
            else:
                require(row['value']=='' and row['sigma']=='',prefix+'缺测的读数和标准不确定度均应留空')
                value=sigma=None
            pts=readings[(u,k)]
            if pts:require(ts>pts[-1][0],prefix+'时间戳重复或倒序')
            pts.append((ts,value,sigma,sync,ok))
    require({a[1] for a in meta.values()}==conds,'有要求的工况未采集')
    trials=[]
    for u,(spec,cond) in sorted(meta.items()):
        obs={}
        for k,lim in limits.items():
            seq=readings.get((u,k),[])
            reason='试验 '+u+'，通道 '+k+' '
            win=[x for x in seq if lim['start_s']-TOL<=x[0]<=lim['end_s']+TOL]
            require(len(win)>=3 and all(x[4] for x in win),reason+'窗口内缺测或不足 3 个读数')
            a=np.array([x[:4] for x in win],dtype=float)
            ts=a[:,0]
            require(ts[0]-lim['start_s']<=lim['max_dt_s']+TOL and lim['end_s']-ts[-1]<=lim['max_dt_s']+TOL,reason+'未覆盖窗口起止')
            require(np.max(np.diff(ts))<=lim['max_dt_s']+TOL,reason+'间隔超过计划')
            require(np.ptp(a[:,3])<=TOL,reason+'同步不确定度须声明统一的通道界限')
            obs[k]=a
        trials.append(dict(trial=u,specimen=spec,condition=cond,obs=obs))
    return trials
def source_run(ref,c,p,catalog):
    """Archived runs are checksum checked and must have matched an independent offline rescore.
    New runs invoke the case launcher’s verifier and pin the actual solver and configuration.
    """
    if ref.startswith('archive:'):
        rid=ref[8:]
        require(rid in catalog,'试验索引中没有 '+rid)
        info=catalog[rid]
        require(info.get('rescored_exact') is True,'尚未完成原始数据离线复算 '+rid)
        folder=local(info['folder'])
        for k,h in [('trace.csv','trace_sha'),('run.json','run_sha'),('score.json','score_sha'),('protocol.json','protocol_sha')]:
            require(sha(folder/k)==info[h],'归档文件被改动 '+ref+' '+k)
        result=read(folder/'score.json')
    else:
        folder=local(ref)
        require((folder/'binding.json').is_file(),'新运行必须由案例 CLI 签出 '+ref)
        result=score_run(ROOT/'cases'/('C'+c['id'][-2:]),folder)
        require(result.get('verified_origin')=='registered_run','新运行重算未通过 '+ref)
    run=read(folder/'run.json')
    check_conditions(c,p,run)
    require(run['id']+run.get('study','')==p['key']+p['study'],'候选协议与计划不一致')
    require(run['status']=='completed' and result['verdict'] in ('pass','fail'),'不能以未完成状态评分')
    for k,file in [('trace','trace.csv'),('run','run.json')]:
        require(result['hashes'][k]==sha(folder/file),'校验不符 '+file)
    require(all(k in result['hashes'] for k in ['trace','run','raw']) and result['hashes']['raw']==run['raw_sha256'],'原始快照绑定不符')
    g=result['groups']
    eligible=g.get('protocol')=='pass' and g.get('numerical_guard')=='pass' and not result.get('metrics',{}).get('list_overflow',0)
    overflow=None
    if ref.startswith('archive:'):overflow=info.get('overflow_max')
    else:
        with np.load(folder/'raw.npz',allow_pickle=False) as z:
            if 'body_list_overflow' in z:overflow=int(z['body_list_overflow'].max())
    eligible=eligible and overflow in (None,0)
    trace=np.atleast_1d(np.genfromtxt(folder/'trace.csv',delimiter=',',names=True,deletechars='',encoding='utf-8'))
    ts=trace['time_s'];dt=run['solver']['dt_s']
    require(np.isfinite(ts).all() and len(ts)==run['stats']['steps']+1 and abs(ts[0])<=TOL and
            np.max(abs(np.diff(ts)-dt))<=TOL,'轨迹时钟错误')
    return dict(raw=run,score=result,folder=folder,cache={},trace=trace,ref=ref,eligible=bool(eligible),stamp=dict(
       raw_sha=run['raw_sha256'],overflow_max=overflow,
       run_sha=sha(folder/'run.json'),trace_sha=sha(folder/'trace.csv'),score_sha=sha(folder/'score.json'),ref=ref,
       condition=run['variant'],protocol=g['protocol'],numerical=g['numerical_guard'],behavior=g['behavior'],
       eligible=bool(eligible),stopped_by=[x['metric'] for x in result['rules'] if x['result']!='pass']))
def metric(ytime,y,obs,lim):
    ts,truth,sigma,unc=obs.T
    u=float(unc.max())
    require(ts.min()-u>=ytime[0]-TOL and ts.max()+u<=ytime[-1]+TOL,'输入或同步误差超出预测，不作外推')
    def evaluate(t):
        if lim['unit']=='count':return y[np.maximum(0,np.searchsorted(ytime,t+1.e-10,side='right')-1)]
        return np.interp(t,ytime,y)
    def average(values):
        return float(np.trapezoid(values,ts)/(ts[-1]-ts[0]))
    e=evaluate(ts)-truth
    score=average((e/sigma)**2)
    rmse=average(e**2)**.5;peak=float(abs(e).max())
    shifts=[e] if u==0 else [evaluate(ts+delta)-truth for delta in [-u,0.,u]]
    rmmax=max(average(b*b)**.5 for b in shifts)
    pmax=max(float(abs(b).max()) for b in shifts)
    # Include every knot and both end points of each admissible clock interval.
    # The highest peak is exact under the piecewise trace. The RMSE envelope
    # permits per-sample jitter and therefore bounds a common clock shift.
    if u==0:
        upper_rmse,upper_peak=rmse,peak
    else:
        left=ts-u;right=ts+u
        bound=np.maximum(abs(shifts[0]),abs(shifts[-1]))
        bound=np.maximum(bound,abs(e))
        epsilon=1.e-10 if lim['unit']=='count' else 0.
        lo=np.searchsorted(ytime,left+epsilon,side='left')
        hi=np.searchsorted(ytime,right+epsilon,side='right')
        # Two monotone queues for the interval min/max in O(n_prediction+n_sample).
        mn=collections.deque();mx=collections.deque()
        nxt=0
        for i,(a,b) in enumerate(zip(lo,hi,strict=True)):
            while mn and mn[0]<a:mn.popleft()
            while mx and mx[0]<a:mx.popleft()
            nxt=max(nxt,a)
            while nxt<b:
                while mn and y[mn[-1]]>=y[nxt]:mn.pop()
                while mx and y[mx[-1]]<=y[nxt]:mx.pop()
                mn.append(nxt);mx.append(nxt);nxt+=1
            if mn:
                bound[i]=max(bound[i],abs(y[mn[0]]-truth[i]),abs(y[mx[0]]-truth[i]))
        upper_rmse=average(bound**2)**.5
        upper_peak=float(bound.max())
    for z in [score,rmse,peak,rmmax,pmax,upper_rmse,upper_peak]:real(z,'曲线误差',minimum=0)
    return dict(weighted_mse=score,bias=average(e),mae=average(abs(e)),rmse=rmse,peak_abs_error=peak,
       rmse_sync_three_points=rmmax,peak_abs_sync_three_points=pmax,rows=len(ts),
       t0_s=float(ts[0]),t1_s=float(ts[-1]),sync_uncertainty_s=u,unit=lim['unit'],
       rmse_limit=lim['rmse_limit'],peak_abs_error_limit=lim['peak_abs_error_limit'],
       rmse_sync_envelope=upper_rmse,peak_abs_sync_envelope=upper_peak,
       within_limits=bool(upper_rmse<=lim['rmse_limit'] and upper_peak<=lim['peak_abs_error_limit']))
