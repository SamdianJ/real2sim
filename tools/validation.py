"""Semantic checks supplement JSON Schema. All checks work without a GPU."""
from base64 import b64decode
from collections import Counter
import csv
from functools import lru_cache
from operator import lt, le, eq, ge, gt
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from jsonschema import Draft202012Validator as Validator

from common import ROOT, LANGS, parse, encode, digest
from schema_model import make_schema, case_schema, IDENTITY, VIDEO, INVARIANTS


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_url(url, prefix=ROOT):
    parsed = urlsplit(url)
    if parsed.scheme:
        require(parsed.scheme == "https" and parsed.hostname and not parsed.username, url)
        return
    p = prefix / unquote(parsed.path)
    require(p.resolve().is_relative_to(ROOT.resolve()) and p.is_file(), f"Missing local file {p}")
    # On Windows, check case as well. Project Pages serves case-sensitive paths.
    for name in Path(unquote(parsed.path)).parts:
        if name != "..":
            require(name in child_names(prefix), f"Incorrect path case {url}")
        prefix = (prefix / name).resolve()


@lru_cache(maxsize=None)
def child_names(parent):
    return {p.name for p in parent.iterdir()}


def unique(rows, key, message):
    values = [x[key] for x in rows]
    require(len(set(values)) == len(values), f"Duplicate {key} in {message}")


def pair_check(cid, pair):
    require(set(pair) == set(LANGS), f"{cid} requires zh and en")
    zh, en = pair["zh"], pair["en"]
    for lang, c in pair.items():
        Validator(make_schema(lang)).validate(c)
        require(c["id"] == cid, f"Case ID does not match folder {cid}")
        require(not re.search(r"\b(?:TODO|TBD|FIXME)\b|待填写|待补充示例", encode(c)), f"Unfinished fields in {cid}")
        prose = encode([c[k] for k in ("title", "task", "entities", "physics", "stages", "calibration", "acceptance", "decision")])
        require(bool(re.search("[\u3400-\u9fff]", prose)) == (lang == "zh"), f"Wrong language in {cid}/{lang}")
        if lang == "en":
            require(not re.search("[\u3400-\u9fff]", encode(c)), f"Chinese prose in English record {cid}")
        for key in INVARIANTS:
            unique(c[key], "key" if key == "channels" else "id", f"{cid}/{key}")
        starts = []
        for stage in c["stages"]:
            window = stage["window_s"]
            if window is not None:
                require(window[0] < window[1], f"{cid} invalid stage window")
                starts.append(window[0])
        require(starts == sorted(starts), f"{cid} unordered stages")
        evidence = {x["id"]:x["kind"] for x in c["evidence"]}
        for x in c["evidence"] + c["protocols"]:
            check_url(x["href"])
        if c["video"]:
            for name in ("source", "clock", "thumbnail"):
                check_url(c["video"][name])
            movie = c["video"]["source"]
            if not movie.startswith("https://"):
                require(digest((ROOT / movie).read_bytes()) == c["video"]["sha256"],
                        f"{cid} video SHA-256 differs")
        for e in c["engines"]:
            refs = set(e["evidence_ids"])
            require(refs.issubset(evidence) and len(refs) == len(e["evidence_ids"]), f"{cid} bad evidence reference")
            if e["status"] != "planned":
                require(refs, f"{cid} missing engine evidence")
                kinds = {evidence[x] for x in refs}
                need = {"simulation_source", "simulation_result"} if e["status"]=="source_task" else {"simulation_result", "physical_measurement", "rl_result"}
                require(kinds & need, f"{cid} insufficient evidence type for {e['id']}")
        s = c["status"]
        if s["physical_validation"] != "inconclusive" or s["real_samples"]:
            require("physical_measurement" in evidence.values() and s["real_samples"] > 0, f"{cid} missing physical data")
        if s["rl"] == "tested":
            require("rl_result" in evidence.values(), f"{cid} missing RL evaluation")
        if s["simulation_trials"]:
            require("simulation_result" in evidence.values(), f"{cid} missing simulation results")
    for k in IDENTITY:
        require(zh[k] == en[k], f"{cid} inconsistent {k}")
    for k, keys in INVARIANTS.items():
        require(len(zh[k]) == len(en[k]), f"{cid} mismatch in {k}")
        for a, b in zip(zh[k], en[k]):
            for field in keys:
                require(a[field]==b[field], f"{cid} inconsistent {k}.{field}")
    require(bool(zh["video"]) == bool(en["video"]), f"{cid} video presence")
    if zh["video"]:
        for field in VIDEO:
            require(zh["video"][field]==en["video"][field], f"{cid} inconsistent video.{field}")
    require(zh["decision"]["priority"]==en["decision"]["priority"], f"{cid} priority mismatch")
    for group in ("solver_plan", "acceptance.anti_cheat"):
        a, b = zh, en
        for part in group.split("."):
            a, b = a[part], b[part]
        require(len(a)==len(b), f"{cid} unequal number of {group}")
    for lang, c in pair.items():
        frozen = case_schema(c)
        Validator.check_schema(frozen)
        Validator(frozen).validate(c)


def gate(op, threshold, value):
    if value is None:
        return "inconclusive"
    ok = {"<": lt, "<=": le, "==": eq, ">=": ge, ">": gt}[op](value, threshold)
    return "pass" if ok else "fail"


def csv_rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as csv_file:
        yield from csv.DictReader(csv_file)


def archive_check(archive, pairs):
    """Check the first batch against the pinned input and historical results."""
    counts = archive.batch["counts"]
    ledger = archive.ledger
    check = lambda x, note: require(x, "Archive mismatch / " + note)
    check(set(archive.tables) == {f"C{n:02d}" for n in range(1,10)} <= set(pairs), "first batch")
    check(len(ledger) == sum(map(len, archive.trials.values())) == counts["trials"] == 597, "duplicate or missing trials")
    check(Counter(r["verdict"] for r in ledger.values()) == {"pass":264, "fail":333}, "verdict counts")
    check(sum(len(r["metrics"]) for r in ledger.values()) == 18941, "metrics")
    check(sum(r["version_info"]["engine_hash_mismatch"] for r in ledger.values()) == 61, "run header notes")
    check(sum(r["version_info"]["overflow_saved"] is False and r["engine"] == "SolverVBD" for r in ledger.values()) == 135, "overflow notes")
    check(len({p["protocol"] for p in ledger.values()}) == 49, "protocol count")
    check(sum(len(rows) for rows in archive.projections.values()) == 29, "projection count")
    check(sum(len(t["rows"]) for group in archive.tables.values() for t in group) == 230, "comparison rows")
    check(sum(1 for _ in csv_rows("evidence/newton/metrics.csv")) == 18941, "metric CSV")
    check({r["id"]:r["verdict"] for r in csv_rows("evidence/newton/trials.csv")} ==
          {k:r["verdict"] for k,r in ledger.items()}, "trial CSV")
    for i,cid in enumerate(sorted(archive.tables), 1):
        c = pairs[cid]["en"]
        check(c["batch"] == "monolithic-nine" and c["source_id"] == f"MNT-{i:02d}", cid)
        check(c["video"]["release_item"] == (i if i < 3 else i + 1), f"{cid} release mapping")
        source = parse(f"evidence/monolithic/{cid}.json")
        check(c["video"]["sha256"] == source["video"]["sha256"] and c["scenario"]==source["task"], cid+" source")
        video = ROOT/c["video"]["source"]
        check(c["video"]["sha256"] == digest(video.read_bytes()) and
              video.stat().st_size == source["video"]["bytes"], cid+" local video")
        check(len(list(csv_rows(c["video"]["clock"]))) == source["video"]["frames"], cid+" frame clock")
        check(len(archive.trials[cid])==c["status"]["simulation_trials"], cid+" count")
        engines = {e["id"]: e for e in c["engines"]}
        expected = {"monolithic": "source_task", "vbd": "tested_subtask"}
        if i <= 6:
            expected["mujoco"] = "tested_task"
        if i == 1:
            expected["vbd-area"] = "diagnostic"
        if i == 2:
            expected.update(screw="tested_subtask", mpm="tested_subtask", coupled="diagnostic")
        check({k:e["status"] for k,e in engines.items()} == expected, cid+" engine scope")
        check(c["status"]["physical_validation"]=="inconclusive" and c["status"]["rl"]=="not_tested"
              and c["status"]["real_samples"]==0, cid+" evidence level")
        check(("mujoco" in engines) == (i <= 6), cid+" MuJoCo coverage")
        if i <= 6:
            mj = parse(f"evidence/mujoco/{cid}.json")
            check(mj["case"] == cid and engines["mujoco"]["version"] == mj["version"] == "4.0.1", cid+" MuJoCo version")
        check(engines["monolithic"]["revision"] == ("026f388102eba1cf5712d1b68f148724f94a9391" if i<3 else "d50ead9b627ca511da98370a1771c26f3aa0edb6"), cid+" fork")
        for e in engines.values():
            if e["engine"]=="Newton":
                check(e["version"] == "1.9.0" and e["revision"]==archive.batch["release"], cid+" release")
        protocols = {p["id"]:p for p in c["protocols"]}
        for key,p in protocols.items():
            original = ROOT / f"runners/newton/bench/protocols/{key}.json"
            m = parse(p["href"])
            check(m["case"]==cid and m["solver"]==p["solver"] and m["id"]==key, key)
            check(m["source_sha256"]==p["sha256"]==digest(original.read_bytes()), key+" SHA-256")
        for r in archive.trials[cid]:
            check(r["case"]==cid and r["version"]=="1.9.0" and r["rescored_exact"] is True, r["id"])
            check(r["protocol_sha"] == protocols[r["protocol"]]["sha256"], r["id"]+" protocol")
            for item in ("run", "trace", "raw", "score", "protocol"):
                check(re.fullmatch("[a-f0-9]{64}",r[item+"_sha"]), r["id"]+" "+item)
            failed = []
            for _,key,op,bound,res in r["rules"]:
                check(gate(op, bound, r["metrics"].get(key)) == res, r["id"]+" "+key)
                if res=="fail":
                    failed.append(key)
            check(set(failed)==set(r["failed"]) and bool(failed)==(r["verdict"]=="fail"), r["id"]+" rules")
        for group in archive.tables[cid]:
            for row in group["rows"]:
                check(ledger[row["id"]]["case"]==cid and len(row["display"])==len(group["columns"]), row["id"])
        for p in archive.projections[cid]:
            check(ledger[p["run"]]["case"] == cid, cid+" projection target")
            check(len(b64decode(p["xy"], validate=True)) == len(p["clock"])*p["shown"]*8, cid+" plot size")
            check(digest((ROOT/p["csv"]).read_bytes()) == p["csv_sha256"], cid+" projection CSV")
            d = p["decoded"]
            check(digest((ROOT/d["csv"]).read_bytes()) == d["sha256"], cid+" pixel CSV")
        rep = archive.repeats[cid]
        r = ledger[rep["baseline"]]
        check(rep["old"]==r["verdict"] and rep["baseline_score_sha256"]==r["score_sha"], cid+" rerun source")
        check(rep["fresh_hashes"]["case"]==r["protocol_sha"] and rep["verified_origin"]=="registered_run", cid+" rerun binding")
        failed = {k for _,k,op,b,_ in r["rules"] if gate(op,b,rep["metrics"].get(k))=="fail"}
        check(failed == set(rep["failed"]) and bool(failed)==(rep["new"]=="fail"), cid+" rerun verdict")


def validate(pairs, archive):
    for lang in LANGS:
        Validator.check_schema(make_schema(lang))
    for cid,pair in pairs.items():
        pair_check(cid, pair)
    unique([c["zh"] for c in pairs.values()], "source_id", "repository")
    archive_check(archive, pairs)
