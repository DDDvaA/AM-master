import unittest
from category_profiles import classify_crate
from research_reports import build_report
from research_presentation import presentation
from review_voice import voice_analysis

class CrateCategoryTests(unittest.TestCase):
 def test_crate_accessories_and_segments(self):
  self.assertEqual('excluded',classify_crate('Replacement crate tray')['status'])
  self.assertEqual('excluded',classify_crate('Dog crate cover waterproof')['status'])
  self.assertEqual('家具式狗笼',classify_crate('Wooden dog crate furniture')['type'])
  self.assertEqual('软包便携笼',classify_crate('Soft fabric foldable dog crate')['type'])
  self.assertEqual('基础折叠金属笼',classify_crate('Metal dog crate with plastic tray')['type'])
  self.assertEqual('基础折叠金属笼',classify_crate('Zusammenklappbarer Hundekäfig aus Metalldraht')['type'])
  self.assertEqual('软包便携笼',classify_crate('Tragbar weich faltbar käfig für Hund')['type'])
 def test_crate_report_never_inherits_fountain_tasks(self):
  p={'country':'DE','asin':'B000000001','title':'Metal dog crate double door','price':50,'currency':'EUR'}
  r={'country':'DE','asin':'B000000001','review_id':'R1','review_country':'DE','body':'The door latch opened.'}
  code={'R1':{'method':'AI逐条原文分析','evidence_quote':'door latch opened','bad':['门锁与逃脱'],'pet':'犬'}}
  report=build_report([p],[r],code,['DE'],'宠物用品 > 犬用品 > 狗笼')
  report['voice_analysis']=voice_analysis(report)
  report['created_at']='2026-12-03T00:00:00Z'
  view=presentation(report)
  self.assertEqual(11,len(view['sections']))
  self.assertEqual('门锁与逃脱',report['voice_analysis']['bad'][0]['theme'])
  self.assertNotIn('供水',str(report['development']))
  self.assertNotIn('饮水',str(view))
  self.assertTrue(any('门栓' in d['title'] for d in report['development']))

if __name__=='__main__':unittest.main()
