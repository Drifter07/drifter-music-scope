"""Cue timing tests with the public demo sheet and synthetic 5 ms measurements."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / 'skills/vocal-scope'
sys.path.insert(0, str(SKILL / 'scripts'))
try:
    import render
finally:
    sys.path.pop(0)

BLANK = ('—', '—')


class RenderCues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        work = Path(temp.name)
        cls.source = work / 'synthetic.mp4'
        cls.source.touch()  # Cue loading precedes any media decoding.
        cls.sheet = work / 'take.json'
        cls.table = work / 'frames.csv'
        cls.example = (SKILL / 'assets/phrase.json').read_text(encoding='utf-8')
        samples = round(json.loads(cls.example)['duration'] * 200)
        with cls.table.open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['source_s', 'f0_hz'] + [f'h{i}_power' for i in range(1, 9)])
            writer.writerows([i / 200, 220, 1] + [0] * 7 for i in range(samples))

    def setUp(self):
        self.meta = json.loads(self.example)
        self.card = self.meta['cards'][1]

    def load(self, lang='en'):
        self.sheet.write_text(json.dumps(self.meta), encoding='utf-8')
        return render.load(self.source, self.table, self.sheet, lang)

    def test_tones_follow_voice_past_card_end(self):
        self.card['until'] = 5.2
        tone = {'at': 5, 'until': 6.4, 'zh': ['轻混感', '明亮'], 'en': ['Light mix', 'Bright']}
        self.meta['tones'] = [tone]
        self.meta['overlap'] = [[5.6, 5.8]]
        self.meta['mute_pitch'] = [[6, 6.2]]
        for lang in ('zh', 'en'):
            c = self.load(lang)
            self.assertEqual([tuple(row) for row in c.notes if row[0] >= 5],
                             [(5, 5.6, 64), (5.8, 6.6, 64)])
            for t in (4.96, 5, 5.4, 5.6, 5.8, 6, 6.2, 6.4):
                with self.subTest(lang=lang, t=t):
                    masked = t in (5.6, 6)
                    expected = BLANK if masked or t < 5 or t >= 6.4 else tuple(tone[lang])
                    self.assertEqual(render.voice_at(c, c.cards[1], t, False), expected)
                    i = round(t * 200)
                    self.assertEqual(np.isnan(c.f[i]), masked)
                    self.assertEqual(c.power[i].any(), not masked)
            self.assertEqual(render.voice_at(c, c.cards[1], 5.4, True), BLANK)

    def test_explicit_empty_tones_override_legacy_labels(self):
        del self.meta['tones']
        for card in self.meta['cards']:
            card['en'] += ['Light mix', 'Bright']
            card['zh'] += ['轻混感', '明亮']
        c = self.load()
        self.assertEqual(render.voice_at(c, c.cards[1], 5.2, False), ('Light mix', 'Bright'))
        self.meta['tones'] = []
        c = self.load()
        self.assertEqual(render.voice_at(c, c.cards[1], 5.2, False), BLANK)

    def test_lead_identification_stays_out_of_voice_labels(self):
        self.card['lead'] = {'zh': '主唱', 'en': 'Lead'}
        self.load()
        self.meta['tones'] = [{'at': 5, 'until': 6, 'zh': ['主唱', '—'], 'en': ['Lead', '—']}]
        for lang in ('zh', 'en'):
            with self.subTest(lang=lang), self.assertRaises(ValueError):
                self.load(lang)

    def test_unreviewed_tension_has_no_annotations(self):
        self.meta['tension'] = []
        with self.assertRaises(ValueError):
            self.load()  # Demo points still present.
        del self.meta['points']
        self.assertEqual(self.load().arc, [])
        self.meta['peak'] = 5.6
        with self.assertRaises(ValueError):
            self.load()

    def test_camera_interpolates_until_a_cut(self):
        card = {'focus': [.3, .7]}
        self.assertEqual(render.framing({}, card, 0), (.3, .7, 1))
        self.meta['camera'] = [[0, .5, .45, .9], [1.6, .6, .5, .74], [2, .5, .45, .9, 'cut']]
        c = self.load()
        for t, expected in [(.8, (.55, .475, .82)), (1.96, (.6, .5, .74)), (2, (.5, .45, .9))]:
            with self.subTest(t=t):
                np.testing.assert_allclose(render.framing(c.meta, card, t), expected)

    def test_hold_must_fit_both_word_and_card(self):
        del self.card['compare'], self.card['legend']
        self.card['hold'] = [5, 6.6]
        self.load()
        self.card['hold'] = [4.8, 5.2]  # Two adjacent lyrics.
        with self.assertRaises(ValueError):
            self.load()
        self.card.update(hold=[5, 6.6], until=6)
        with self.assertRaises(ValueError):
            self.load()

    def test_insets_are_mutually_exclusive(self):
        del self.card['legend']
        options = {'compare': self.card.pop('compare'), 'detail': [.5, .5, .2], 'hold': [5, 6.6]}
        for omit in options:
            pair = {key: value for key, value in options.items() if key != omit}
            self.meta['cards'][1] = {**self.card, **pair}
            with self.subTest(pair=list(pair)), self.assertRaises(ValueError):
                self.load()

    def test_reject_overlapping_passages(self):
        self.card['compare'] = [[1.8, 2.8], [2.4, 3.4]]
        with self.assertRaises(ValueError):
            self.load()

    def test_freeze_and_fade_bounds(self):
        self.meta['freezes'] = [[2.4, 2.8, 2.32]]
        self.meta['audio'] = {'gain_db': -1.5, 'fade_in': .04, 'fade_out': .25}
        self.load()
        for changes in ({'freezes': [[2.4, 2.8, 2.44]]},
                        {'freezes': [[2.4, 2.8, 2.32], [1, 1.2, 1]]},
                        {'audio': {'fade_in': 4, 'fade_out': 4}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.meta = {**json.loads(self.example), **changes}
                self.load()


if __name__ == '__main__':
    unittest.main()
