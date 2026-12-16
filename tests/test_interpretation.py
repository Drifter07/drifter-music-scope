"""Regression tests use generated material only."""
import base64
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import wave

import numpy as np
from test_skills import REPORT, data, run

sys.path.insert(0,str(REPORT))
from interpretation import arrival


def pcm(url):
    with wave.open(io.BytesIO(base64.b64decode(url.split(',')[1]))) as audio:
        return np.frombuffer(audio.readframes(audio.getnframes()),'<i2').astype(float)/32767


class Interpretation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)/'signal'
        run(REPORT/'interpretation_demo.py',cls.out)
        cls.html = cls.out/'interpretation.html'
        cls.template = (cls.out/'interpretation.json').read_text(encoding='utf8')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.doc = json.loads(self.template)
        self.last = self.doc['sections'][-1]

    def render(self, ok=True, source='demo.wav'):
        edit = self.out/'edit.json'
        edit.write_text(json.dumps(self.doc),encoding='utf8')
        out = self.out/(self._testMethodName+'.html')
        run(REPORT/'report.py','build',self.out/'work',edit,out,'--check-source',self.out/source,ok=ok)
        self.assertEqual(out.exists(),ok)
        return out

    def test_tone_intervention(self):
        book = data(self.html)
        y = [pcm(c['sound']) for c in book['clips'] if c['kind']=='示意音']
        self.assertTrue(np.array_equal(y[0][:14400],y[1][:14400]))
        self.assertFalse(np.array_equal(y[0],y[1]))
        cut = next(c for c in book['clips'] if c['kind']=='剪辑')
        self.assertAlmostEqual(cut['duration'],3.51)
        self.assertEqual(len(pcm(cut['sound'])),84240)

    def test_blind_match(self):
        pair = data(self.html)['pairs'][0]
        a,b = map(pcm,pair['audio'])
        self.assertEqual(len(a),7200)
        self.assertAlmostEqual(np.mean(a*a),np.mean(b*b),places=5)
        self.assertLess(max(abs(b)),.95)

    def test_missing_frame_resets_arrival(self):
        q = list(enumerate([63,64.9,None]+[65]*10))
        self.assertAlmostEqual(arrival(q,65,.005),.015)
        self.assertIsNone(arrival(q[:-1],65,.005))

    def test_refuse_mismatched_source(self):
        self.render(False,source='profile.json')

    def test_incomplete_reading(self):
        self.doc['alternative']=''
        self.render(False)

    def test_reject_empty_track(self):
        self.doc.pop('track')
        self.render(False)

    def test_require_actual_replay(self):
        self.last['clips'].pop(0)
        self.render(False)

    def test_refuse_unequal_match(self):
        self.last['clips'][1]['match'][0][1]=1.35
        self.render(False)

    def test_bad_splice(self):
        self.last['clips'][2]['cut']=[2,4]
        self.render(False)

    def test_escape_author_text(self):
        self.doc['question']='</h1><script>alert(0)</script>'
        body=self.render().read_text(encoding='utf8')
        self.assertNotIn('<script>alert(0)',body)
        self.assertIn('&lt;script&gt;',body)

    def test_measured_figures(self):
        self.last['figures'].extend([
           dict(type='pulse',title='Low',caption='Band',start=.1,beat=.5,count=14,split=7),
           dict(type='paths',title='Shape',caption='Rise',scale=[-1,1],grid=[[0,'A']],
                rows=[dict(name='A',span=[1.1,1.4],relative=57,arrival=True)]),
           dict(type='partials',title='Partials',caption='Power',
                rows=[dict(name='A',span=[1.1,1.4]),dict(name='B',span=[5.1,5.4])])])
        calc = data(self.render())['measurements']
        self.assertEqual(len(calc[-4]['pulse_counts']),9)
        self.assertEqual(calc[-3]['arrival_seconds'],[0,0,0])
        self.assertGreater(calc[-1]['h3_8'],calc[-2]['h3_8'])
