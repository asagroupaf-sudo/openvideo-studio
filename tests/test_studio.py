"""Smoke test for launching the desktop app and exporting a clip."""
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
class StudioTest(unittest.TestCase):
    def test_launch_and_trim(self):
        try:
            import tkinter as tk
            from studio import Studio
        except ImportError:
            self.skipTest('Tkinter unavailable')
        try:
            app = Studio()
        except tk.TclError as exc:
            self.skipTest(f'Display unavailable: {exc}')
        self.addCleanup(app.destroy)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'input.mp4'
            output = Path(tmp) / 'output.mp4'
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i',
                            'color=blue:s=320x240:r=10:d=2', '-c:v', 'libx264',
                            '-pix_fmt', 'yuv420p', str(source)], check=True)
            app.update()
            self.assertEqual(str(app.run_button['state']), 'normal')
            app.mode.set('Trim video')
            app.source.set(str(source))
            app.destination.set(str(output))
            app.start.set('0')
            app.duration.set('1')
            with patch('studio.messagebox.showerror') as error:
                app.run()
                deadline = time.monotonic() + 15
                while app.running and time.monotonic() < deadline:
                    app.update()
                    time.sleep(.02)
                self.assertFalse(app.running, 'Export timed out')
                error.assert_not_called()
            self.assertTrue(output.is_file())
            self.assertTrue(app.status.get().startswith('Export finished:'))
