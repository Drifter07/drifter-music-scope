"""Run via python3 -m unittest discover -s tests -v. Synthetic recordings only."""
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from test_skills import REPORT, FILM, run, data

sys.path.insert(0, str(REPORT))
from bridge import transfer
from study import digest
from report import result


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.dest = Path(cls.temp.name)/"example"
        cls.work = cls.dest/"work"
        cls.film = cls.dest/"film"
        run(REPORT/"study_demo.py", cls.dest)
        run(FILM/"scripts/measure.py", cls.dest/"demo.wav",
            "--start", .5, "--end", 7.5, "--low", 80, "--high", 860, "--out", cls.film)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.r = read(self.dest/"study.json")
        self.proof = self.r["study"]["review"]

    def test_annotation_index_and_core(self):
        self.r['note_study'] = dict(notes=[[1,2.1,57],[5,6.55,57]],basis='Oscillators',insight='Known A3',high_midi=57)
        a,b = self.r['comparisons'][0]['items']
        a['core'] = [1.1,2]
        b['core'] = [5.1,6.3]
        output, _ = result(self.work, self.r, True)
        self.assertEqual([r['ms'] for r in output['note_study']['notes']], [1100,1550])
        self.assertEqual([i['metrics']['core'] for i in output['comparisons'][0]['items']], [900,1200])
        self.assertGreater(output['sections'][0]['metrics']['high'], 100)

    def test_invalid_boundaries(self):
        self.r['note_study'] = dict(notes=[[1,2.1,57],[2,3,57]],basis='partial',insight='overlap')
        with self.assertRaisesRegex(ValueError, 'annotated note'):
            result(self.work, self.r, True)
        self.setUp()
        for item in self.r['comparisons'][0]['items']:
            item['core'] = [0,8]
        with self.assertRaisesRegex(ValueError, 'core inside'):
            result(self.work, self.r, True)

    def test_harmonic_bands_recomputed(self):
        self.r['comparisons'][1]['harmonics8'] = True
        self.r['comparisons'][0]['bands'] = [1,2]
        doc = self.dest/'bands.json'
        doc.write_text(json.dumps(self.r))
        html = self.dest/'bands.html'
        run(REPORT/'report.py','build',self.work,doc,html,'--layout','study',
            '--check-source',self.dest/'demo.wav')
        out = data(html)
        self.assertNotIn('bands', out['comparisons'][0])
        for r in out['comparisons'][1]['bands']:
            self.assertAlmostEqual(sum(r['pct']), 100, delta=.01)
            self.assertGreater(r['upper'], 10)
            self.assertEqual(r['n'], 90)

    def test_duration_and_gap(self):
        out = data(self.dest/"study.html")
        a, b = [row["metrics"] for row in out["comparisons"][0]["items"]]
        self.assertEqual((a["ioi"], b["ioi"]), (1700, 1700))
        self.assertEqual((a["gap"], b["gap"]), (600, 150))
        self.assertEqual(b["ms"]-a["ms"], 450)
        self.assertEqual(out["overall"]["total"], 1600)
        self.assertNotIn("review", out["study"])
        self.assertNotIn("contour", out)

    def test_broken_evidence(self):
        for field in ("source_id", "sha256"):
            self.setUp()
            self.proof[field] = "wrong"
            with self.assertRaisesRegex(ValueError, "does not match"):
                result(self.work, self.r, True)
        self.setUp()
        self.proof["spans"][0]["range"][0] = 2
        with self.assertRaisesRegex(ValueError, "outside"):
            result(self.work, self.r, True)

    def test_untouched_measurements_are_not_a_review(self):
        raw = self.work/"raw.csv"
        shutil.copyfile(self.film/"frames.csv", raw)
        self.r["contour"] = raw.name
        self.proof["sha256"] = digest(raw)
        for mode in [True, False]:
            with self.assertRaisesRegex(ValueError, "two-column"):
                result(self.work, self.r, mode)

    def test_incomplete_or_duplicated_evidence(self):
        self.r["comparisons"][1] = self.r["comparisons"][0]
        with self.assertRaisesRegex(ValueError, "Duplicated"):
            result(self.work, self.r, True)
        self.setUp()
        self.r["comparisons"].clear()
        with self.assertRaisesRegex(ValueError, "comparison"):
            result(self.work, self.r, True)
        self.setUp()
        self.r["sections"][0]["status"] = "uncertain"
        with self.assertRaisesRegex(ValueError, "excluded"):
            result(self.work, self.r, True)
        self.setUp()
        self.r["comparisons"][0].pop("alternative")
        with self.assertRaisesRegex(ValueError, "alternative"):
            result(self.work, self.r, True)

    def test_declared_grid_protects_denominator(self):
        with (self.work/"known.csv").open() as file:
            rows = list(csv.reader(file))
        with (self.work/"even.csv").open("w", newline="") as file:
            csv.writer(file).writerows([rows[0]]+[r for r in rows[1:] if round(float(r[0])*200)%2==0])
        self.r["contour"] = "even.csv"
        self.proof["sha256"] = digest(self.work/"even.csv")
        with self.assertRaisesRegex(ValueError, "Sparse"):
            result(self.work, self.r, True)

    def test_sensitivity_uses_original(self):
        self.r["comparisons"][1]["probe_hz"] = 220
        doc = self.dest/"probe.json"
        doc.write_text(json.dumps(self.r))
        html = self.dest/"probe.html"
        args = ["build", self.work, doc, html, "--layout", "study", "--check-source"]
        err = run(REPORT/"report.py", *args, self.work/"media.m4a", ok=False)
        self.assertIn("matching original", err)
        run(REPORT/"report.py", *args, self.dest/"demo.wav")
        front, back = data(html)["study"]["checks"]
        self.assertEqual([v["window"] for v in front["trials"]], [48,64,80])
        for a,b in zip(front["trials"],back["trials"]):
            self.assertLess(a["width"], 2)
            self.assertGreater(b["width"], 40)

    def test_no_pitch_no_inference(self):
        self.r.pop("note_study")
        self.r.pop("contour")
        self.r.pop("measured_pair")
        self.r["study"].pop("review")
        for pair in self.r["comparisons"]:
            pair["mode"] = "listen"
        d, _ = result(self.work, self.r, True)
        self.assertEqual(d["pitch_MIDI"], [])
        self.assertNotIn("hz", d["overall"])
        self.assertIn("level", d["overall"])

    def test_bridge_original_time_masks_and_hashes(self):
        meta = read(self.film/"summary.json")
        cue = self.dest/"cue.json"
        cue.write_text(json.dumps(dict(start=.5, duration=7,
                                       breaths=[[.7,.9]], mute_pitch=[[1,1.1]])))
        approval = self.dest/"approval.json"
        good = dict(source_id=meta["source_sha256"], sheet_sha256=digest(cue),
                    frames_sha256=meta["frames_sha256"],
                    spans=[dict(range=[1,2],basis="Known oscillator, check masked offsets.")])
        for field in ["source_id", "frames_sha256", "sheet_sha256"]:
            approval.write_text(json.dumps({**good,field:"wrong"}))
            with self.assertRaises(ValueError):
                transfer(self.film, cue, self.work, approval)
            self.assertFalse((self.work/"reviewed.csv").exists())
        approval.write_text(json.dumps(good))
        transfer(self.film, cue, self.work, approval)
        path = self.work/"reviewed.csv"
        self.assertEqual(digest(path), read(self.work/"reviewed.json")["sha256"])
        with path.open() as f:
            times = [float(row["source_s"]) for row in csv.DictReader(f)]
        self.assertTrue(times and min(times)<1.2 and max(times)>1.6)
        self.assertTrue(all(1<=t<2 and not (1.2<=t<1.4 or 1.5<=t<1.6) for t in times))
        with self.assertRaisesRegex(ValueError, "Preserve"):
            transfer(self.film, cue, self.work, approval)


if __name__ == "__main__":
    unittest.main()
