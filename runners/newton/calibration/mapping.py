"""Explicit scope and semantics for converting producer traces to laboratory channel names."""
import re,csv,io
from pathlib import Path
import numpy as np
from bench.score import ROOT,read,dump
# A normal, force magnitude, motor command and whole-system reaction are not interchangeable.
EXCLUDED={
 '01':{'opening_deg':'本机构试验无活动包边。',
    'vial_bottom_z_m':'本机构试验没有瓶。','floor_N':'本机构试验没有完整袋底。'},
 '02':{'pad_N':'求解器输出为指面合力模，需另取法向分量或使用同口径传感器。','thread_Nm':'压壳与倒液试验没有螺纹。','cap_deg':'压壳与倒液试验没有盖。','cap_lift_m':'压壳与倒液试验没有盖。'},
 '03':{'anchor_x_N':'自由段合动量只能给两端合力，无法替代移动端力。'},
 '04':{'feed_m':'左端驱动点并非实测放线量。'}}
MATCHED={'03':('carriage_x_m','lowest_m','clearance_m'),'04':('load_1_N','load_2_N','load_3_N','out_of_plane_m'),
         '05':('tool_z_m','tool_N','angle1_deg','angle2_deg','throat_m'),
         '06':('middle','left','right','all','gap_m','opposing_min_N'),'07':('stretch','sections','push_N','lower_margin_m','sleeve_height_m'),
         '08':('gap_max_m','axial_N','min_grip_N','slip_m','bow_m','shortening_m'),
         '09':('min_depth_m','skew_m','lid_angle_deg','tip_grip_N','index_lid_N','lid_sheet_z_N','left_x_m','mean_depth_m')}
class MissingSignal(ValueError):pass
def channel_fields(c):
    result={}
    for a in c['channels']:
        if c['id']=='MNT-02' and a['key'] in ('dent_m','pad_N','pad_radial_N'):
            for i in range(4):result[a['key']+'@'+str(i)]=a['unit']
        else:result[a['key']]=a['unit']
    return result
def mapping(probe,key):
    k=probe[:2]
    if probe in ('01','01a','01b','01c') and key=='pull_N':
        return 'raw/pull_N','从原始矢量投影至步前最近弧长点的增弧切向。01b 与 01c 排除被动端点力。曲线中的同名合力模不能替代该投影。'
    if probe=='02' and re.fullmatch('pad_radial_N@[0-3]',key):
        return 'raw/'+key,'原始合力与水平径向单位向量点积，按指垫球心计算。'
    if probe in ('02c','02d','02e'):
        if key=='wall_max_m':return 'max_wall_motion_m','排除固定边界后整个可动壳网格的最大三维位移。'
        if key=='liquid_support_N':return 'support_N','流体侧壁面总竖直冲量除步长，向上为正，含固定底板。'
    if probe=='03b' and key=='joint_pair_z_N':return 'inferred_total_z_N','仅自由段竖向合反力，按离散动量估算。复核末段均值和量化误差。'
    if probe=='04' and key=='left_terminal_x_m':return 'raw/'+key,'由实际位姿重建左侧首段起点，包含球铰误差。'
    if probe=='09' and key=='left_pair_x_N':return 'raw/'+key,'两夹持指的世界轴 +X 接触反力相加，核对刚体接触项是否为零。'
    if probe=='02s' and key in ('cap_deg','cap_lift_m','thread_Nm'):
        return key,'仅螺旋啮合期，转角相对瓶体，升程相对初始，螺旋扭矩含止挡与摩擦，盖作用于瓶为正。'
    if probe=='07m' and key=='sections':return 'sections','48 个等弧长标记截面。判定完整入槽时另验 sections_all，要求全部建模截面通过。'
    if key in EXCLUDED.get(k,{}):return None,EXCLUDED[k][key]
    if probe in ('01','01a','01b','01c'):
        if key=='slider_m':return 'slider_s_m','机构弧长，各轨道单独定零。'
        if key=='sites':return 'locked','逐齿几何判定。13 位与 51 位台架禁止混拟。'
    if probe=='02':
        if re.fullmatch('dent_m@[0-3]',key):return 'dent'+key[-1]+'_m','瓶架坐标。保持指序 0–3。'
        if key.startswith('pad_N@'):return None,EXCLUDED['02']['pad_N']
    if probe in ('02r','02w'):
        if key=='tilt_deg':return 'deg','相对直立倾角。'
        src={'cup_fraction':'in_cup','retained_fraction':'in_carrier','spill_fraction':'other'}
        if key in src:return src[key]+'/N','按几何区域等粒重占比。飞行液滴属于其他，溢出仅限落稳时使用。'
    if key in MATCHED.get(k,()):return key,'同名列。按采样定义核对正方向、工装坐标和时间零点。'
    return None,'该协议不能给出相同口径的信号。'
def mapped_trace(trace,run,meta,signal,source=None,cache=None):
    column,note=mapping(run['id'],signal)
    if column is None:raise MissingSignal(signal+' '+note)
    if column.startswith('raw/'):
        from .derived import from_raw
        y=from_raw(source,run,trace,cache)[signal]
        if not np.isfinite(y).all():raise ValueError('原始量转换后非有限')
        return y
    key=column.split('/')[0]
    if key not in trace.dtype.names:raise MissingSignal('仿真轨迹缺列 '+key)
    y=np.asarray(trace[key],float)
    if column.endswith('/N'):
        n=meta['metrics']['particle_count']
        if n<=0:raise ValueError('非法初始粒子数量')
        y=y/n
    if not np.isfinite(y).all():raise ValueError('仿真曲线有缺失或非有限值')
    return y
def mapping_rows(d):
    for p in sorted({p['key'] for p in d['probes']}):
        for k,unit in channel_fields(d).items():
            name,note=mapping(p,k)
            yield [p,k,unit,name or '',note]
def write_map(path,c):
    s=io.StringIO();w=csv.writer(s,lineterminator='\n')
    w.writerow(['probe','signal','unit','simulation_column','scope_zh'])
    w.writerows(mapping_rows(c))
    Path(path).write_bytes(('\ufeff'+s.getvalue()).encode('utf8'))
# Vary an input, never a material, mesh, contact setting or solver, across held-out conditions.
# What is authorized here is deliberately narrow and explicit. Add further measured
# excitations by versioning each protocol together with its matching and mapping rules.
CONDITION_FIELDS={'01':('proof_N',),'02':('extra','press_N','cup_x_m','fill','tilt','axial_N','right_cap_Nm','left_cap_Nm'),'03':('stroke_m','travel_s'),
    '04':('waist_m','guides'),'05':('press',),'06':('mode','grip_m','closed_gap_m'),'07':('press',),
    '08':('mode','pinch_N'),'09':('press','feed','right_z_offset_m','min_tip_gap_m')}
def create_templates(path,c):
    write_map(path/'signal-map.csv',c)
    # Expand independent readings for all four pads. Do not overwrite actual measurement files.
    p=path/'measurements.template.csv'
    rows=list(csv.reader(io.StringIO(p.read_text(encoding='utf-8-sig'))))
    if c['id']=='MNT-02':
        s=io.StringIO();w=csv.writer(s,lineterminator='\n');w.writerow(rows[0])
        for key,unit in channel_fields(c).items():
            row=['']*len(rows[0]);row[5:7]=[key,unit];w.writerow(row)
        p.write_bytes(('\ufeff'+s.getvalue()).encode('utf8'))
    limits=[dict(signal=key,unit=unit,start_s=None,end_s=None,max_dt_s=None,rmse_limit=None,
        peak_abs_error_limit=None,limit_basis=None) for key,unit in channel_fields(c).items()]
    obj=dict(case_id=c['id'],status='draft',reviewed_by=None,source_kind='physical_measurement',
       purpose=None,protocol=None,observable_limits=limits,
       fit_conditions=[],holdout_conditions=[],condition_fields=[],fit_fields=[],
       candidates=[dict(label='A',runs={})])
    dump(path/'acceptance.template.json',obj)
