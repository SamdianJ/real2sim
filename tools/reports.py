"""One rendering of the six case sections for GitHub and the website."""
from html import escape

from common import CLASSES, ENGINES, PRIORITY, VERDICT, translator, playable, parse


def plain(value):
    return (escape(str(value), quote=False).replace("|", "&#124;").replace("*", "&#42;")
            .replace("\n", " ").replace("`", "&#96;").replace("[", "&#91;").replace("]", "&#93;"))


def code(value):
    return f"`{plain(value)}`"


def table(headers, rows):
    def line(row):
        return "| " + " | ".join(str(v) for v in row) + " |"
    return "\n".join([line(headers), line(["---"] * len(headers)), *(line(row) for row in rows)])


def join(*pieces):
    return "\n\n".join(x for x in pieces if x)


def labelled(label, text):
    return f"**{label}**　{plain(text)}"


def link(label, url):
    return f"[{plain(label)}]({url})"


def number(n):
    return "—" if n is None else f"{n:.7g}"


def case_sections(c, archive, *, web=False):
    """Yield a stable URL suffix, localized title and Markdown for each section."""
    cid, lang = c["id"], c["language"]
    t = translator(lang)
    folder = "" if web else "../../"
    def source(label, url):
        return link(label, url if url.startswith("https://") else folder + url)
    ver = lambda v: t(*VERDICT[v])
    task, d = c["task"], c["decision"]
    is_first = cid in archive.tables
    s = c["status"]
    safety = t(
        "本批只含仿真证据。实物确认尚无结论，未获专家签核，未训练或评估 RL 策略。通过与未过均针对局部协议，对照组可预期未过。",
        "This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail."
    ) if is_first else t(
        f"实物确认 {s['physical_validation']}，实物样本 {s['real_samples']}，RL {s['rl']}。",
        f"Physical validation {s['physical_validation']}, real samples {s['real_samples']}, RL {s['rl']}."
    )
    yield "summary", t("结论与适用范围", "Finding and scope"), join(
        f"**{t(*PRIORITY[d['priority']])}**　{plain(d['native'])}",
        labelled(t("关键证据", "Key evidence"), d["witness"]),
        labelled(t("当前限制", "Current limitation"), d["blocker"]),
        labelled(t("首个补测", "First measurement"), d["first_test"]),
        "> " + safety,
    )
    video = c["video"]
    picture = ""
    if video:
        text = t("原仿真关键帧", "Archived simulation keyframes") if video["kind"] == "archived_simulation" else t("实物关键帧", "Physical recording")
        picture = join("!" + source(text, video["thumbnail"]),
                       " · ".join([source(t("原片", "Video source"), video["source"]),
                                   source(t("帧时钟表", "Frame clock"), video["clock"]),
                                   f'{video["duration_s"]:g} s', f'{video["fps"]:g} fps',
                                   t("原仓库可能需要权限", "Source access may be restricted") if video["source"].startswith("https://") else t("仓库内成片", "Included video")]),
                       plain(video["clock_scope"]))
        if playable(video):
            picture += "\n\n" + " · ".join([
                source(t("中文阶段字幕","Chinese stage subtitles"), f"evidence/video/{cid}.zh.vtt"),
                source(t("英文阶段字幕","English stage subtitles"), f"evidence/video/{cid}.en.vtt"),
            ])
    yield "1", t("1 任务", "1 Task"), join(
        plain(task["description"]), labelled(t("初态", "Initial conditions"), task["initial"]),
        labelled(t("边界与驱动", "Boundary and actuation"), task["boundary"]), picture)
    yield "2", t("2 实体和状态", "2 Entities and state"), table(
        t(["实体与状态", "归类", "标准件、图纸、材料和未知量"], ["Entity and state", "Class", "Standardization, drawings, material and unknowns"]),
        ((f'**{plain(x["name"])}**<br>{plain(x["state"])}', t(*CLASSES[x["class"]]),
          "<br>".join([labelled(t("建模", "Model"), x["standardization"] + " " + x["geometry_evidence"]),
                       labelled(t("物理", "Physics"), x["material_hypothesis"]),
                       labelled(t("待查", "Open"), x["unresolved"])])) for x in c["entities"]))
    physics = c["physics"]
    plan = table(t(["层级", "位置", "拟修改内容", "回归要求"], ["Layer", "Target", "Proposed change", "Regression check"]),
                 ([plain(x[k]) for k in ("layer", "target", "change", "regression")] for x in c["solver_plan"])) if c["solver_plan"] else ""
    yield "3", t("3 物理过程与响应", "3 Physics and response"), join(
        labelled(t("动作、受力与响应", "Action, loads and response"), physics["behavior"]),
        labelled(t("建模方式", "Model"), physics["proposed_model"]),
        labelled(t("范围外的影响", "Omitted effects"), physics["omissions"]),
        "### " + t("求解器改造建议", "Proposed solver work") if plan else "", plan)
    def time(x):
        return "–".join(f"{v:g}" for v in x) + " s" if x else t("事件触发", "Event-based")
    yield "4", t("4 交互阶段与力", "4 Interaction stages and forces"), table(
        t(["阶段与源时钟", "动作", "交互力", "预期响应与读数"], ["Stage and source clock", "Command", "Interaction force", "Expected response and readout"]),
        ((f'**{plain(x["phase"])}**<br>{time(x["window_s"])}', plain(x["command"]), plain(x["interaction_force"]),
          plain(x["expected_response"]) + "<br>" + plain(x["readout"])) for x in c["stages"]))
    yield "5", t("5 标定与拒绝条件", "5 Calibration and rejection"), join(
        table(t(["参数与单位", "先验与待解释响应", "视频约束", "补充激励", "拒绝条件"],
                ["Parameter and units", "Prior and response", "Video constraint", "Additional excitation", "Reject if"]),
              ((f'**{plain(x["parameter"])}**<br>{plain(x["unit"])}',
                plain(x["prior_source"]) + "<br>" + plain(x["response"]), plain(x["video_constraint"]),
                plain(x["additional_test"]), plain(x["reject_if"])) for x in c["calibration"])),
        "### " + t("建议采集信号", "Proposed acquisition channels"),
        t("下限用于规划采集。现场需依据传感器带宽、抗混叠和同步试验确定实际采样率。",
          "Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks."),
        table(t(["信号", "单位", "建议最低 Hz", "仪器", "方向与计算口径"],
                ["Signal", "Unit", "Min Hz", "Instrument", "Sign and definition"]),
              ((plain(x["label"])+"<br>"+code(x["key"]), plain(x["unit"]), x["proposed_min_hz"],
                plain(x["instrument"]), plain(x["definition"])) for x in c["channels"])))
    a = c["acceptance"]
    yield "6", t("6 任务验收", "6 Acceptance criteria"), join(
        "### 6.1 " + t("任务可行性", "Task feasibility"), plain(a["task"]),
        "### 6.2 " + t("物理 VVUQ 与动力学", "Physical VVUQ and dynamics"),
        table(t(["维度", "检验方法"], ["Dimension", "Check"]),
              [(t("验证 · Verification", "Verification"), plain(a["physics"]["verification"])),
               (t("确认 · Validation", "Validation"), plain(a["physics"]["validation"])),
               (t("不确定性量化 · Uncertainty Quantification", "Uncertainty Quantification"), plain(a["physics"]["uncertainty_quantification"])),
               (t("动力学", "Dynamics"), plain(a["physics"]["dynamics"]))]),
        "### 6.3 " + t("防作弊", "Shortcut detection"),
        table(t(["潜在捷径", "独立复核"], ["Potential shortcut", "Independent check"]),
              ((plain(x["path"]), plain(x["check"])) for x in a["anti_cheat"])),
        "### 6.4 " + t("标定依据与专家复核", "Calibration basis and expert review"), plain(a["calibration"]),
        "### 6.5 " + t("成功和失败机理", "Success and failure mechanisms"),
        *(labelled(t(zh, en), a["mechanisms"][key]) for key, zh, en in [
            ("success", "成功", "Success"), ("failure", "失败", "Failure"), ("counterfactual", "反事实", "Counterfactual")]),
        "### 6.6 " + t("强化学习有效性", "RL effectiveness"),
        *(labelled(t(zh, en), a["rl"][key]) for key, zh, en in [
            ("status", "状态", "Status"), ("observation", "观测", "Observations"), ("action", "动作", "Actions"),
            ("reward_constraints", "奖励与硬约束", "Reward and constraints"), ("evaluation", "评估", "Evaluation")]))
    evidence = {e["id"]:e for e in c["evidence"]}
    def engine_row(e):
        refs = " · ".join(source(evidence[i]["label"], evidence[i]["href"]) for i in e["evidence_ids"])
        return (f'**{plain(e["engine"])}** {plain(e["version"])}<br>' + " · ".join(plain(comp) for comp in e["components"]),
                t(*ENGINES[e["status"]]) + "<br>" + plain(e["scope"]),
                plain(e["result"]), plain(e["local_changes"]), refs or "—")
    yield "engines", t("引擎适配与已做改动", "Engine coverage and implemented changes"), join(
        table(t(["引擎与组件", "证据级别与范围", "结果", "本地处理和限制", "证据"],
                ["Engine and components", "Evidence and scope", "Outcome", "Local changes and limits", "Sources"]),
              (engine_row(x) for x in c["engines"])),
        t("各引擎的驱动、自由度、控制组和判据有差异。请在同一协议内比较。", "Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol."))
    if is_first:
        trials = archive.trials[cid]
        n = len(trials)
        passed = sum(v["verdict"]=="pass" for v in trials)
        groups = []
        for section in archive.tables[cid]:
            rows = []
            for x in section["rows"]:
                r = archive.ledger[x["id"]]
                rows.append([plain(x["condition"][lang])+"<br>"+code(r["id"]),
                             f'{r["hz"] or "—"} / {r["iterations"] or "—"}', ver(r["verdict"]),
                             *[plain(v) for v in x["display"]]])
            groups.append(join("### " + plain(section["title"][lang]),
                               table([t("工况与试验 ID", "Condition and ID"), t("Hz / 迭代", "Hz / iter."), t("局部", "Local"),
                                      *(plain(k["label"][lang]) for k in section["columns"])], rows),
                               plain(section["caption"][lang])))
        yield "results", t("Newton 数值对照", "Newton comparisons"), join(
            t(f"共 {n} 条，{passed} 条局部通过，{n-passed} 条未过。以下为选定对照。横杠表示未记录或未发生。通过数包含重复试验与控制组，不代表成功率。",
              f"Of {n} records, {passed} passed local gates and {n-passed} failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success."),
            source(t("查看本案全部试验和判据", "All case trials and rules"), f"evidence/newton/{cid}.json"), *groups)
        variants = archive.projections[cid]
        dec = variants[0]["decoded"]
        def projection_row(x):
            data = x["decoded"]
            ref, candidate = data["statistics"][0]["reference"], data["statistics"][0]["candidate"]
            return (plain(x["label"][lang])+"<br>"+code(x["run"]), f'{x["rmse_px"]:.3f}', f'{x["rmse_mm"]:.3f}',
                    f'{ref["rmse"]:.3f}', f'{candidate["rmse"]:.3f}', str(candidate["n"]),
                    source(t("投影", "Projection"), x["csv"])+" · "+source(t("像素", "Pixels"), data["csv"]))
        yield "projection", t("视频、投影与误差", "Video and projection errors"), join(
            plain(video["projection_scope"]),
            t("投影和空间 RMSE 衡量旧仿真与试算对应点的差异。图像两列分别将原模型和试算模型的特征与成片解码值比较，采用默认检测规则。帧数为有效特征样本数。不同列的统计对象不同。",
              "Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets."),
            labelled(t("图像特征", "Image feature"), dec["feature"][lang]+" · "+dec["unit"]),
            table([t("工况", "Condition"), t("投影 / px", "Projection / px"), t("空间 / mm", "Spatial / mm"),
                   t("原片特征", "Reference feature")+" / "+dec["unit"], t("试算特征", "Trial feature")+" / "+dec["unit"], t("帧数", "Frames"), "CSV"],
                  [projection_row(x) for x in variants]), plain(dec["scope"][lang]))
        rerun = archive.repeats[cid]
        old = archive.ledger[rerun["baseline"]]
        changes = sorted(set(rerun["failed"]) ^ set(rerun["baseline_failed"]))
        note = (t("判定发生变化的子项", "Rules with a changed verdict") + "　" + ", ".join(map(code, changes))
                if changes else t("各失败项与归档一致。", "The same individual rules failed in both runs."))
        output = f"work/{cid}"
        commands = (f"python runners/newton/cases/{cid}/run_newton.py --protocol {rerun['protocol']} --variant {rerun['variant']} --out {output}\n"
                    f"python runners/newton/cases/{cid}/score.py {output} --out {output}/rescore.json")
        yield "reproduce", t("复跑与离线重判", "Rerun and independent rescoring"), join(
            t("从仓库根目录使用 Newton 运行包的环境执行。每次使用新目录。未通过局部判据时检查输出及退出码。",
              "Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails."),
            "```shell\n"+commands+"\n```",
            code(rerun["baseline"])+" · "+ver(rerun["old"])+" → "+ver(rerun["new"])+" · "+note,
            table(t(["指标", "归档", "复跑"], ["Metric", "Archive", "Rerun"]),
                  ((code(k), number(old["metrics"][k]), number(rerun["metrics"][k])) for k in rerun["sample_keys"])),
            source(t("复跑的指标与哈希", "Rerun metrics and hashes"), "evidence/newton/reproduction.json") + " · " +
            t("新增复跑单独计数。相同总判定允许逐项差异。", "Reruns are counted separately. Identical verdicts can hide metric differences."))
    elif cid == "C10" and c["batch"] == "stone":
        protocol = parse(c["protocols"][0]["href"])
        clips = parse(evidence["media"]["href"])["clips"]
        metrics = parse(evidence["rl"]["href"])["metrics"]
        guide = "runners/stone/" + t("README.zh.md", "README.md")
        def clip_links(name):
            row = clips[name]
            return " · ".join(source(label, row[key]) for key, label in (
                ("source", "MP4"), ("thumbnail", t("关键帧", "Still")), ("clock", "CSV")))
        def trial(x):
            label = x["id"]
            status = x["gym_outcome"] + (" · " + t("截断", "cut") if x["demonstration_cut"] else "")
            return (code(label), x["steps"], number(x["duration_s"]), x["packed"],
                    source(x["outcome"], x["result"]), status,
                    source(f'{x["peak_balance_residual_N"]*1000:.3f}', x["balance"]))
        corner = clips["corner"]["simulations"]
        old, new = (corner[key]["crossings"]["40"][3] for key in ("old", "new"))
        yield "results", t("轨迹、对照与策略评估", "Rollouts, controls and policy evaluation"), join(
            t("五条参考共享模型和初态。最后一列为独立 XML 重算的单轴等效力残差峰值。点击事件和残差查看原记录。",
              "The five references share a model and initial state. The last column shows peak per-axis equivalent force residuals from independent XML integration. Events and residuals link to the records."),
            table(t(["轨迹", "步数", "时长 / s", "合格盒数", "事件", "Gym 末态", "残差 / mN"],
                    ["Trace", "Steps", "Time / s", "Accepted", "Event", "Gym status", "Residual / mN"]),
                  map(trial, protocol["references"])),
            "### " + t("斜折翼如何改变展开顺序", "How gussets change the opening sequence"),
            t(f"匹配短端约 40° 的时刻，旧四板模型的长边为 {old:.1f}°，带斜折翼的模型为 {new:.1f}°。两版腕动作不同，画面只比较响应。左右源时钟分别保存在 CSV 中。",
              f"At a short-end angle near 40°, the long wall is at {old:.1f}° with four panels and {new:.1f}° with gussets. Wrist commands differ, so compare responses only. The CSV retains both source clocks."),
            "!" + source(t("短端折角匹配的角部特写", "Corner at matched end angle"), clips["corner"]["thumbnail"]),
            clip_links("corner"),
            "### " + t("只改腕动作的对照", "Intervening on wrist commands"),
            t("左为原轨，右为对照。每帧推进一个 40 ms 控制窗，按 10 fps 慢放。掉落原轨在越桌后定格，右侧再运行 2 s。CSV 标出定格帧。",
              "The original runs on the left and the control on the right. Each frame advances 40 ms at 10 fps playback. The drop freezes at off-table termination while its control continues for 2 s. Held frames are flagged in the CSV."),
            table(t(["原轨", "动作修改", "仿真对照与读数"], ["Trace", "Command edit", "Simulation and readings"]),
                  ((source(name, f"evidence/stone/{name}-controls.json"), code(protocol["controls"][name]), clip_links(name))
                   for name in ("tip", "bridge", "drop"))),
            "### " + t("双腕撑开子任务", "Two-handed opening subtask"),
            table(t(["策略", "成功", "越界", "其他失败", "平均回报"], ["Policy", "Success", "Invalid", "Other misses", "Mean return"]),
                  ((label, f'{m["success"]}/{m["episodes"]}', m["invalid"], m["clean_miss"], f'{m["mean_return"]:.3f}')
                   for key, label in [("policy", t("拟合 Q 迭代", "Fitted Q iteration")), ("blind", t("固定动作", "Fixed pair")), ("random", t("随机动作", "Random"))]
                   for m in [metrics[key]])),
            t("脚本接近后只学习深度和跟随弧长。开盘验收要求松手后空盘持续自立至少 0.5 s。六盒主片由参考控制器生成。",
              "After a scripted approach the policy learns depth and arc length. The empty tray must remain open for at least 0.5 s after release. The six-carton film uses a reference controller."))
        yield "reproduce", t("从初态复现", "Reproduce from reset"), join(
            source(t("安装、训练与复现指南", "Setup, training and replay"), guide) + " · " +
            source(t("五次复跑与四组动作干预", "Five reruns and four interventions"), evidence["reruns"]["href"]),
            t("使用独立的 Python 3.14 环境，从仓库根目录运行。每次复算指定新输出目录。只回放腕动作，不读入物体状态。",
              "Use a dedicated Python 3.14 environment at the repository root. Choose a new output folder for each integration. Replay wrist commands only, without loading object states."),
            "```shell\ncd runners/stone\npython -m pip install -r requirements.txt\n" +
            "\n".join(protocol["reproduction"][:3]) + "\n```",
            plain(video["projection_scope"]))
    protocols = " · ".join(source(x["id"], x["href"]) for x in c["protocols"])
    yield "references", t("协议与证据索引", "Protocols and evidence"), join(
        protocols,
        table(t(["证据", "说明"], ["Evidence", "Scope"]),
              ((source(e["label"], e["href"]), plain(e["note"])) for e in c["evidence"])),
        t("实测或专家核准须另存证据。方法资料只用于设计试验。", "Physical measurements and expert approval require separate records. Method references inform test design."))


def report(case, archive):
    lang, cid = case["language"], case["id"]
    t = translator(lang)
    header = f'# {cid} · {plain(case["title"])}'
    label = t("技术报告", "Technical report")
    links = " · ".join([label + " v" + case["version"], link(t("English", "中文"), t("REPORT.en.md", "REPORT.zh.md")),
                        link("JSON Schema", f"case.{lang}.schema.json"),
                        link(t("结构化记录", "Case record"), f"case.{lang}.json"),
                        link(t("案例目录", "Catalog"), "../../" + t("README.zh.md", "README.md"))])
    return join(header, links, *(join("## "+title, body) for _, title, body in case_sections(case, archive))) + "\n"
