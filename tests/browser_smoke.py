"""Optional end-to-end checks with Playwright and Chrome. Pass a Pages base URL or run offline."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
FIRST = [f"C{i:02d}" for i in range(1, 10)]
FILMS = [*FIRST, "C10"]


def navigate(page, route):
    page.evaluate("h => location.hash=h", route)
    page.locator("#" + route.split("?")[0]).wait_for(state="visible")
    page.wait_for_function("document.querySelectorAll('.panel:not([hidden])').length===1")


def exercise(page, base, lang):
    url = base + ("index.html" if lang == "zh" else "en.html")
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(url)
    elements = page.locator
    elements("#visible-cases").wait_for()
    assert elements(".case-row:visible").count() >= len(FILMS)
    for engine, n in (("MuJoCo", 6), ("Warp PBF", 1)):
        elements("#engine").select_option(engine)
        assert elements(".tile-C10").is_visible() == (engine == "MuJoCo")
        for cid in FIRST:
            available = elements(".tile-" + cid).is_visible()
            assert available == (cid == "C02" if n == 1 else cid <= "C06"), (cid, engine)
    elements("#reset").click()
    elements("#query").fill("拉链" if lang == "zh" else "zipper")
    assert elements(".tile-C01").is_visible()
    elements("#query").fill("斜折翼" if lang == "zh" else "gussets")
    assert elements(".tile-C10").is_visible()
    elements("#query").fill("no-match-xyz123")
    assert elements("#zero").is_visible()
    elements("#reset").click()
    assert elements(".film[data-loaded]").count() == 0
    elements(".tile-C01").click()
    elements("#C01-video").wait_for()
    assert page.url.endswith("#C01-video")
    assert elements(".film[data-loaded]").count() == 1
    previous = None
    plotted = 0
    for cid in FILMS:
        navigate(page, cid + "-video")
        if previous:
            assert previous.evaluate("v=>v.paused"), cid
        entry = json.loads((ROOT / f"cases/{cid}/case.{lang}.json").read_text("utf8"))
        film = elements("#" + cid + "-video")
        movie = film.locator("video")
        previous = movie
        page.wait_for_function("""cid=>{
            const v=document.querySelector('#'+cid+' video');
            return v.error || (v.videoWidth && v.readyState>=1);
        }""", arg=cid)
        info = movie.evaluate("v=>[v.error?.message, v.duration, v.videoWidth]")
        assert not info[0] and info[2] > 0 and abs(info[1] - entry["video"]["duration_s"]) < .03, (cid, info)
        if not base.startswith("file:"):
            movie.evaluate("v=>Array.from(v.textTracks).forEach(t=>t.mode='hidden')")
            page.wait_for_function("""cid=> Array.from(document.querySelector('#'+cid+' video').textTracks)
                .every(t=>t.cues?.length>0)""", arg=cid)
        btn = film.locator("button").nth(1)
        moment = float(btn.get_attribute("data-frame")) / entry["video"]["fps"]
        await_time = moment + .05
        btn.click()
        page.wait_for_function("""([cid,t])=>{
            const v=document.querySelector('#'+cid+' video');
            return !v.paused && !v.seeking && v.currentTime >= t && v.readyState>=2;
        }""", arg=[cid, await_time])
        assert movie.evaluate("v=>v.currentTime") < moment + 2, cid
        assert int(film.locator(".frame").inner_text()) > 0, cid
        if cid == "C07":
            assert film.locator("button[aria-pressed=true]").count() == 2
        if cid == "C10":
            assert film.locator(".segments button").count() == 9
            assert film.locator(".segments button").nth(2).get_attribute("data-frame") == "229"
            assert elements("#C10-7").is_visible()
            for key in ("corner", "tip", "bridge", "drop"):
                assert elements(f'#C10 a[href="evidence/stone/{key}.mp4"]').count() == 1
            continue
        box = elements("#" + cid + " .trajectory")
        box.locator("summary").click()
        elements("#" + cid + ' .trajectory[data-active="yes"]').wait_for()
        plotted += box.evaluate("""box=>{
            const id=box.dataset.key, set=window.Real2simPlots[id];
            const select=box.querySelector('select'), slider=box.querySelector('input');
            if (select.options.length!==set.length) throw Error(id+' option count');
            for(const [i,d] of set.entries()) {
                select.value=i;
                select.dispatchEvent(new Event('change'));
                const peak=d.clock.reduce((a,b,j)=>b[4]>d.clock[a][4]?j:a,0);
                for(const [key,idx] of [['first',0],['last',d.clock.length-1],['peak',peak]]) {
                    box.querySelector('.'+key).click();
                    if (+slider.value!==idx || !box.querySelector('.trerror').innerText.includes(d.clock[idx][4].toFixed(2)+' px'))
                        throw Error(id+' '+key+' '+i);
                }
                if(box.querySelector('.trcsv').getAttribute('href')!==d.csv) throw Error(id+' CSV');
            }
            return set.length;
        }""")
        if cid == "C01":
            bar = elements("#C01 .barrow").first
            bar.click()
            assert elements("#detail").is_visible()
            assert elements("#d-title").inner_text() == bar.get_attribute("data-trial")
            elements("#close").click()
    assert plotted == 29
    navigate(page, "ledger")
    assert "597 / 597" in elements("#hit-count").inner_text()
    elements("#verdict").select_option("fail")
    assert "333 / 597" in elements("#hit-count").inner_text()
    elements("#next").click()
    assert "2 / 14" in elements("#page-count").inner_text()
    row = elements("#results [data-trial]").first
    identity = row.get_attribute("data-trial")
    row.click()
    assert elements("#d-title").inner_text() == identity
    elements("#detail details summary").click()
    assert "SHA-256" in elements("#d-body").inner_text()
    elements("#close").click()
    navigate(page, "ledger?run=" + quote(identity, safe=""))
    elements("#detail").wait_for()
    assert elements("#d-title").inner_text() == identity
    elements("#close").click()
    for cid in ("C03", "C10"):
        navigate(page, cid)
        for name in (f"case.{lang}.json", f"case.{lang}.schema.json", f"REPORT.{lang}.md"):
            link = elements(f'#{cid} a[download][href="cases/{cid}/{name}"]').first
            if base.startswith("file:"):
                # A file URL can open as a document instead of triggering a download.
                assert link.evaluate("a=>a.href") == (ROOT / "cases" / cid / name).as_uri()
                continue
            with page.expect_download() as dl:
                link.click()
            assert dl.value.path().read_bytes() == (ROOT / "cases" / cid / name).read_bytes()
    page.set_viewport_size({"width": 390, "height": 844})
    for key in ["overview", *FILMS, "ledger", "solver", "lab", "vv", "repro", "standard"]:
        navigate(page, key)
        width = page.evaluate("document.documentElement.scrollWidth")
        assert width <= 390, (lang, key, width)
    navigate(page, "C10-7")
    elements("#lang").click()
    page.wait_for_function("lang=>!document.documentElement.lang.startsWith(lang)", arg=lang)
    elements("#C10-7").wait_for()
    assert page.url.endswith("#C10-7")
    elements("#lang").click()
    page.wait_for_function("lang=>document.documentElement.lang.startsWith(lang)", arg=lang)
    navigate(page, "C07-5")
    elements("#lang").click()
    page.wait_for_function("lang=>!document.documentElement.lang.startsWith(lang)", arg=lang)
    elements("#C07-5").wait_for()
    assert page.url.endswith("#C07-5")
    print(f"OK {lang} · {len(FILMS)} films, tracks on HTTP, {plotted} projections, search, trials, downloads, mobile, language switch", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=ROOT.as_uri() + "/")
    parser.add_argument("--channel", default="chrome")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, headless=True)
        for lang in ["zh", "en"]:
            page = browser.new_page()
            failures = []
            page.on("pageerror", lambda e: failures.append(str(e)))
            page.on("response", lambda r: failures.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            exercise(page, args.url.rstrip("/") + "/", lang)
            assert not failures, failures
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
