"""Synthetic regression fixtures for the overview and optional evidence."""
import json
from pathlib import Path
import tempfile
import unittest

from test_skills import REPORT, data, run


class Profile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.temp.name) / 'example'
        run(REPORT / 'profile_demo.py', cls.out)
        cls.template = (cls.out / 'profile.json').read_text(encoding='utf8')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.doc = json.loads(self.template)

    def build(self, ok=True):
        spec = self.out / 'edit.json'
        spec.write_text(json.dumps(self.doc, ensure_ascii=False), encoding='utf8')
        html = self.out / (self._testMethodName + '.html')
        run(REPORT / 'report.py', 'build', self.out / 'work', spec, html, ok=ok)
        self.assertEqual(html.exists(), ok)
        return html

    def test_known_phrases(self):
        report = data(self.out / 'profile.html')
        self.assertEqual((report['lo'], report['hi']), (52, 60))
        self.assertEqual(report['highest'], [[7.08, 7.73, 60]])
        self.assertEqual(report['longest'], [5, 6.55, 57])
        self.assertEqual(report['frequent'][0], 57)
        self.assertIsNone(report['melody'][460])
        self.assertEqual(sum(report['hist'].values()), report['count'])
        group = report['group']
        self.assertEqual(group['index'], 1)
        self.assertEqual(group['all'], sum(group['parts']))
        self.assertEqual(group['all'], sum(x is not None and x >= 56.5 for x in report['melody']))
        a, b = report['discoveries'][0]['examples']
        self.assertAlmostEqual(a['next'] - a['focus'][1], .6)
        self.assertAlmostEqual(b['next'] - b['focus'][1], .15)
        self.assertNotIn('study', report)

    def test_auto_layout_and_no_internal_notes(self):
        self.doc['traits'][0]['scratch'] = 'unpublished'
        self.doc['private_path'] = 'unpublished'
        self.doc['title'] = '</script><img src=x>'
        html = self.build()
        content = html.read_text(encoding='utf8')
        self.assertNotIn('unpublished', content)
        self.assertNotIn('autoplay', content)
        self.assertNotIn('<img src=x>', content)
        self.assertEqual(data(html)['title'], self.doc['title'])

    def test_review_without_pitch(self):
        for key in ('track', 'notes', 'note_info', 'high_midi', 'marks'):
            self.doc.pop(key)
        self.doc['discoveries'].pop()
        report = data(self.build())
        self.assertEqual(report['melody'], [])
        self.assertNotIn('hi', report)
        self.assertNotIn('group', report)

    def test_no_cross_take(self):
        self.doc['source_id'] = '0' * 64
        self.build(False)

    def test_no_stale_evidence(self):
        self.doc['track']['sha256'] = '1' * 64
        self.build(False)

    def test_no_invalid_gap(self):
        self.doc['discoveries'][0]['examples'][0]['next'] = 1.9
        self.build(False)

    def test_no_unverified_pitch_example(self):
        self.doc['discoveries'][1]['examples'][0].update(range=[.1,3], focus=[2.2,2.6])
        self.build(False)

    def test_no_missing_end(self):
        self.doc['chapters'][-1]['range'][1] = 7.
        self.build(False)

    def test_no_disordered_notes(self):
        self.doc['notes'].reverse()
        self.build(False)

    def test_no_unbounded_edit(self):
        self.doc['traits'][0]['also'] = [5, 8.1]
        self.build(False)

    def test_word_spans_and_single_notes_are_distinct(self):
        self.doc['highlights'] = [dict(title='开头', hear='连着听', range=[0, 2.5], focus=[.2, .99])]
        w = data(self.build())['highlights'][0]
        self.assertEqual(w['pitches'], [52, 55])
        self.assertAlmostEqual(w['sustain'], .35)
        self.assertAlmostEqual(w['focus'][1]-w['focus'][0], .79)

    def test_no_word_outside_replay(self):
        self.doc['highlights'] = [dict(title='开头', hear='连着听', range=[0, .5], focus=[.2, .99])]
        self.build(False)

    def test_scan_starts_an_empty_profile(self):
        draft = json.loads((self.out / 'work' / 'profile.draft.json').read_text(encoding='utf8'))
        self.assertEqual(draft['source_id'], self.doc['source_id'])
        self.assertEqual(draft['chapters'][0]['range'], [0, 8])
        self.assertFalse(draft['judgment'])
        self.doc = draft
        self.build(False)
