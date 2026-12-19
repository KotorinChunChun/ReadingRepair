import base64
import io
import json
from pathlib import Path
import tempfile
import unittest
import wave

from application import Application
from candidate_audio import clip


class AudioTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.app = Application(root, root / 'settings.json')
        self.app.save_settings({'runs_root': str(root / 'runs')})
        self.text = '昨日は舞台の上手から登場した。'
        self.job = self.app.create({'text': self.text})['id']
        self.folder = self.app.directory(self.job)

    def audio(self, label, segments):
        path = self.folder / (label + '.wav')
        with wave.open(str(path), 'wb') as audio:
            audio.setparams((1, 2, 8000, 0, 'NONE', ''))
            for value in range(1, 6):
                audio.writeframes(bytes([value, 0]) * 8000)
        (self.folder / (label + '-whisper.json')).write_text(
            json.dumps({'segments': segments}), encoding='utf-8')
        return path

    def test_independent_timing_and_context(self):
        for label, phase, start, word in [('before-2', 'before', 1, 'ジョウズ'), ('after-3', 'after', 3, '上手')]:
            self.audio(label, [{'text': '昨日は舞台の', 'start': 0, 'end': start},
                               {'text': word, 'start': start, 'end': start + 1},
                               {'text': 'から登場した', 'start': start + 1, 'end': 5}])
            result = self.app.audio(self.job, phase, surface='上手')
            self.assertEqual(result['scope'], 'segment')
            with wave.open(io.BytesIO(base64.b64decode(result['wav_base64']))) as audio:
                self.assertAlmostEqual(audio.getnframes() / 8000, 1.6, places=3)
                audio.setpos(4000)
                self.assertEqual(audio.readframes(1), bytes([start + 1, 0]))
            self.assertNotIn('scope', self.app.audio(self.job, phase))

    def test_fallback(self):
        for segments in [[], [{'text': '上手'}], [{'text': '上手上手', 'start': 1, 'end': 2}],
                         [{'text': '上手', 'start': -1, 'end': 1}], [{'text': '上手', 'start': 1, 'end': 20}]]:
            path = self.audio('before-2', segments)
            self.assertEqual(clip(path, self.text, '上手')['scope'], 'full')
        path = self.audio('before-2', [{'text': '上手', 'start': 1, 'end': 2}])
        self.assertEqual(clip(path, '上手と上手', '上手')['scope'], 'full')
        (self.folder / 'before-2-whisper.json').unlink()
        self.assertEqual(clip(path, self.text, '上手')['scope'], 'full')
        with self.assertRaises(ValueError):
            clip(path, self.text, '下手')
