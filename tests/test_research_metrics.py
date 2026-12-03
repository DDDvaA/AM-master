import copy
import unittest

from research_metrics import seller_product, supplement_summaries, normalize_market_rows
from research_presentation import presentation
from test_research_reports import report


class SupplementTests(unittest.TestCase):
    def test_parent_not_copied_to_child_and_bounds_not_exact(self):
        cells = [''] * 17
        cells[3] = 'ASIN: B000000001\n父ASIN : B000000002\n品牌:Brand'
        cells[6], cells[7], cells[8], cells[10] = '4,235\n24.00%', '€158,050', '1K+\n€37K+', '€33.09\n-'
        result = seller_product({'cells': cells}, {'country':'DE','source_period':'2026-10','url':'source'})
        self.assertIsNone(result['units'])
        self.assertEqual(1000, result['child_units_lower_bound'])
        self.assertEqual(4235, result['parent_units'])
        self.assertEqual(33.09, result['reference_price'])
        result['country'] = 'DE'
        summary = supplement_summaries([result, dict(result, asin='B000000003')], ['DE'], '2026-10')[0]
        self.assertEqual(4235, summary['parent_units_deduplicated'])
        summary = supplement_summaries([result, dict(result, parent_units=4000)], ['DE'], '2026-10')[0]
        self.assertEqual(1, summary['parent_conflicts'])
        self.assertIsNone(summary['parent_units_deduplicated'])

    def test_trend_growth_requires_matching_node_and_calendar_month(self):
        base = dict(country='DE',node_id='123',source='source',scope='node sample',currency='EUR',revenue=100)
        rows = [dict(base,month='2025-10',units=100),dict(base,month='2026-09',units=150),dict(base,month='2026-10',units=200)]
        result = normalize_market_rows(rows, ['DE'])
        self.assertEqual(1, result[-1]['yoy'])
        self.assertAlmostEqual(1/3, result[-1]['mom'])
        self.assertIsNone(result[1]['mom'])
        with self.assertRaises(ValueError):
            normalize_market_rows(rows + [dict(rows[-1], units=201)], ['DE'])
        other = normalize_market_rows(rows + [dict(base,node_id='456',month='2026-10',units=20)], ['DE'])
        self.assertIsNone(other[-1]['yoy'])

    def test_every_evidence_sheet_has_substantive_home_conclusion(self):
        result = report()
        view = presentation(result)
        findings = view['sheet_conclusions']
        self.assertEqual(22, len(findings))
        home = view['sections'][0]
        for item in findings:
            self.assertTrue(item['finding'])
            self.assertTrue(any(row[0] == item['sheet'] and row[1] == item['finding'].splitlines()[0] for row in home['rows']))
        enriched = copy.deepcopy(result)
        enriched['market_trends'] = normalize_market_rows([dict(country='DE',node_id='123',source='source',scope='node sample',currency='EUR',month='2026-10',units=200,revenue=6000,node_path='Cats:Fountains',pet='猫')], ['DE'])
        updated = presentation(enriched)
        market = next(s for s in updated['sections'] if s['key'] == 'market')
        self.assertEqual(200, market['rows'][0][2])
        self.assertIn('逐月', next(s for s in updated['sections'] if s['key']=='trends')['conclusion'])


if __name__ == '__main__':
    unittest.main()
