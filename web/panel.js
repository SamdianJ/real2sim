"use strict";
(() => {
  const $ = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const lang = document.documentElement.lang.startsWith("zh") ? "zh" : "en";
  const t = (zh, en) => lang === "zh" ? zh : en;
  const db = window.Real2simTrials;
  const index = new Map(db.map(r => [r.id, r]));
  const other = $("#lang").getAttribute("href");
  const modal = $("#detail");
  const rows = all(".case-row");
  const pageSize = 25;
  const labels = {pass:t("通过","Pass"), fail:t("未过","Fail"), inconclusive:t("证据不足","Inconclusive")};
  const words = query => query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const esc = v => String(v ?? "—").replace(/[&<>"']/g, ch =>
    ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[ch]));
  function fmt(v) {
    if (Array.isArray(v)) return v.map(fmt).join(" / ");
    if (typeof v === "number") return String(+v.toPrecision(7));
    return esc(v && typeof v === "object" ? JSON.stringify(v) : v);
  }
  function chip(v) {
    return '<span class="mark '+(v==="pass" || v==="fail" ? v : "quiet")+'">'+esc(labels[v] ?? v)+'</span>';
  }
  let current = "";
  let priority = "all";
  let page = 0;

  function find() {
    const terms = words($("#query").value);
    const engine = $("#engine").value;
    let n = 0;
    for (const row of rows) {
      const haystack = (row.textContent + " " + row.dataset.tags).toLowerCase();
      const hit = (priority === "all" || row.dataset.rank === priority) &&
        (!engine || row.dataset.engines.split("|").includes(engine)) &&
        terms.every(v => haystack.includes(v));
      row.hidden = !hit;
      if (hit) ++n;
    }
    $("#visible-cases").textContent = n+" / "+rows.length+t(" 项"," cases");
    $("#zero").hidden = n !== 0;
  }
  for (const btn of all(".filter button")) {
    btn.onclick = () => {
      priority = btn.dataset.rank;
      all(".filter button").forEach(b => b.setAttribute("aria-pressed", String(b === btn)));
      find();
    };
  }
  $("#query").oninput = find;
  $("#engine").onchange = find;
  $("#reset").onclick = () => {
    $("#engine").value = $("#query").value = "";
    $(".filter button").click();
  };

  const controls = ["#scene","#verdict","#finder","#solver-filter"];
  const termsById = new Map(db.map(r => [r.id, [r.id, r.case, r.engine, r.protocol, r.variant,
    ...r.failed, ...Object.keys(r.metrics)].join(" ").toLowerCase()]));
  function filter(reset=true) {
    if (reset) page = 0;
    const c = $("#scene").value, v = $("#verdict").value, solver = $("#solver-filter").value;
    const terms = words($("#finder").value);
    const selected = db.filter(r => (!c || r.case === c) && (!v || r.verdict === v) &&
      (!solver || r.engine === solver) && terms.every(x => termsById.get(r.id).includes(x)));
    const pages = Math.max(1, Math.ceil(selected.length / pageSize));
    page = Math.max(0, Math.min(page, pages-1));
    $("#hit-count").textContent = selected.length+" / "+db.length+t(" 次"," trials");
    $("#page-count").textContent = t("第 ","Page ")+(page+1)+" / "+pages+t(" 页","");
    const td = x => "<td>"+x+"</td>";
    $("#results").innerHTML = selected.slice(page*pageSize,(page+1)*pageSize).map(r => "<tr>"+
      td('<a href="#'+esc(r.case)+'">'+esc(r.case)+'</a>')+
      td('<button class="mono" data-trial="'+esc(r.id)+'">'+esc(r.id)+'</button>')+
      td(esc(r.hz)+" / "+esc(r.iterations)) + td(chip(r.verdict)) +
      td(esc(r.failed.length ? r.failed.join(" · ") : (r.reason || "—"))) +
      td(r.rescored_exact ? t("一致","Match") : t("待核","Review"))+"</tr>").join("") ||
      '<tr><td colspan="6">'+t("没有匹配的试验。请清除条件。","No matching trials. Clear the filters.")+'</td></tr>';
    $("#prev").disabled = page === 0;
    $("#next").disabled = page >= pages-1;
    $("#ledger .tbl").scrollTop = 0;
  }
  function clear() {
    controls.forEach(key => $(key).value = "");
  }
  controls.forEach(key => $(key).addEventListener("input", () => filter()));
  $("#prev").onclick = () => { --page; filter(false); $("#ledger-top").scrollIntoView(); };
  $("#next").onclick = () => { ++page; filter(false); $("#ledger-top").scrollIntoView(); };
  $("#clear").onclick = () => { clear(); filter(); };
  const table = (heads, body) => '<div class="tbl" tabindex="0"><table><thead><tr>'+
    heads.map(cell => '<th scope="col">'+esc(cell)+'</th>').join("")+"</tr></thead><tbody>"+
    body.map(row => "<tr>"+row.map(cell => "<td>"+cell+"</td>").join("")+"</tr>").join("")+
    "</tbody></table></div>";

  function trialDialog(id) {
    const r = index.get(id);
    if (!r) return;
    const metadata = r.version_info;
    const rules = r.rules.map(([kind,key,op,bound,result]) =>
      [esc(kind), "<code>"+esc(key)+"</code>", esc(op)+" "+fmt(bound), fmt(r.metrics[key]), chip(result)]);
    const fields = Object.entries(r.metrics).map(([k,v]) => ["<code>"+esc(k)+"</code>",fmt(v)]);
    const provenance = [
      metadata.engine_hash_mismatch && t("早期运行头哈希与推定加载版本不同。","Early run header hash differs from the presumed loaded version."),
      metadata.overflow_saved===false && r.engine==="SolverVBD" &&
        t("未保存通用逐体溢出记录。","Per-body overflow logs were not saved."),
      r.overflow_max && t("检测到逐体溢出。","Per-body overflow detected.")
    ].filter(Boolean).join(" ");
    const path = "#ledger?run="+encodeURIComponent(id);
    $("#d-title").textContent = id;
    $("#d-body").innerHTML = '<div class="row"><b>'+esc(r.case)+" · "+esc(r.engine)+" · "+esc(r.version)+
      "</b><span>"+esc(r.hz)+" Hz · "+esc(r.iterations)+t(" 次迭代"," iterations")+" · "+
      esc(r.duration_s)+" s</span>"+chip(r.verdict)+"</div>"+
      '<p class="meta">'+t("协议","Protocol")+" <b>"+esc(r.protocol)+"</b> · "+
      t("变体","Variant")+" "+esc(r.variant)+" · "+t("判定仅适用于本次局部协议。","The verdict covers this local protocol only.")+"</p>"+
      '<p class="linkline"><a href="#'+esc(r.case)+'-results">'+t("回到案例结果","Case results")+"</a>"+
      '<a href="evidence/protocols/'+esc(r.protocol)+'.json">'+t("协议","Protocol")+" JSON</a>"+
      '<a href="evidence/newton/'+esc(r.case)+'.json">'+t("全部试验","All trials")+" JSON</a>"+
      '<a href="cases/'+esc(r.case)+'/case.'+lang+'.json">'+t("案例","Case")+" JSON</a>"+
      '<a href="'+path+'">'+t("本次试验链接","Trial permalink")+"</a>"+
      '<a href="'+other+path+'">'+t("English","简体中文")+"</a></p>"+
      (provenance ? '<div class="alert">'+esc(provenance)+"</div>" : "")+
      "<h3>"+t("局部判据","Local gates")+"</h3>"+
      table(t(["分组","读数","阈值","本次值","判定"],["Group","Metric","Threshold","Value","Verdict"]),rules)+
      "<details><summary>"+t("全部读数及校验信息","All metrics and hashes")+" ("+fields.length+")</summary>"+
      table(t(["字段","原量纲，约 7 位有效数字"],["Metric","Native units, ~7 significant digits"]),fields)+
      table([t("文件","File"),"SHA-256"],["protocol","run","raw","trace","score"].map(key =>
        [key,'<span class="mono">'+esc(r[key+"_sha"])+"</span>"]))+
      '<p class="meta">'+t("空值表示无定义或未发生。逐步复判需相应原始轨迹。","Null values indicate undefined or absent events. Step-level rescoring requires the corresponding raw trace.")+"</p></details>";
    modal.classList.remove("zoom");
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
  }

  $("#close").onclick = () => modal.close();
  modal.addEventListener("click", e => {
    if (e.target === modal || e.target.closest('img,a[href^="#"]')) modal.close();
  });
  function zoom(img) {
    const clone = img.cloneNode();
    clone.removeAttribute("tabindex");
    clone.removeAttribute("role");
    clone.loading = "eager";
    $("#d-title").textContent = img.alt;
    $("#d-body").replaceChildren(clone);
    modal.classList.add("zoom");
    modal.showModal();
    modal.scrollTop = modal.scrollLeft = 0;
  }
  for (const img of all(".doc img")) {
    img.tabIndex = 0;
    img.setAttribute("role","button");
    img.title = t("查看原始尺寸","Show full size");
    img.onclick = () => zoom(img);
    img.onkeydown = e => {
      if (e.key==="Enter" || e.key===" ") { e.preventDefault(); zoom(img); }
    };
  }
  for (const a of all('a[href^="https://"]')) {
    a.target = "_blank";
    a.rel = "noopener noreferrer";
  }
  for (const el of all(".doc td code")) {
    const key = el.textContent;
    if (!index.has(key)) continue;
    const a = document.createElement("a");
    a.className = "trace";
    a.dataset.trial = key;
    a.href = "#ledger?run="+encodeURIComponent(key);
    a.title = t("查看判据和读数","Inspect trial gates and metrics");
    el.replaceWith(a);
    a.append(el);
  }
  function highlight() {
    const container = document.getElementById(current);
    const links = [...container.querySelectorAll(".jumpbar a")];
    if (!links.length) return;
    let chosen = links[0];
    for (const a of links) {
      const h = document.getElementById(a.hash.slice(1));
      if (h && h.getBoundingClientRect().top < 120) chosen = a;
    }
    const old = container.querySelector(".jumpbar .here");
    if (old === chosen) return;
    old?.classList.remove("here");
    chosen.classList.add("here");
    const parent = chosen.parentNode;
    if (chosen.offsetLeft < parent.scrollLeft ||
        chosen.offsetLeft+chosen.offsetWidth > parent.scrollLeft + parent.clientWidth)
      parent.scrollLeft = chosen.offsetLeft - 12;
  }
  function route() {
    const [raw, query] = location.hash.slice(1).split("?");
    let key;
    try { key = decodeURIComponent(raw || "overview"); } catch { key = "overview"; }
    let target = document.getElementById(key);
    const panel = target?.closest(".panel") || $("#overview");
    if (!target?.closest(".panel")) target = panel;
    current = panel.id;
    if (modal.open) modal.close();
    all(".panel").forEach(p => p.hidden = p !== panel);
    for (const a of all("#rail nav a")) {
      if (a.hash === "#"+current) a.setAttribute("aria-current","page");
      else a.removeAttribute("aria-current");
    }
    $("#jump").value = current;
    $("#crumb").textContent = panel.dataset.title;
    document.title = panel.dataset.title+" · real2sim";
    $("#lang").href = other + location.hash;
    if (current === "ledger") {
      const params = new URLSearchParams(query || "");
      clear();
      if (params.has("case")) $("#scene").value = params.get("case");
      if (params.has("run")) $("#finder").value = params.get("run");
      filter();
      if (params.has("run")) trialDialog(params.get("run"));
    }
    requestAnimationFrame(() => {
      if (target===panel) window.scrollTo(0,0);
      else target.scrollIntoView();
      highlight();
    });
  }
  $("#jump").onchange = e => location.hash = e.target.value;
  let queued = false;
  addEventListener("scroll", () => {
    if (!queued) {
      queued = true;
      requestAnimationFrame(() => { highlight(); queued = false; });
    }
  }, {passive:true});
  addEventListener("hashchange",route);
  document.addEventListener("click", e => {
    const trial = e.target.closest("[data-trial]");
    if (trial && !(e.ctrlKey || e.metaKey || e.shiftKey || e.altKey)) {
      e.preventDefault();
      trialDialog(trial.dataset.trial);
      return;
    }
    const a = e.target.closest('a[href^="#"]');
    if (a && a.hash === location.hash && !e.defaultPrevented) route();
  });
  $(".skip").onclick = e => { e.preventDefault(); $("#main").focus(); };
  $("#print").onclick = () => window.print();
  find();
  route();
})();
