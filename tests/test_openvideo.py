import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from openvideo import parser, trim, reels, subtitles, batch_reels, transcode


class ArgumentsTest(unittest.TestCase):
    def test_trim_options(self):
        args = parser().parse_args(['trim', 'in.mp4', 'out.mp4', '--start', '1.5', '--duration', '2'])
        self.assertEqual(args.start, 1.5)
        self.assertEqual(args.duration, 2)

    def test_invalid_duration(self):
        with self.assertRaises(SystemExit):
            parser().parse_args(['trim', 'in.mp4', 'out.mp4', '--duration', 'nan'])


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg and FFprobe required')
class IntegrationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'sample.mp4'
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i',
                        'color=c=blue:s=320x240:r=10:d=2', '-c:v', 'libx264',
                        '-pix_fmt', 'yuv420p', str(self.source)], check=True)

    def probe(self, path):
        return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams',
                                                   '-show_format', '-of', 'json', str(path)]))

    def test_trim(self):
        out = trim(self.source, self.root / 'trim.mp4', .5, 1)
        self.assertAlmostEqual(float(self.probe(out)['format']['duration']), 1.0, delta=.15)

    def test_reels_size(self):
        out = reels(self.source, self.root / 'vertical.mp4')
        stream = self.probe(out)['streams'][0]
        self.assertEqual((stream['width'], stream['height']), (1080, 1920))

    def test_subtitles(self):
        srt = self.root / 'captions with spaces.srt'
        srt.write_text('1\n00:00:00,000 --> 00:00:01,000\nHello\n', encoding='utf-8')
        out = subtitles(self.source, self.root / 'captioned.mp4', srt)
        self.assertTrue(self.probe(out)['streams'])

    def test_refuses_overwrite_and_same_input(self):
        with self.assertRaises(ValueError):
            transcode(self.source, self.source)
        target = self.root / 'existing.mp4'
        target.write_bytes(b'unchanged')
        with self.assertRaises(FileExistsError):
            reels(self.source, target)
        self.assertEqual(target.read_bytes(), b'unchanged')

    def test_batch(self):
        out = self.root / 'exports'
        self.assertEqual(batch_reels(self.root, out), [])
        self.assertTrue((out / 'sample.mp4.reels.mp4').is_file())


if __name__ == '__main__':
    unittest.main()
