import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

scripts = Path(__file__).resolve().parents[1] / 'scripts'
spec = importlib.util.spec_from_file_location('diag', scripts / 'vrc-diag.py')
diag = importlib.util.module_from_spec(spec)
with patch.object(sys, 'path', [str(scripts), *sys.path]):
    spec.loader.exec_module(diag)


class Diagnostics(unittest.TestCase):
    def journal(self, output, previous=False):
        with patch.object(diag.subprocess, 'run', return_value=SimpleNamespace(
                stdout=output, returncode=0)):
            return diag.journal(0, 100, True, previous)

    def test_journal(self):
        self.assertNotIn('message_matches', self.journal(''))
        result = self.journal('1.0 NVRM: Xid\n900.0 SECRET VK_ERROR_OUT_OF_DEVICE_MEMORY\n'
                              '901.0 Failed to allocate NVKMS video memory\n', True)
        self.assertNotIn('SECRET', str(result))
        self.assertEqual(result['message_matches']['xid'], 0)
        self.assertEqual(result['message_matches']['vulkan_oom'], 1)
        self.assertEqual(result['message_matches']['nvkms_fallback'], 1)

    def test_inputs(self):
        self.assertIsNone(diag.frames('', 90))
        self.assertIsInstance(diag.frames('/does/not/exist.csv', None), str)
        self.assertNotIn('SECRET', str(diag.flags(['+auth', 'SECRET', 'DXVK_CONFIG=SECRET'])))
        with tempfile.TemporaryDirectory() as folder, patch.object(diag, 'CFG', Path(folder)):
            root = Path(folder) / 'wayvr/conf.d'
            root.mkdir(parents=True)
            (root / 'a.yaml').write_text('screen_max_height: 720')
            (root / 'zzz-player-vram.yaml').write_text('screen_max_height: 900')
            self.assertEqual(diag.config_view()['wayvr_estimate_only']['screen_max_height'], 900)

    def test_gpu(self):
        output = '# gpu pid type sm mem enc dec jpg ofa fb ccpm command\n0 27 G 1 0 0 0 - - 293 0 SECRET'
        with patch.object(diag, 'cmd', return_value=output), patch.object(diag, 'family', return_value=['other']):
            self.assertEqual(diag.gpu_clients(), [{'gpu': 0, 'family': ['other'], 'fb_MiB': 293}])
