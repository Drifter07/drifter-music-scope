"""Local delivery tests using a seven-second synthetic source."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills/vocal-scope'


def check(*args, passes=True):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if (p.returncode == 0) != passes:
        raise AssertionError(p.stdout + p.stderr)
    return p.stdout


def tool(cmd, *args, **kwargs):
    return check(sys.executable, '-B', SKILL / 'scripts' / (cmd + '.py'), *args, **kwargs)


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.temp.name)
        cls.demo = cls.work/'test.mp4'
        cls.csv = cls.work/'analysis/frames.csv'
        tool('demo', cls.demo)
        tool('measure', cls.demo, '--start', 0, '--end', 7, '--low', 180, '--high', 400,
             '--out', cls.csv.parent)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_preserve_packets(self):
        common = ['--start', 0, '--duration', 7, '--audio-copy', self.demo]
        for codec in ('copy', 'aac'):
            out = self.work/(codec+'.mp4')
            check('ffmpeg', '-v', 'error', '-i', self.demo, '-c:v', 'copy', '-c:a', codec, out)
            identical = codec == 'copy'
            report = json.loads(tool('verify', self.demo, out, *common, passes=identical))
            self.assertEqual(report['outputs'][0]['tests']['audio_copy'], identical)

    def test_picture_and_wrong_language(self):
        cue = SKILL/'assets/phrase.json'
        film = self.work/'film.mp4'
        args = [self.demo, self.csv, cue, film, '--shape', 'wide', '--lang']
        tool('render', *args, 'en')
        good = json.loads(tool('proof', *args, 'en'))
        self.assertEqual(good['frames'], 175)
        self.assertTrue(good['passed'])
        bad = json.loads(tool('proof', *args, 'zh', passes=False))
        self.assertGreater(bad['regions']['analysis']['failed_frames'], 0)

    @unittest.skipUnless(sys.platform == 'darwin', 'AppKit is available on macOS')
    def test_just_wide(self):
        issue = json.loads((SKILL/'assets/issue.json').read_text())
        issue['trace'] = 'analysis/frames.csv'
        manifest = self.work/'issue.json'
        manifest.write_text(json.dumps(issue))
        out = self.work/'series'
        args = ['sh', SKILL/'scripts/run.sh', 'series', manifest, out, '--shape']
        check(*args, 'invalid', passes=False)
        self.assertFalse(out.exists())
        check(*args, 'wide')
        self.assertEqual(sorted(str(p.relative_to(out)) for p in out.rglob('*.jpg')),
                         ['000/EN/cover-16x9.jpg', '000/ZH/cover-16x9.jpg'])


if __name__ == '__main__':
    unittest.main()
