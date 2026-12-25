import unittest,json
from pathlib import Path
from src.operations import summarize

class TestOperations(unittest.TestCase):
    def test_classification(self):
        cases=json.loads(Path("data/customer_cases.json").read_text())
        r=summarize(cases)
        self.assertEqual(r["total"],13)
        self.assertEqual(r["market"],{"KR":8,"해외":5})
        self.assertEqual(sum(c["count"] for c in r["controls"]),13)
    def test_review_categories_are_evidence_based(self):
        cases=json.loads(Path("data/customer_cases.json").read_text())
        r=summarize(cases)
        self.assertEqual(len(r["controls"]),5)
        self.assertTrue(all("owner" not in c and c["check"] for c in r["controls"]))
    def test_duplicate(self):
        cases=json.loads(Path("data/customer_cases.json").read_text())
        with self.assertRaises(ValueError): summarize(cases+cases[:1])

if __name__=="__main__": unittest.main()
