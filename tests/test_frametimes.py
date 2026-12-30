import tempfile
import unittest
from pathlib import Path

from scripts.frametimes import summarize


class FrameTests(unittest.TestCase):
    def capture(self, durations, interval=None):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / 'frames.csv'
        with path.open('w') as log:
            log.write('os,cpu\nLinux,test\nfps,frametime,elapsed\n')
            stamp = 500_000_000
            for ms in durations:
                stamp += (ms if interval is None else interval) * 1_000_000
                log.write(f'100,{ms},{stamp}\n')
        return path

    def test_tails(self):
        path = self.capture([10] * 9900 + [20] * 90 + [100] * 10)
        stats = summarize(path, 16.667)
        self.assertEqual(stats[:2], (10000, 101.8))
        self.assertEqual(stats[3:], (1000 / 28, 10, 10, 10, 20, 100, 1))

    def test_exclude_first_only_for_elapsed_check(self):
        path = self.capture([500] + [10] * 999)
        self.assertEqual(summarize(path, 16.667)[4], 2)

    def test_bad_logs(self):
        for interval in (0, -1, 100):
            with self.subTest(interval=interval), self.assertRaises(ValueError):
                summarize(self.capture([10] * 1000, interval), 16.667)
        for row in ('1,nan,11000000000', '1,0,11000000000', '1,10'):
            path = self.capture([10] * 1000)
            with path.open('a') as log:
                print(row, file=log)
            with self.subTest(row=row), self.assertRaises(ValueError):
                summarize(path, 16.667)
