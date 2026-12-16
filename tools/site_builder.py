"""Render a static bilingual catalog. The only browser dependencies are local."""
import markdown
import re
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from bs4 import BeautifulSoup
from markupsafe import Markup

from common import ROOT, REPO, PRIORITY, CLASSES, VERDICT, translator, encode, playable
from reports import case_sections
from film import timeline, subtitles
from methods import method_sections

NAV = {
    "C01": ("旅行包拉链与放瓶", "Bag zipper and bottle"),
    "C02": ("双手开盖、倒液与复盖", "Open, pour, recap"),
    "C03": ("滑台随行电缆", "Gantry cable"),
    "C04": ("双臂绕三柱布线", "Three-post routing"),
    "C05": ("长线缆压入卡扣", "Cable clip"),
    "C06": ("碳纤维布铺放", "Carbon fabric"),
    "C07": ("O 形圈入外槽", "O-ring installation"),
    "C08": ("软管套双倒刺", "Hose on barbs"),
    "C09": ("柔性排线插装", "Flat cable insertion"),
    "C10": ("Stone 双腕撑托装盒", "Stone tray packing"),
}
SHORT = {
    "1": ("任务", "Task"), "2": ("实体", "Entities"), "3": ("物理", "Physics"),
    "4": ("交互力", "Forces"), "5": ("标定", "Calibration"), "6": ("验收", "Acceptance"),
    "engines": ("引擎", "Engines"), "results": ("数值对照", "Results"),
    "projection": ("逐帧对照", "Frames"), "reproduce": ("复跑", "Rerun"),
    "references": ("来源", "Sources"),
}
COLORS = dict(zip(PRIORITY, "ABC"))
# Group, column, selected rows. All values come from archived comparison cells.
PROFILES = {
    "C01": (3, 2, [0,1,2,3,4,5]),
    "C02": (3, 1, [6,7,8,9,19,20]),
    "C03": (0, 3, [12,4,13,9,10]),
    "C04": (0, 1, [2,3,4,5,6,7]),
    "C05": (1, 1, [0,1,2,3,10]),
    "C06": (0, 0, [0,2,3,6,8,9]),
    "C07": (0, 2, [0,2,3,4,5]),
    "C08": (0, 0, [3,4,5,6,7,8]),
    "C09": (1, 1, [0,1,3,4,6,7]),
}
DETAILS = {
    "C01": ("回锁计数未涵盖齿体相交，结合几何复查再判定。", "Lock counts omit tooth overlap. Review the geometric audit as well."),
    "C02": ("延长组为 0.8 s。比较相同载荷下的时间步变化。", "Extended runs span 0.8 s. Compare steps at matched load."),
    "C03": ("质量与刚度同比变化时，最低点路径几乎重合，合力仍可相差约四倍。", "Proportional mass and stiffness changes preserve a similar path while the resultant changes by a factor of four."),
    "C04": ("仅显示中柱在 6.5–7 s 的平均合力。详表包含另外两柱。", "Only the center post is shown for 6.5–7 s. The tables include the other two posts."),
    "C05": ("重排初态显著改变远端冲击。比较行也有步长变化，不能据此单独标定材料。", "Assembly strongly affects remote impact. Steps vary across rows, limiting material identification."),
    "C06": ("去掉指面摩擦仍可得到相近的终态面积，需同时看夹力和中区铺放时刻。", "Frictionless fingers give similar final area. Include grip force and center timing."),
    "C07": ("负余量表示低于槽的下沿。相同接触厚度在不同时间步下可能翻转。", "Negative margin falls below the groove edge. Even at fixed contact thickness the sign can change with time step."),
    "C08": ("μ=0.16 时两个夹点都能推到位，无法解释远夹失效。", "Both grips seat at μ=0.16. This misses the far-grip failure."),
    "C09": ("以相同的指垫回拉量比较开盖和合盖。退量不能证明电连接。", "Compare open and closed latches at matched pad pull. Retreat cannot establish continuity."),
}


def chart(cid, archive, lang):
    t = translator(lang)
    group, col, rows = PROFILES[cid]
    section = archive.tables[cid][group]
    title = section["columns"][col]["label"][lang]
    if cid=="C04":
        title = t("中柱保持窗平均合力 / N", "Mean center-post load during hold / N")
    data = []
    for i in rows:
        r = section["rows"][i]
        trial = archive.ledger[r["id"]]
        display = r["display"][col].split(" / ")[1 if cid=="C04" else 0]
        value = float(display.replace("−","-"))
        data.append({"trial":r["id"],"name":r["condition"][lang],"value":value,
                     "display":display,"hz":trial["hz"]})
    a = min(0, min(x["value"] for x in data))
    b = max(0, max(x["value"] for x in data))
    span = b-a or 1
    for x in data:
        x["left"] = round((min(x["value"],0)-a)/span*100,4)
        x["width"] = round(abs(x["value"])/span*100,4)
    return dict(title=title, note=t(*DETAILS[cid]), rows=data, zero=round(-a/span*100,4))


def html(md, lang, wide=False):
    raw = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"])
    soup = BeautifulSoup(raw, "html.parser")
    for table in soup.find_all("table"):
        wrap = soup.new_tag("div", attrs={"class": "tbl wide" if wide else "tbl", "tabindex":"0",
                            "role":"region", "aria-label": "数据表" if lang == "zh" else "Data table"})
        table.wrap(wrap)
        for th in table.select("th"):
            th["scope"]="col"
    for image in soup.select("img"):
        image["loading"] = "lazy"
        image["decoding"] = "async"
    return Markup(str(soup))


def web_files(pairs, archive):
    env = Environment(loader=FileSystemLoader(ROOT/"web"),autoescape=True,
                      undefined=StrictUndefined,trim_blocks=True,lstrip_blocks=True)
    page = env.get_template("page.jinja")
    files = {}
    # Ordinary local scripts also work when the catalog is opened with file://.
    files["web/data/trials.js"] = "window.Real2simTrials=" + encode(list(archive.ledger.values()), compact=True).strip() + ";\n"
    for key, views in archive.projections.items():
        small = [{k:r[k] for k in ("label","run","w","h","xy","clock","shown","total","csv")} for r in views]
        files[f"web/data/{key}.js"] = f'window.Real2simPlots["{key}"]=' + encode(small, compact=True).strip() + ";\n"
    for lang, name in (("zh","index.html"),("en","en.html")):
        t = translator(lang)
        entries = []
        engines = {}
        for cid,pair in pairs.items():
            c = pair[lang]
            def engine_tokens(e):
                return [e["engine"], e["version"], *e["components"]]
            tags = [p["title"] for p in pair.values()] + [c["scenario"], c["source_id"]]
            for p in pair.values():
                for x in p["entities"]:
                    tags.extend([x["name"], x["class"], *CLASSES[x["class"]]])
            labels = []
            for e in c["engines"]:
                tags.extend(engine_tokens(e))
                if e["status"]=="planned":
                    continue
                labels.append(e["engine"]+" "+e["version"])
                if "Warp PBF" in e["components"]:
                    labels.append("Warp PBF")
            labels = list(dict.fromkeys(labels))
            groups = list(dict.fromkeys([e["engine"] for e in c["engines"] if e["status"]!="planned"]))
            if "Warp PBF" in labels:
                groups.append("Warp PBF")
            for g in groups:
                engines[g] = engines.get(g,0)+1
            sections = []
            for key, title, body in case_sections(c,archive,web=True):
                label = t(*SHORT[key]) if key in SHORT else title
                suffix = {"reproduce":"7","references":"8"}.get(key,key)
                sections.append(dict(key=key, target=cid+"-"+suffix, label=label, title=title,
                                     content=html(body,lang,key=="results")))
            priority = c["decision"]["priority"]
            film = timeline(c) if playable(c["video"]) else None
            if film:
                files[f"evidence/video/{cid}.{lang}.vtt"] = subtitles(film)
            entries.append(dict(c=c, id=cid, short=t(*NAV[cid]) if cid in NAV else c["title"],
                                film=film,
                                labels=labels, engines=groups, tags=" ".join(tags), sections=sections,
                                rank=priority, badge=COLORS[priority], group=t(*PRIORITY[priority]),
                                chart=chart(cid,archive,lang) if cid in PROFILES else None,
                                archived=cid in archive.trials))
        guides = []
        for key, title, intro, sections in method_sections(lang, archive, entries):
            guides.append(dict(key=key,title=title,intro=html(intro,lang),
                               sections=[dict(title=head,target=f"{key}-{i}",content=html(text,lang))
                                         for i,(head,text) in enumerate(sections,1)]))
        files[name] = page.render(lang=lang,t=t,other=t("en.html","index.html"),repo=REPO,
                                  entries=entries, guides=guides, batch=archive.batch,
                                  engines=engines, filters={k:t(*v) for k,v in PRIORITY.items()},
                                  verdicts={k:t(*v) for k,v in VERDICT.items()},
                                  trial_solvers=sorted({r["engine"] for r in archive.ledger.values()})) + "\n"
    return files
