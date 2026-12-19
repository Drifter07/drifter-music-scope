"""Exercise card insets on a synthetic 5 ms pitch grid."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/vocal-scope/scripts'))
import insets
sys.path.pop(0)


class Insets(unittest.TestCase):
    def setUp(self):
        self.c = SimpleNamespace(lang='en', f=np.full(600, 440.),
                                 lyric=[(1, 3, 'Stay')], notes=[(1, 2, 69), (2, 3, 70)])
        self.card = {'compare': [[0, 1], [1, 3]]}

    def draw(self, card, t, square=False, alpha=1):
        img = np.zeros((240, 820, 3), dtype=np.uint8)
        film = SimpleNamespace(c=self.c, square=square, r=710 if square else 786, Y=lambda _: 120)
        x = insets.widget(film, img, card, t, 0, alpha)
        self.assertGreaterEqual(film.r - x, 485)
        self.assertFalse(img[:, x - 28:].any())
        return img

    def test_shared_axes_gaps_and_reveal(self):
        self.c.f[80:100] = np.nan
        self.c.f[300] *= 2 ** (.36 / 12)
        with patch.object(insets, 'path', wraps=insets.path) as trace:
            self.draw(self.card, 1.5)
        first, tail, live = [(call.args[1], call.args[2]) for call in trace.call_args_list]
        self.assertEqual((len(first[0]), len(tail[0]), len(live[0])), (80, 100, 101))
        self.assertAlmostEqual(tail[0][0], live[0][-1])
        self.assertAlmostEqual(first[1][0], live[1][0] - 82)
        self.assertGreater(live[1][0] - live[1][-1], 10)
        self.c.f[:] = np.nan
        with patch.object(insets, 'path') as trace:
            self.draw(self.card, 3, square=True)
            trace.assert_not_called()

    def test_timer_follows_lyric_and_stops_at_release(self):
        hold = {'hold': [1.2, 2.8]}
        self.assertFalse(self.draw(hold, 1.2, alpha=0).any())
        self.c.lang = 'zh'
        self.c.lyric = [(1, 3, '留')]
        for t, expected in [(1, ['留', 'A4', '0.00']), (2.2, ['留', 'A♯4', '1.00']),
                            (3, ['留', 'A♯4', '1.60'])]:
            with patch.object(insets, 'text', wraps=insets.text) as draw:
                self.draw(hold, t, square=True)
            self.assertEqual([call.args[1] for call in draw.call_args_list][:3], expected)


if __name__ == '__main__':
    unittest.main()
