"""Editorial notes for the four original methods panels and contribution guide."""
from common import ENGINES, REPO, translator
from reports import code, join, link, plain, table


def method_sections(lang, archive, entries):
    t = translator(lang)
    by_id = {x["id"]: x["c"] for x in entries}
    methods = ("CONTRIBUTING.zh.md" if lang=="zh" else "CONTRIBUTING.md")
    start = ("README.zh.md" if lang=="zh" else "README.md")
    case_links = lambda n, suffix: [link(x["id"], "#"+x["id"]+"-"+suffix) for x in entries if x["id"] in n]
    sources = lambda names: " · ".join(link(t(zh,en), path) for zh,en,path in names)
    scope = t("C01–C09 以 2026-12-15 冻结的源和协议为准。Monolithic 指 Newton 专用分支。独立 MuJoCo 4.0.1 与 Newton 内部的 MuJoCo CPU 后端分别记录。",
              "C01–C09 use sources and protocols frozen on 15 December 2026. Monolithic is a dedicated Newton fork. Standalone MuJoCo 4.0.1 and the MuJoCo CPU backend inside Newton have separate records.")
    engine_matrix = table(t(["案例","原任务","正式版局部试验与诊断","独立 MuJoCo"],["Case","Source","Release trials and diagnostics","Standalone MuJoCo"]),
        ((link(k,"#"+k+"-engines"),
          " · ".join(e["engine"]+" "+e["version"] for e in c["engines"] if e["status"]=="source_task") or "—",
          "<br>".join(dict.fromkeys(" + ".join(e["components"]) for e in c["engines"] if e["engine"]=="Newton")) or "—",
          " · ".join(e["version"]+" · "+", ".join(e["components"]) for e in c["engines"] if e["engine"]=="MuJoCo") or t("无归档","No archive"))
         for k,c in by_id.items()))
    notes = [
        (t("引擎证据矩阵","Engine evidence"),join(scope,engine_matrix,
            t("C10 保留 3.17.0 原始回放和外部子步诊断，另用 MuJoCo 4.1.0 与 Newton / MJWarp 4.1.0 复核相同任务。C02 的原任务和独立 MuJoCo 版本都调用外部 Warp PBF。Newton 1.9.0 的 89 次旋盖试验使用 mujoco-core 4.1.0，只覆盖同轴啮合段。47 次独立液体试验与 54 次动壁耦合试验另计。",
              "C10 retains the 3.17.0 replays and external substepping diagnosis. Additional checks use MuJoCo 4.1.0 and Newton with MJWarp 4.1.0 on the same task. C02 uses external Warp PBF in the source and standalone MuJoCo versions. The 89 Newton 1.9.0 cap runs use mujoco-core 4.1.0 for coaxial engagement only. There are 47 separate fluid runs and 54 moving-wall coupling runs."))),
        (t("公共接口","Shared interfaces"),t(
            "把夹具行程、接触模型、材料本构和传感器算子分开。输入记录 SI 单位、无应力状态、装配初态与坐标变换。输出记录成对反力、冲量、能量、容量上限和溢出。使用独立几何和动量核算阻止同源误差自证。",
            "Separate fixture motion, contact, material response and sensor models. Record SI units, stress-free and assembled states, and frame transforms. Export paired reactions, impulse, work, capacity and overflow. Reconstruct geometry and momentum independently of the solver.")),
        (t("从试片到模型","From coupons to tasks"),t(
            "用单作用试片先测质量、几何、刚度、阻尼和摩擦。在线缆中固定材料夹持区间，对壳固定经纬方向，对四面体固定密度和无应力体积。每轮只改变一个可解释因素，不能靠随网格重调摩擦取得收敛。",
            "Measure mass, geometry, stiffness, damping and friction on isolated coupons. Preserve clamped material intervals for cables, warp and weft for shells, and density and stress-free volume for tets. Vary one interpretable factor at a time and hold friction fixed under refinement.")),
        (t("两项专项研发","Two research problems"),join(
            t("**C01 拉链**　重排初态消除了 102 对硬件相交。面积适配器按 kᵢ = 0.5 K Aᵢ gᵢ 覆盖 VBD 接触行，并且改变了搜索间隙和阻尼。回锁达标后仍有 13.66% 或 12.23% 单齿体积相交。下一步把搜索、阻尼和积分分别消融，用独立刚体几何检查峰值穿透。",
              "**C01 Zipper**　Reseating removed 102 initial hardware intersections. The local area adapter overwrites VBD contact stiffness with kᵢ = 0.5 K Aᵢ gᵢ. Search gap and damping changed too. Overlap still reached 13.66% or 12.23% of a tooth despite relocking. Isolate all three changes and audit peak penetration independently."),
            sources([("接触适配器","Contact adapter", "runners/newton/bench/area_contact.py"),("装配与几何","Assembly and geometry","evidence/newton/seating.json"),("逐案结论","Case findings","#C01-results")]),
            t("**C02 倒液**　先用静液柱和动壁压入比较区域载荷、越界和动量。位置过滤能把一个试验的越界粒子降到零，区域静压误差仍为 23.50%。再依次引入接触、倾倒、旋开后脱离与复盖重入。",
              "**C02 Pouring**　Use a static column and wall indentation to compare regional loads, particle escapes and momentum. Location filtering removed crossings in one trial while regional hydrostatic error remained 23.50%. Add contact, pouring, thread separation and re-entry in stages."),
            sources([("动壁诊断","Wall diagnostics","evidence/newton/coupling-diagnostics.csv"),("静水压力","Hydrostatics","evidence/newton/hydrostatic.csv"),("逐案结论","Case findings","#C02-results")]))),
        (t("逐案改造与回归","Changes by case"),table(t(["案例","层级与位置","改造内容","回归"],["Case","Layer and target","Change","Regression"]),
            ((link(k,"#"+k+"-3"),plain(plan["layer"])+"<br>"+plain(plan["target"]),plain(plan["change"]),plain(plan["regression"]))
             for k,c in by_id.items() for plan in c["solver_plan"]))),
        (t("合入顺序","Integration order"),t(
            "先把 C03、C04、C06 的边界和观测接入。C05、C07、C08、C09 先过专项敏感性复核。C01、C02 保持独立台架。只有在同一输入、多档步长、反例和留出测试同时支持时才合入内核修改。",
            "Start with boundaries and observables for C03, C04 and C06. Resolve the sensitivities of C05, C07, C08 and C09 first. Keep C01 and C02 on separate rigs. Merge kernel changes only after matched-input, step-size, negative-control and holdout tests agree.")),
    ]
    yield "solver", t("求解器改造","Solver changes"), t(
        "先确认边界条件和测量方式能排除哪些解释，再决定需要改哪一层。配置、适配器和内核建议都附有可检查的回归目标。",
        "Check which explanations the boundaries and measurements can exclude before changing the solver. Configuration, adapter and kernel proposals each have a regression target."), notes
    first = table(t(["案例","首个补测","主要限制","建议通道数"],["Case","First test","Limitation","Signals"]),
        ((link(k,"#"+k+"-5"),plain(c["decision"]["first_test"]),plain(c["decision"]["blocker"]),len(c["channels"])) for k,c in by_id.items()))
    signals = table(t(["案例","信号与单位","仪器","建议最低 Hz","计算与方向"],["Case","Signal and unit","Instrument","Min Hz","Definition and sign"]),
        ((link(k,"#"+k+"-5"),code(x["key"])+"<br>"+plain(x["label"])+" · "+plain(x["unit"]),plain(x["instrument"]),x["proposed_min_hz"],plain(x["definition"]))
         for k,c in by_id.items() for x in c["channels"]))
    yield "lab", t("采集与标定","Calibration"), t(
        "先指定待解释的响应。比较路线可先看几何、时钟和净空。要预测力，须同时约束驱动、材料与传感器。",
        "Choose the response before fitting. Geometry, time and clearance can support route comparisons. Predicting load also needs actuation, material and sensor constraints."), [
        (t("每案先测什么","First measurements"),first),
        (t("先查可辨识性","Identifiability"),t(
            "C03 的质量和刚度同比改变时，轮廓几乎不变而合力相差约四倍。C02 的两组压痕只差 0.00143 mm，力却接近相差一倍。给参数加独立称量、力或扭矩约束。可观测量只支持参数组合时，报告组合和区间。",
            "C03 shows nearly identical outlines with a fourfold force span under joint mass and stiffness scaling. C02 dents can differ by just 0.00143 mm while force differs nearly twofold. Add independent mass, force or torque constraints. Report identifiable combinations and intervals when individual parameters remain ambiguous.")),
        (t("采集口径","Signal definitions"),join(
            t("以下采样率是采集建议。立体视觉、力传感器和驱动器共用触发或记录时钟偏差。区分播放时间、源仿真秒和台架秒。四指与三柱分别展开，原九案共 60 个信号定义和 69 路标量。",
              "These sampling rates guide acquisition. Trigger cameras, force sensors and drives together or record clock offsets. Separate playback time, source simulation time and rig time. Expanding fingers and posts gives 69 scalar channels from 60 definitions in the first nine cases."), signals)),
        (t("拟合与拒绝","Fitting and rejection"),t(
            "按完整回合划分拟合与留出。冻结分组、阈值、版本、量纲、方向、滤波和误差模型。以测量方差加权位移、力和事件时差。对不可辨识、峰值漏采、控制组意外通过、单一速度过拟合或留出超限分别记录拒绝原因。",
            "Split by whole episodes. Freeze the split, thresholds, versions, units, signs, filters and error model. Weight displacement, load and event timing by measurement variance. Log unidentifiability, missed peaks, spurious control passes, speed-specific fits and holdout failures separately.")),
        (t("采集单与数据","Worksheets and data"),join(
            t("各案可下载带单位、符号、采样率和仪器的信号表与空白观测表。计划和空白表不能作为实测证据。", "Download a signal dictionary with units, signs, sampling rates and sensors, plus an empty observation sheet for each case. Blank forms and plans carry no measurement evidence."),
            table(t(["案例","信号字典","空白观测表","原始协议样板"],["Case","Signals","Blank observations","Original draft limits"]),
                ((link(k,"#"+k+"-5"),link("CSV",f"cases/{k}/signals.{lang}.csv"),link("CSV",f"cases/{k}/observations.csv"),
                  link("JSON",f"runners/newton/cases/{k}/lab/acceptance.template.json") if k in archive.tables else "—") for k in by_id)),
            sources([("中文现场记录单","Original field notes (Chinese)","runners/newton/lab.html"),("采样相位","Sampling phase","evidence/newton/sampling.csv"),("灵敏度对照","Sensitivity pairs","evidence/newton/sensitivity.csv")]))),
        (t("留出结果","Holdout evidence"),join(
            t("C02 螺旋夹具是合成数据，用于测试拟合与留出流程。C06 是旧仿真目标，留出夹力 RMSE 从 3.00 降至 0.075 N，近面率峰差仍约 15 个百分点。C08 远夹类别正确但间隙与力偏差过大。三个结果都没有完成实物确认。",
              "C02 uses synthetic screw data to exercise fitting and holdout logic. C06 targets archived simulation. Held-out force RMSE fell from 3.00 to 0.075 N but the peak area discrepancy remained about 15 percentage points. C08 predicts the far-grip class with excessive gap and force error. All three lack physical validation."),
            sources([("C02 合成","C02 synthetic","runners/newton/evidence/calibration/02s-synthetic/holdout-report.json"),("C06 仿真","C06 simulated","runners/newton/evidence/calibration/06-servo-mesh/holdout-report.json"),("C08 迁移","C08 transfer","evidence/newton/08-transfer.json")])))]
    yield "vv", t("VVUQ 与动力学","VVUQ and dynamics"), t(
        "验证检查方程与数值实现。确认考查在目标用途下与独立实物证据的一致程度。不确定性量化描述结论的可信区间。动力学单独核算。",
        "Verification checks equations and their numerical implementation. Validation compares predictions with independent physical evidence for a stated use. Uncertainty quantification estimates the spread of conclusions. Dynamics has its own checks."), [
        (t("明确用途","Define the use"),t("分别声明路线可行、峰值力、锁持、密封和电连接。外观相近可支持同视角运动对照。承载、泄漏和导通各需独立试验。","Separate claims about route feasibility, peak load, retention, sealing and continuity. Similar imagery supports matched-view motion comparison. Carrying capacity, leakage and continuity need independent tests.")),
        (t("实现验证","Implementation verification"),t("先查单位、初态、符号和自由度。杆做直杆拉伸与悬臂挠度，壳做单轴和弯曲，四面体做体积和刚体运动，流体做静水压力。合力正确时仍要查局部载荷分布。","Check units, initial state, signs and degrees of freedom. Test straight tension and cantilever bending for rods, uniaxial loading and bending for shells, volume and rigid motion for tets and hydrostatics for fluids. Inspect local loads even when resultants agree.")),
        (t("计算验证","Solution verification"),t("冻结材料、接触半径和夹持长度。分别加密网格、减半时间步与增加迭代。比较事件顺序、峰值、最差净空和过阈状态。记录首帧相交、接触容量、逐体溢出和单步跃迁。","Hold material, contact radius and clamped length fixed. Refine the mesh, halve the time step and raise iteration count separately. Compare event order, peaks, minimum clearance and threshold crossings. Log initial overlaps, contact capacity, per-body overflow and single-step jumps.")),
        (t("动力学","Dynamics"),t("选定控制体并扣除夹具质量。以 Δp − ∫ΣF dt 检验冲量闭合，转动用同一参考点核算角动量。并列记录外功、动能、势能、弹性储能和耗散。明确主动边界做功和缺失项。","Define a control volume and tare fixture mass. Check impulse closure with Δp − ∫ΣF dt and angular momentum about a common point. Track external work, kinetic, potential and elastic energy, and dissipation. Account for driven boundaries and missing terms.")),
        (t("采样与相位","Sampling phase"),join(t("用高频轨迹按目标采样率遍历起始相位，比较峰值损失和事件时间偏差。相机帧率不足以约束窄脉冲时，加装力传感器。","Resample high-rate histories at different starting phases to measure peak loss and timing bias. Add force sensors for impulses too short to resolve on video."),link(t("54 条采样检查","54 sampling checks"),"evidence/newton/sampling.csv"))),
        (t("确认与不确定性量化","Validation and uncertainty quantification"),t("实物留出应跨试件、批次、速度或夹距。先估计重复性和仪器误差，再传播材料、几何、边界和时钟相关性。按回合计算极值、分位带和越界频率。把离散偏差与测量噪声分列，避免把连续帧当作独立样本。","Hold out specimens, lots, speeds or grips. Estimate repeatability and sensor error before propagating correlated material, geometry, boundary and timing uncertainties. Compute extrema, quantile bands and exceedance rates per episode. Keep discretization bias separate from measurement noise and preserve frame correlation.")),
        (t("防作弊与 RL","Shortcut checks and RL"),join(t("取消驱动、接触、摩擦或送料，检查原评分能否被空动作利用。训练前冻结观测与动作权限，将真实成功条件与奖励分开。跨随机种子和留出工况报告成功率区间、代价和失效类型。","Disable drive, contact, friction or feed to expose exploitable scoring. Freeze policy observations and actions before training. Separate success conditions from reward. Report success intervals, cost and failure types over seeds and held-out conditions."),
            " · ".join(case_links(by_id,"6"))))]

    steps = [
        (t("文件和范围","Files and scope"),join(
            t("仓库保留协议、运行输入、评分读数、汇总哈希和对照。597 次运行的原始逐步轨迹没有全部随包发布。需要逐步重判时，可按原协议生成新的轨迹。原任务仓库可能要求单独授权。",
              "Protocols, runnable inputs, scored values, hashes and controls are bundled. Full raw trajectories for all 597 runs are omitted. Generate fresh traces from the protocols for step-level rescoring. Source repositories may require separate access."),
            sources([("仓库说明","Repository guide",start),("运行包","Runner","runners/newton/README.md"),("试验索引","Trial index","#ledger"),("统计口径","Study counts","evidence/newton/batch.json")]))),
        (t("字段和单位","Fields and units"),t("记录的主键为案例 ID 和试验 ID。时间为秒。规则和比较表各自保留原始量纲与显示单位。空值表示未记录、未发生或无定义。局部规则如有未通过项，该次即未过。",
          "Use case and trial IDs as keys. Time is in seconds. Rules use native units and comparison tables show their own units. Nulls indicate unavailable, absent or undefined values. A failed gate fails the local trial.")),
        (t("无需 GPU 的检查","CPU-only checks"),join(
            t("在仓库根目录运行。检查双语记录、冻结 Schema、生成文件、路径、哈希和每条局部规则。","Run at repository root to verify both editions, frozen schemas, generated files, paths, hashes and every local rule."),
            "```shell\npython -m pip install -r requirements.txt\npython tools/check.py\npython -m unittest discover -s tests\n```")),
        (t("从新轨迹复判","Rescore a fresh trace"),join(
            t("在独立的 Python 3.12 环境安装运行包依赖。C02 啮合台架默认 CPU。复跑既要检查总判定，也要保留失败子项和波动。","Install runner dependencies in a separate Python 3.12 environment. The C02 thread rig defaults to CPU. Record changed individual rules and metric spread alongside the overall verdict."),
            "```shell\npython -m pip install -r runners/newton/requirements-lock.txt\npython runners/newton/cases/C02/run_newton.py --protocol 02s-stop --variant nominal --out work/C02\npython runners/newton/cases/C02/score.py work/C02 --out work/C02/rescore.json\n```")),
        (t("九案抽查","Nine reruns"),join(
            t("使用仓库内的启动和评分入口，每案一条。九条总判定一致。C01 的开向行程和 C06 的有向面积比触发情况有变化。它们与 597 条历史记录分开统计。","The packaged runner and scorer were exercised once per case. All nine verdicts matched. Individual rules changed for opening travel in C01 and signed area ratio in C06. These runs are separate from the 597 historical records."),
            table(t(["案例","试验","总判定","完全相同的指标字段","变化的判据"],["Case","Trial","Verdict","Exactly matching fields","Changed rules"]),
            ((link(k,"#"+k+"-7"), code(r["baseline"]), t("通过","Pass") if r["new"]=="pass" else t("未过","Fail"),
              f'{r["unchanged_fields"]} / {len(r["metrics"])}', " · ".join(sorted(set(r["baseline_failed"]) ^ set(r["failed"]))) or "—") for k,r in archive.repeats.items())),
            link(t("复跑证据","Rerun evidence"),"evidence/newton/reproduction.json"))),
        (t("更新目录","Refresh catalog"),join(t("同时编辑两份结构化记录，再生成报告、Schema 和静态页。","Edit both case records and regenerate reports, schemas and static pages."),"```shell\npython tools/build.py\npython tools/check.py\n```")),
        (t("开发快照与诊断","Development snapshots and diagnostics"),join(
            t("8b0e6e96 与正式版同判 14/16，9aa5cb0a 同判 15/16，后者另查 4 项均同判。02c-b 在后者越界数从 3 变为 0。快照抽查不能外推给全部工况。52 次动壁插桩诊断与 3 次排除记录单列。",
              "Compared with the release, 8b0e6e96 matched 14 of 16 verdicts and 9aa5cb0a matched 15 of 16 plus four additional runs. In 02c-b, escapes fell from three to zero on the latter snapshot. Results cover only these checks. The wall diagnostic ledger separates 52 instrumented trials and three exclusions."),
            sources([("8b0e6e96","8b0e6e96","evidence/newton/dev.json"),("9aa5cb0a","9aa5cb0a","evidence/newton/recent.json"),("动壁诊断","Wall diagnostics","evidence/newton/coupling-diagnostics.csv")]))),
    ]
    yield "repro", t("运行与复核","Reproduction"), t("只读报告、检查归档和重新求解是三种不同用途。阅读不需要安装软件。","Read the reports offline, audit the archived results or run new simulations. Reading needs only a browser."), steps
    yield "standard", t("案例提交规范","Case standard"), t(
        "每个案例都必须同时提供中文和英文技术报告、JSON Schema 与结构化实例。缺少任一版本即不完整。","Every case must include Chinese and English technical reports, JSON Schemas and structured records. Both editions are mandatory."), [
        (t("六个必备文件","Six required files"),join(
            "```text\ncases/Cxx/\n  REPORT.zh.md             REPORT.en.md\n  case.zh.schema.json      case.en.schema.json\n  case.zh.json             case.en.json\n```",
            sources([("中文规范","Chinese guide","CONTRIBUTING.zh.md"),("英文规范","English guide","CONTRIBUTING.md"),("通用 Schema","General schema",f"schema/case.{lang}.schema.json"),("目录与 SHA-256","Catalog and SHA-256","schema/catalog.json")]))),
        (t("六段内容","Six sections"), t(
            "任务与边界、实体和状态、物理过程、交互阶段和力、标定、验收。验收覆盖任务、VVUQ 与动力学、防作弊、标定依据、成功失败机理和强化学习。写清实物、仿真、合成与计划的证据边界。",
            "Cover the task and boundaries, entities and state, physics, stages and forces, calibration, and acceptance. Acceptance includes feasibility, VVUQ and dynamics, shortcuts, calibration basis, failure mechanisms and RL. Label physical, simulation, synthetic and planned evidence.")),
        (t("引擎证据级别","Engine evidence levels"),table(["ID",t("含义","Meaning")],[(code(key),t(*value)) for key,value in ENGINES.items()])),
        (t("新增案例","Add a case"), join(
            t("脚本仅搭建双语字段。填写两份记录、加入证据并通过检查后再提交。","The scaffold creates both field sets. Complete the records, add supporting evidence and pass the checks before submitting."),
            "```shell\npython tools/new_case.py C11 --scenario example-process --source-id EX-11\npython tools/build.py\npython tools/check.py\n```",link(t("阅读完整规范","Read the full standard"), REPO+"/blob/main/"+methods)))]
