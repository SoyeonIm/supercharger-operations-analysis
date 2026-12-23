import unittest,json
from datetime import datetime,timezone,timedelta
from pathlib import Path
from src.operations import summarize, validate_release

class TestOperations(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,24,3,0,tzinfo=timezone.utc)
        self.master=dict(site_id="TEST",release_version="v2", physical_ready=True,entrance="gate A",access_hours="24/7",policy_version="p2",eligibility="Tesla",stalls=8)
        surface={k:v for k,v in self.master.items() if k not in ("physical_ready","stalls")}
        surface.update(published=True,observed_at=self.now.isoformat(),available=4,total=8)
        self.surfaces={k:dict(surface) for k in ("app","vehicle","web")}
    def check(self):
        return validate_release(self.master,self.surfaces,self.now)
    def test_ready(self):
        self.assertEqual(self.check()["decision"],"READY")
    def test_physical_not_ready(self):
        self.master["physical_ready"]=False
        self.assertEqual(self.check()["decision"],"HOLD")
    def test_version_mismatch(self):
        self.surfaces["vehicle"]["policy_version"]="p1"
        self.assertIn({"code":"FIELD_MISMATCH:policy_version","channel":"vehicle"},self.check()["flags"])
    def test_missing_channel(self):
        del self.surfaces["web"]
        self.assertEqual(self.check()["decision"],"HOLD")
    def test_stale(self):
        self.surfaces["app"]["observed_at"]=(self.now-timedelta(minutes=11)).isoformat()
        self.assertIn({"code":"STALE_OR_FUTURE","channel":"app"},self.check()["flags"])
    def test_dynamic_counts_not_false_positive(self):
        self.surfaces["vehicle"]["available"]=2
        self.assertEqual(self.check()["decision"],"READY")
    def test_capacity_error(self):
        self.surfaces["app"]["available"]=9
        self.assertEqual(self.check()["decision"],"HOLD")
    def test_access_mismatch(self):
        self.surfaces["app"]["entrance"]="gate B"
        self.assertEqual(self.check()["decision"],"HOLD")
    def test_missing_eligibility(self):
        self.master.pop("eligibility")
        self.assertIn({"code":"MASTER_INCOMPLETE","channel":"master"},self.check()["flags"])
    def test_bad_timestamp(self):
        self.surfaces["app"]["observed_at"]="not a date"
        self.assertIn({"code":"TIMESTAMP_INVALID","channel":"app"},self.check()["flags"])
    def test_missing_time_does_not_skip_capacity(self):
        self.surfaces["app"].pop("observed_at")
        self.surfaces["app"]["available"]=9
        self.assertEqual({x["code"] for x in self.check()["flags"]},{"TIMESTAMP_MISSING","INVALID_CAPACITY"})
    def test_bool_not_capacity(self):
        self.surfaces["app"]["available"]=True
        self.assertEqual(self.check()["decision"],"HOLD")
    def test_invalid_master_stalls(self):
        self.master["stalls"]=0
        self.assertIn({"code":"INVALID_MASTER_CAPACITY","channel":"master"},self.check()["flags"])
    def test_blocker_ticket_routes_policy(self):
        self.surfaces["vehicle"]["policy_version"]="p1"
        result=self.check()
        self.assertEqual(result["decision"], "HOLD")
        ticket=result["tickets"][0]
        self.assertEqual((ticket["severity"],ticket["owner"],ticket["expected"],ticket["observed"]),
                         ("BLOCKER","Vehicle UI","p2","p1"))
    def test_verified_optional_detail_is_warning(self):
        self.master["parking_hint"]="Zone C"
        for surface in self.surfaces.values():
            surface["parking_hint"]="Zone C"
        self.surfaces["web"].update(parking_hint="",access_detail_equivalent=True)
        result=self.check()
        self.assertEqual(result["decision"], "READY + WARNING")
        self.assertEqual(result["tickets"][0]["due"],"개통 후 48시간 이내")
    def test_unverified_optional_detail_is_blocker(self):
        self.master["parking_hint"]="Zone C"
        for surface in self.surfaces.values():
            surface["parking_hint"]="Zone C"
        self.surfaces["web"]["parking_hint"]=""
        self.assertEqual(self.check()["decision"], "HOLD")
    def test_blocker_overrides_warning(self):
        self.master["parking_hint"]="Zone C"
        for surface in self.surfaces.values():
            surface["parking_hint"]="Zone C"
        self.surfaces["web"].update(parking_hint="",access_detail_equivalent=True)
        self.surfaces["app"]["policy_version"]="p1"
        self.assertEqual(self.check()["decision"], "HOLD")
    def test_freshness_differs_by_channel(self):
        self.surfaces["vehicle"]["observed_at"]=(self.now-timedelta(minutes=20)).isoformat()
        self.surfaces["web"]["observed_at"]=(self.now-timedelta(minutes=40)).isoformat()
        self.assertEqual(self.check()["decision"], "READY")
        self.surfaces["vehicle"]["observed_at"]=(self.now-timedelta(minutes=31)).isoformat()
        self.assertEqual(self.check()["decision"], "HOLD")
    def test_classification(self):
        cases=json.loads(Path("data/customer_cases.json").read_text())
        r=summarize(cases)
        self.assertEqual(r["total"],13)
        self.assertEqual(r["market"],{"KR":8,"해외":5})
        self.assertEqual(sum(c["count"] for c in r["controls"]),13)
    def test_duplicate(self):
        cases=json.loads(Path("data/customer_cases.json").read_text())
        with self.assertRaises(ValueError): summarize(cases+cases[:1])

if __name__=="__main__": unittest.main()
