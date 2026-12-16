import unittest
from app.statistics import human_statistics, paired_delong, signed_test

class StatisticsTest(unittest.TestCase):
    def test_empty(self):
        for v in human_statistics([],[]).values():
            self.assertEqual(v['n'],0)
            self.assertIsNone(v['p_unilateral'])
    def test_paired_professionals(self):
        rows=[]
        for p in ['A','B','C']:
            for phase,decision,seconds in [('pre',0,60),('post',1,30)]:
                rows.append(dict(participant=p,phase=phase,truth=1,decision=decision,seconds=seconds))
        r=human_statistics(rows,[{'score':80},{'score':90}])
        self.assertEqual(r['I4']['n'],3)
        self.assertEqual(r['I4']['diferencia_media'],1)
        self.assertEqual(r['I5']['n'],0)
        self.assertEqual(r['I6']['diferencia_media'],.5)
        self.assertEqual(r['I3']['diferencia_media'],17)
        self.assertEqual(signed_test([0,0])['p_unilateral'],1)
    def test_delong(self):
        r=paired_delong([0,0,1,1],[.1,.4,.8,.9],[.2,.8,.4,.9])
        self.assertGreater(r['diferencia_auc'],0)
        self.assertGreaterEqual(r['p_unilateral'],0)
