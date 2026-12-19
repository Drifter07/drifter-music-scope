"""Synthetic lead, mix and source-clock checks for the public scripts."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/vocal-scope/scripts'
HEADER = ['source_s', 'relative_s', 'f0_hz', 'mix_rms_dbfs', 'h3_pct',
          *(f'h{k}_power' for k in range(1, 9))]


def tool(cmd, *args, passes=True):
    result = subprocess.run([sys.executable, '-B', SCRIPTS / (cmd + '.py'), *map(str, args)],
                            capture_output=True, text=True)
    if (result.returncode == 0) != passes or 'Traceback' in result.stderr:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout if passes else result.stderr


def write_table(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerows([HEADER, *rows])


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.mix = self.root / 'mix.csv'
        self.stem = self.root / 'stem.csv'
        self.sheet = self.root / 'edit.json'
        self.out = self.root / 'reviewed'
        self.cues = dict(start=140, duration=.4, notes=[[.04, .4, 57]])
        write_table(self.mix, [[140 + i / 200, (i + 10) / 200, 221, -20 - i / 100,
                                75, 1, 0, 3, 0, 0, 0, 0, 0] for i in range(-10, 90)])

    def run_review(self, *args, passes=True):
        self.sheet.write_text(json.dumps(self.cues), encoding='utf-8')
        return tool('review', self.mix, self.sheet, '--out', self.out, *args, passes=passes)

    def test_aligned_stem_and_explicit_exceptions(self):
        self.cues.update(breaths=[[.045, .05]], mute_pitch=[[.05, .055]],
                         overlap=[[.055, .06]], mix_windows=[[.06, .065]])
        rows = [[5 + i / 200, (i + 20) / 200, 219.88, -55, 25, 3, 0, 1, 0, 0, 0, 0, 0]
                for i in range(-20, 100)]
        rows[20 + 13][2] = None
        rows[20 + 14][2] = 440
        rows[20 + 15][6] = -1
        write_table(self.stem, rows)
        args = ['--stem', self.stem, '--stem-origin', 135]
        self.run_review(*args)
        track = self.out / 'track.csv'
        with track.open(newline='', encoding='utf-8') as f:
            header, *data = csv.reader(f)
        self.assertEqual(header, HEADER)
        self.assertEqual(len(data), 80)
        for i, row in enumerate(data):
            self.assertEqual([float(row[k]) for k in (0, 1, 3)],
                             [140 + i / 200, i / 200, -20 - i / 100])
            if i == 12:
                self.assertEqual([float(row[k]) for k in (2, 4, 5, 7)], [221, 75, 1, 3])
            elif i == 8 or i >= 16:
                self.assertEqual([float(row[k]) for k in (2, 4, 5, 7)], [219.88, 25, 3, 1])
            else:
                self.assertEqual([row[2], *row[4:]], [''] * 10)
        info = json.loads((self.out / 'review.json').read_text())
        self.assertEqual(info['accepted'], 66)
        self.assertEqual(info['notes'][0]['frames'], 72)
        self.assertEqual(info['rejected'], dict(outside_notes=8, breaths=1, mute_pitch=1,
                                               overlap=1, missing_f0=1, outside_tolerance=1,
                                               invalid_candidate=1))
        self.assertIn(dict(start=.065, end=.07, reason='missing_f0', source='stem'),
                      info['exclusions'])
        self.run_review(*args, passes=False)
        self.out = self.root / 'with floor'
        self.run_review(*args, '--floor-db', -50)
        info = json.loads((self.out / 'review.json').read_text())
        self.assertEqual(info['accepted'], 1)
        self.assertEqual(info['rejected']['below_floor'], 66)

    def test_invalid_alignment_and_missing_stem(self):
        self.cues['mix_windows'] = [[.1, .2]]
        self.assertIn('--stem', self.run_review(passes=False))
        for origin in (135, .001):
            self.assertIn('alignment', self.run_review('--stem', self.mix, '--stem-origin',
                                                       origin, passes=False))
        self.assertFalse(self.out.exists())

    def test_strict_tolerance_never_corrects_f0(self):
        self.run_review('--tolerance', .01)
        info = json.loads((self.out / 'review.json').read_text())
        self.assertEqual(info['rejected']['outside_tolerance'], 72)
        self.assertEqual(info['accepted'], 0)
        self.assertIn('No valid', tool('compare', self.out / 'track.csv', 0, .2, .2, passes=False))

    def test_window_power_and_original_mix(self):
        source = self.root / 'synthetic mix.wav'
        t = np.arange(32000) / 32000
        wave = np.sin(2 * np.pi * np.where(t < .5, 200, 400) * t)
        wavfile.write(source, 32000, (.5 * wave).astype('float32'))
        # At source .6 s the true mix has H2. The measured rows have unequal power.
        rows = [[.6 + i / 200, i / 200, 200, -22, 0, 1, 0, 0, 0, 0, 0, 0, 0]
                for i in range(80)]
        rows[1][5:7] = [0, 3]
        rows[2][2] = None
        write_table(self.mix, rows)
        text = tool('compare', self.mix, 0, .1, .015, '--source', source)
        self.assertIn('2/3 valid', text)
        self.assertIn('F0 median 200.00 Hz', text)
        self.assertIn('H1 25.0% H2 75.0%', text)
        self.assertEqual(text.count('H1 0.0% H2 100.0%'), 2)
        self.assertIn('5 ms', tool('compare', self.mix, .001, .1, .1, passes=False))
        rows[23][0] += .001
        write_table(self.mix, rows)
        self.assertIn('continuous', tool('compare', self.mix, .1, .2, .1, passes=False))


if __name__ == '__main__':
    unittest.main()
