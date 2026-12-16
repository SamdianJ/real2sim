"""Read-only check for the published catalog. No network, simulator or GPU required."""
from urllib.parse import urlsplit, unquote
import re
from bs4 import BeautifulSoup
import markdown

from common import ROOT, LANGS, Archive, cases, parse, digest
from build import compare, outputs
from validation import validate, require, check_url


def documents(pairs, archive):
    ids = {}
    site = {}
    for lang, name in (("zh","index.html"),("en","en.html")):
        doc = BeautifulSoup((ROOT/name).read_bytes().decode(), "html.parser")
        ids[name] = {el["id"] for el in doc.select("[id]")}
        require(len(ids[name])==len(doc.select("[id]")), f"Duplicate HTML IDs in {name}")
        require(len(doc.select(".case-panel"))==len(pairs), f"Missing panels in {name}")
        require(len(doc.select(".case-row"))==len(pairs), f"Missing cases in {name}")
        require(len(doc.select(".trajectory"))==len(archive.tables), f"Missing charts in {name}")
        require(not doc.select("script[src^='http'],img[src^='http'],iframe"), "Unexpected remote embed")
        if lang=="en":
            require(not re.search("[\u3400-\u9fff]",doc.get_text().replace("简体中文","")), "English site has untranslated text")
        for cid in pairs:
            for suffix in range(1,7):
                require(f"{cid}-{suffix}" in ids[name],f"Missing section {cid}-{suffix} in {name}")
        for el in doc.select("[data-trial]"):
            require(el["data-trial"] in archive.ledger, "Unknown chart trial")
        site[name] = doc
    require(ids["index.html"]==ids["en.html"], "Language switch would lose a route")
    require(archive.ledger, "No releases")
    for name, doc in site.items():
        for el in doc.select("[href],[src],[data-src]"):
            url = el.get("href",el.get("src",el.get("data-src")))
            ref = urlsplit(url)
            if ref.scheme or ref.path:
                check_url(url)
            if ref.scheme or not ref.fragment:
                continue
            target = ref.path or name
            if target in ids:
                anchor = unquote(ref.fragment.split("?")[0])
                require(anchor in ids[target], f"{name} broken anchor {url}")
    for path in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"),
                 ROOT/"runners/newton/README.md",*ROOT.glob("runners/stone/README*.md"),
                 *ROOT.glob("cases/*/REPORT.*.md")]:
        text = path.read_text("utf8")
        if path.name == "REPORT.en.md":
            require(not re.search("[\u3400-\u9fff]",text.replace("[中文](REPORT.zh.md)","")), f"Untranslated text in {path}")
        doc = BeautifulSoup(markdown.markdown(text,extensions=["tables","fenced_code"]),"html.parser")
        for el in doc.select("[href],[src]"):
            url = el.get("href",el.get("src"))
            if not url.startswith("#"):
                check_url(url, path.parent)
        if path.name.startswith("REPORT."):
            require(len(doc.select("h2"))>=8, f"Incomplete technical report in {path}")
    for item in parse("schema/catalog.json")["cases"]:
        for lang in LANGS:
            for path,h in item["editions"][lang]["sha256"].items():
                require(digest((ROOT/path).read_bytes())==h, f"Stale SHA-256 for {path}")
    for path in ["README.md","README.zh.md","CONTRIBUTING.md","CONTRIBUTING.zh.md",
                 "web/panel.js","web/views.js","web/film.js","docs/PUBLISHING.md",
                 "web/favicon.svg","tools/new_case.py",".nojekyll"]:
        require((ROOT/path).is_file(),f"Missing {path}")
    return sum(len(doc.select("[href],[src],[data-src]")) for doc in site.values())


def main():
    pairs, archive = cases(), Archive()
    validate(pairs,archive)
    build = outputs(pairs, archive)
    compare(build)
    refs = documents(pairs, archive)
    n = len(pairs)*2
    gates = sum(len(x["rules"]) for x in archive.ledger.values())
    print(f"OK  {len(pairs)} cases / {n} reports / {n} specific schemas / 2 shared schemas")
    print(f"OK  {len(archive.ledger)} archived trials / {gates} individual gates / {len(archive.repeats)} independent reruns")
    print(f"OK  {len(build)} generated files in sync / {refs} site references checked (external URLs syntax only)")


if __name__=="__main__":
    main()
