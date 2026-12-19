"""Timed regional revisions of a synthetic checkerboard and tone."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/vocal-scope/scripts'
sys.path.insert(0, str(SCRIPTS))
try:
    from mask import filters
    from verify import packet_signature
finally:
    sys.path.pop(0)


def luma(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-an',
                                   '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
    return np.frombuffer(raw, np.uint8).reshape(25, 96, 160).astype(float)


class Mask(unittest.TestCase):
    def test_timed_patches_and_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            src, sheet, dst = (work / s for s in ('approved.mp4', 'masks.json', 'revised.mp4'))
            x, y = np.indices((96, 160))
            board = (40 + 160 * ((x//4 + y//4) % 2)).astype(np.uint8)
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray',
                            '-s', '160x96', '-r', '25', '-i', 'pipe:0', '-f', 'lavfi', '-i',
                            'sine=frequency=480:duration=1', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', str(src)], input=board.tobytes()*25, check=True)
            cmd = [sys.executable, '-B', str(SCRIPTS / 'mask.py'), str(src), str(sheet), str(dst)]
            rows = [[.2, .6, 0, 0, 48, 32], [.2, .4, 128, 64, 32, 32]]
            sheet.write_text(json.dumps({'size': [160, 96], 'masks': rows}))
            report = json.loads(subprocess.check_output(cmd))
            self.assertEqual(report['frames'], 25)
            self.assertEqual(packet_signature(src), packet_signature(dst))
            delta = abs(luma(dst) - luma(src))
            for first, stop, x, y, w, h in ((5, 15, 0, 0, 48, 32), (5, 10, 128, 64, 32, 32)):
                patch = delta[first:stop, y:y+h, x:x+w]
                self.assertGreater(patch.mean(axis=(1, 2)).min(), 50)
                patch[:] = 0
            self.assertLess(delta.max(), 12)
            saved = dst.read_bytes()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(dst.read_bytes(), saved)

    def test_invalid_regions(self):
        for row in ([0, .21, 0, 0, 16, 16], [0, 2, 0, 0, 16, 16], [0, 1, 1, 0, 16, 16],
                    [0, 1, 150, 0, 16, 16], [0, 1, '0:0', 0, 16, 16], [0, 1, 0, 0, 0, 16]):
            with self.subTest(row=row), self.assertRaises(ValueError):
                filters({'size': [160, 96], 'masks': [row]}, [160, 96], 25)


if __name__ == '__main__':
    unittest.main()
