"""Guard against drifts that a generic structural schema cannot detect."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator as Validator, ValidationError

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "tools"))
import build
from common import Archive, cases, parse
from new_case import scaffold
from film import timeline, cues, subtitles
from schema_model import make_schema
from validation import pair_check, archive_check, gate


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = cases()
        cls.archive = Archive()

    def setUp(self):
        self.pair = copy.deepcopy(self.records["C03"])
        self.en = self.pair["en"]

    def reject(self):
        with self.assertRaises((ValueError, ValidationError)):
            pair_check("C03", self.pair)

    def test_missing_rejection(self):
        del self.en["calibration"][0]["reject_if"]
        self.reject()

    def test_missing_dynamics(self):
        del self.en["acceptance"]["physics"]["dynamics"]
        self.reject()

    def test_duplicated_entity(self):
        self.en["entities"][1]["id"] = self.en["entities"][0]["id"]
        self.reject()

    def test_inverted_window(self):
        self.en["stages"][0]["window_s"].reverse()
        self.reject()

    def test_unit_drift(self):
        self.en["channels"][0]["unit"] = "kg"
        self.reject()

    def test_engine_version(self):
        self.en["engines"][1]["version"] = "2.0.0"
        self.reject()

    def test_evidence_alias(self):
        self.en["engines"][1]["evidence_ids"] = ["not-a-record"]
        self.reject()

    def test_simulation_cannot_confirm_physical(self):
        self.en["status"]["physical_validation"] = "confirmed"
        self.reject()

    def test_no_rl_evidence(self):
        self.en["status"]["rl"] = "tested"
        self.reject()

    def test_engine_scope_promotion(self):
        pairs = copy.deepcopy(self.records)
        for c in pairs["C03"].values():
            c["engines"][1]["status"] = "tested_task"
        with self.assertRaisesRegex(ValueError, "engine scope"):
            archive_check(self.archive, pairs)

    def test_strict_and_inclusive_bounds(self):
        self.assertEqual(gate("<", 1, 1), "fail")
        self.assertEqual(gate("<=", 1, 1), "pass")
        self.assertEqual(gate(">", 0, None), "inconclusive")

    def test_edited_video_clock(self):
        for lang in ("zh", "en"):
            film = timeline(self.records["C05"][lang])
            self.assertAlmostEqual(film["phases"][1]["start"], .15)
            self.assertAlmostEqual(film["phases"][1]["time"], .60)
            overlapping = list(cues(timeline(self.records["C07"][lang])))
            self.assertEqual(overlapping[1][:2], (1.3, 4.6))
            self.assertEqual(len(overlapping[1][2].splitlines()), 2)
            gaps = list(cues(timeline(self.records["C06"][lang])))
            self.assertAlmostEqual(gaps[3][0] - gaps[2][1], 2/24)
            last = timeline(self.records["C01"][lang])
            self.assertEqual(list(cues(last))[-1][1], len(last["source"])/last["fps"])
            self.assertIn("00:00:20.208", subtitles(last))

    def test_swapped_video(self):
        records = copy.deepcopy(self.records)
        for lang in ("zh", "en"):
            records["C01"][lang]["video"]["source"] = records["C02"][lang]["video"]["source"]
        with self.assertRaisesRegex(ValueError, "C01 local video"):
            archive_check(self.archive, records)

    def test_missing_translated_report(self):
        with TemporaryDirectory() as tmp, patch.object(build,"ROOT",Path(tmp)):
            with self.assertRaisesRegex(ValueError, r"REPORT.en.md"):
                build.compare({"cases/C03/REPORT.en.md":"this file is missing"})

    def test_frozen_order(self):
        for cid, pair in self.records.items():
            for lang,record in pair.items():
                verifier = Validator(parse(f"cases/{cid}/case.{lang}.schema.json"))
                other = copy.deepcopy(record)
                if len(other["stages"])>1:
                    other["stages"].reverse()
                    self.assertFalse(verifier.is_valid(other))
                self.assertTrue(verifier.is_valid(record))
                self.assertFalse(verifier.is_valid(pair["zh" if lang=="en" else "en"]))

    def test_fields_in_both_localizations(self):
        for lang in ("en","zh"):
            data = scaffold("C10", "example", "EX-10", "community", lang)
            self.assertEqual(set(data), set(make_schema(lang)["required"]))
            self.assertFalse(Validator(make_schema(lang)).is_valid(data))

    def test_extra_case_without_newton_or_video(self):
        pair = copy.deepcopy(self.pair)
        for c in pair.values():
            c.update(id="C10",scenario="example",source_id="EX-10",batch="community",video=None,
                     protocols=[],solver_plan=[])
            c["status"]["simulation_trials"] = 0
            c["engines"] = [dict(c["engines"][1],engine="Example",id="example",version="0.1",
                                 status="planned",evidence_ids=[],components=["Example"],revision=None)]
        pair_check("C10", pair)


if __name__=="__main__":
    unittest.main()
