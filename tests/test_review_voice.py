import unittest
from research_reports import build_report
from review_voice import voice_analysis


class VoiceTests(unittest.TestCase):
    def payload(self, quote='pump stopped', **code):
        product={'country':'DE','asin':'B000000001','title':'Cat water fountain','price':30,'currency':'EUR'}
        review={'country':'DE','asin':'B000000001','review_id':'R1','review_country':'DE','rating':5,'body':'Quiet but pump stopped. Dog will not drink.'}
        coding={'R1':{'method':'AI逐条原文分析','evidence_quote':quote,'good':['静音'],'bad':['供水可靠'],'pet':'犬',**code}}
        return build_report([product],[review],coding,['DE'],'Pet > Cats > Water Fountain')

    def test_high_star_has_negative_and_method_is_honest(self):
        report=self.payload()
        self.assertEqual('AI逐条原文分析',report['reviews'][0]['coding_status'])
        self.assertEqual(0,report['review_coverage']['human_coded'])
        self.assertEqual(1,report['review_coverage']['ai_analyzed'])
        voice=voice_analysis(report)
        self.assertEqual(1,voice['bad'][0]['count'])
        self.assertEqual(['R1'],voice['high_star_with_pain'])
        self.assertEqual(1,next(r for r in voice['pets'] if r['pet']=='犬')['reviewed'])

    def test_reject_invented_quote_and_theme_quote(self):
        with self.assertRaises(ValueError):self.payload(quote='not in review')
        with self.assertRaises(ValueError):self.payload(evidence_by_theme={'供水可靠':'unsubstantiated'})

    def test_excluded_and_duplicate_themes_do_not_inflate_denominator(self):
        report=self.payload(bad=['供水可靠','供水可靠'])
        self.assertEqual(1,voice_analysis(report)['bad'][0]['count'])
        excluded=self.payload(exclude='accessory')
        self.assertEqual(0,voice_analysis(excluded)['reviewed'])
        self.assertEqual([],voice_analysis(excluded)['bad'])


if __name__=='__main__':unittest.main()
