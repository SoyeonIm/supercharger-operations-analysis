import json
import unittest
from pathlib import Path
from src.audit import audit, postcode_kind, normalize

class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path('data/observations.json').read_text())
        cls.result=audit(cls.data)

    def test_population(self):
        self.assertEqual(self.result['directory_rows'],{'en':186,'ko':186})
        self.assertEqual(self.result['detail_rows'],28)
        self.assertEqual(self.result['site_ids'],17)

    def test_pairing_uses_id(self):
        self.assertEqual(self.result['paired_sites'],11)
        self.assertEqual(self.result['capacity_matches'],11)
        self.assertEqual(audit({**self.data,'details':list(reversed(self.data['details']))})['capacity_matches'],11)

    def test_shared_address_not_unique_id(self):
        self.assertEqual(self.result['shared_address_groups'],1)
        self.assertEqual(self.result['exception_counts']['CONNECTOR_OVERCOUNT'],2)

    def test_gapyeong_address_grain(self):
        self.assertEqual(self.result['exception_counts']['MULTI_ADDRESS'],2)
        self.assertEqual({r['site_id'] for r in self.data['details'] if r['list_position']==15},{'450961','451014'})

    def test_access_fields(self):
        self.assertEqual(self.result['exception_counts']['ACCESS_DETAIL_GAP'],6)
        self.assertEqual(self.result['exception_counts']['ACCESS_WINDOW'],2)

    def test_postcode(self):
        self.assertEqual(postcode_kind('Seoul 07803'),'five_digit')
        self.assertEqual(postcode_kind('Seoul 6164'),'review_format')
        self.assertEqual(postcode_kind('Seoul 445-150'),'legacy_format')
        self.assertEqual(normalize('A-b 5'),'ab5')

    def test_unknown_eligibility_not_false(self):
        self.assertTrue(all(r['other_ev_support'] in ('explicit','not_displayed') for r in self.data['details']))

    def test_detect_changed_capacity(self):
        rows=[dict(r) for r in self.data['details']]
        next(r for r in rows if r['site_id']=='463019' and r['locale']=='en')['stalls']=9
        res=audit({**self.data,'details':rows})
        self.assertEqual(res['capacity_matches'],10)
        self.assertEqual(res['exception_counts']['CAPACITY_MISMATCH'],1)

if __name__=='__main__':unittest.main()
