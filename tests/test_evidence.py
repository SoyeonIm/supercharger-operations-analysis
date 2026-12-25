import json
import unittest
from copy import deepcopy
from pathlib import Path

from src.evidence import build_evidence, FIELDS

class TestEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path('data/observations.json').read_text())
        cls.cases=json.loads(Path('data/customer_cases.json').read_text())
        cls.summary, cls.rows, cls.pairs, cls.receipts=build_evidence(cls.data,cls.cases)

    def test_full_directory_coverage(self):
        ko,en=self.summary["directory"]["ko"],self.summary["directory"]["en"]
        self.assertEqual((len(self.rows),ko["list_rows"],en["list_rows"]),(372,186,186))
        self.assertEqual((ko["wayfinding_rows"],en["wayfinding_rows"]),(71,0))
        self.assertEqual(ko["field_counts"]["floor"],67)
        self.assertEqual(ko["restricted_hours_rows"],2)
        self.assertEqual(sum(r["has_wayfinding_field"] for r in self.rows if r["locale"]=="ko"),71)

    def test_queue_identity_and_grain(self):
        rows=[r for r in self.rows if r["locale"]=="ko" and r["has_wayfinding_field"]]
        self.assertEqual(sum(r["paired_detail_review"] for r in rows),6)
        self.assertEqual(sum(r["review_queue"] for r in rows),65)
        self.assertTrue(all(r["paired_detail_review"]+r["review_queue"]==1 for r in rows))
        self.assertEqual(len(set((r["locale"],r["list_position"]) for r in self.rows)),372)

    def test_paired_register_and_evidence(self):
        self.assertEqual(len(self.pairs),11)
        self.assertEqual(sum(r["capacity_match"] for r in self.pairs),11)
        self.assertEqual(sum(r["wayfinding_difference"] for r in self.pairs),6)
        self.assertTrue(all(r["en_source"].startswith("https://") and r["ko_source"].startswith("https://") for r in self.pairs))
        receipts={r["claim_id"]:r for r in self.receipts}
        self.assertEqual(len(receipts),len(self.receipts))
        self.assertEqual((receipts["DIR_KO_QUEUE"]["numerator"],receipts["DIR_KO_QUEUE"]["denominator"]),(65,71))
        self.assertEqual((receipts["PAIR_ACCESS"]["numerator"],receipts["PAIR_ACCESS"]["denominator"]),(6,11))
        self.assertTrue(all(r["source_urls"] and r["record_locator"] and r["scope_limit"] and r["calculation"] for r in self.receipts))

    def test_visual_comparison_matches_source(self):
        visual=self.summary["pair_comparison"]
        self.assertEqual(len(visual),11)
        self.assertEqual(sum(p["capacity_match"] for p in visual),11)
        self.assertEqual(sum(p["wayfinding_difference"] for p in visual),6)
        site=next(p for p in visual if p["site_id"]=="31754")
        self.assertEqual(site["ko_access"]["floor"],["B6F"])
        self.assertEqual(site["en_access"]["floor"],[])

    def test_changed_observation_recomputes(self):
        data=deepcopy(self.data)
        row=next(r for r in data["directory"] if r["locale"]=="en")
        row["access"]["floor"]=["B2F"]
        result,*_=build_evidence(data,self.cases)
        self.assertEqual(result["directory"]["en"]["wayfinding_rows"],1)
        self.assertEqual(result["directory"]["ko"]["remaining_wayfinding_rows"],65)

if __name__=="__main__": unittest.main()
