"""Integration tests using only locally synthesized media and fresh paths."""
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "skills/song-performance-report/scripts"
FILM = ROOT / "skills/vocal-scope"


def run(script, *args, ok=True):
    p = subprocess.run([sys.executable, "-B", str(script), *map(str, args)],
                       capture_output=True, text=True)
    if (p.returncode == 0) != ok:
        raise AssertionError(p.stdout + p.stderr)
    return p.stderr


def data(path):
    html = path.read_text(encoding="utf-8")
    doc = re.search(r'<script[^>]*id="data"[^>]*>(.*?)</script>', html, re.S)
    return json.loads(doc[1])


class Portrait(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.temp.name) / "demo"
        cls.work = cls.out / "work"
        run(REPORT / "demo.py", cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.review = json.loads((self.out/"review.json").read_text(encoding="utf-8"))

    def build(self, name, *args, ok=True):
        path = self.out / (name+".json")
        path.write_text(json.dumps(self.review), encoding="utf-8")
        html = path.with_suffix(".html")
        err = run(REPORT/"report.py", "build", self.work, path, html, *args, ok=ok)
        if not ok:
            self.assertFalse(html.exists())
            return err
        return data(html)

    def test_known_signal(self):
        d = data(self.out / "report.html")
        self.assertEqual(len(d["mix"]), 800)
        self.assertEqual(len(d["pitch_MIDI"]), 1600)
        self.assertIsNone(d["pitch_MIDI"][0])
        axes = d["radar"]["axes"]
        self.assertAlmostEqual(axes[0]["b"], 0, delta=.3)
        self.assertEqual(axes[1]["b"]-axes[1]["a"], 450)
        self.assertGreater(axes[3]["b"], axes[3]["a"])
        self.assertGreater(axes[4]["b"], 50)
        self.assertNotIn("source_id", d)

    def test_sparse_grid(self):
        self.review["contour"]="half.csv"
        with (self.work/"known.csv").open() as f, (self.work/"half.csv").open("w",newline="") as g:
            w = csv.writer(g)
            rows = csv.reader(f)
            w.writerow(next(rows))
            w.writerows(row for row in rows if not round(float(row[0])*200)%2)
        d=self.build("half")
        self.assertEqual(d["pitch_step"], .01)
        a=d["comparisons"][0]["items"][0]
        self.assertEqual(a["step"], .01)
        self.assertEqual(len(a["values"]),360)
        self.assertTrue(all(v is not None for v in a["values"][90:180]))

    def test_compact_without_pitch(self):
        self.review.pop("contour")
        self.review.pop("measured_pair")
        self.review["comparisons"] = []
        self.review["title"] = 'A </script> & B'
        self.assertEqual(self.build("compact","--layout","compact")["title"],self.review["title"])
        self.assertEqual(self.build("brief")["pitch_MIDI"],[])

    def test_decimal_boundaries(self):
        self.review["practice"] = [3.4, 3.8]
        self.review["comparisons"][0]["items"][0]["focus"] = [1.1, 1.15]
        self.assertEqual(self.build("boundaries")["practice"],[3.4,3.8])

    def test_unsupported_claims(self):
        self.review["stage"] = self.review["moments"][0]
        self.assertIn("No visual", self.build("stage",ok=False))
        self.review["stage"]=None
        self.review["sections"][-1]["end"]=7.9
        self.assertIn("Missing last",self.build("short",ok=False))
        self.review["sections"][-1]["end"]=8
        self.review.pop("contour")
        self.assertIn("reviewed F0",self.build("unsupported",ok=False))


class Film(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            source=folder/"synthetic.mp4"
            work=folder/"analysis"
            fixture=FILM/"assets/phrase.json"
            run(FILM/"scripts/demo.py",source)
            run(FILM/"scripts/measure.py",source,"--start",0,"--end",7,
                "--low",180,"--high",400,"--out",work)
            preview=folder/"frame.png"
            run(FILM/"scripts/render.py",source,work/"frames.csv",fixture,preview,
                "--lang","en","--shape","wide","--preview",5.96)
            self.assertTrue(preview.read_bytes().startswith(b'\x89PNG'))
            midi=folder/"song.mid"
            run(FILM/"scripts/midi.py",source,work/"frames.csv",fixture,midi)
            self.assertEqual(midi.read_bytes()[:4],b'MThd')


if __name__ == "__main__":
    unittest.main()
