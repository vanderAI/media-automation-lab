import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from check_timeline import to_srt, validate, verify_preview


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.timeline = json.loads(Path("examples/timeline.json").read_text(encoding="utf-8"))

    def test_caption_export_uses_output_frames(self):
        fps, count = validate(self.timeline)
        self.assertEqual((fps, count), (24, 48))
        result = to_srt(self.timeline["captions"], fps)
        self.assertEqual(len(result.split("\n\n")), 3)
        self.assertIn("00:00:01,083 --> 00:00:02,000", result)

    def test_source_overrun(self):
        self.timeline["edits"][0]["end"] = 73
        with self.assertRaisesRegex(ValueError, "outside source"):
            validate(self.timeline)

    def test_overlapping_caption(self):
        self.timeline["captions"][1]["start"] = 11
        with self.assertRaisesRegex(ValueError, "overlaps"):
            validate(self.timeline)

    def test_unrepresentable_frame_type(self):
        self.timeline["edits"][0]["end"] = 36.0
        with self.assertRaisesRegex(ValueError, "must be an integer"):
            validate(self.timeline)

    def test_preview_frame_count_and_rate(self):
        fps, count = validate(self.timeline)
        with tempfile.TemporaryDirectory() as workdir:
            preview = Path(workdir) / "synthetic.mkv"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", "color=s=64x64:r=24",
                 "-frames:v", "48", "-c:v", "ffv1", str(preview)],
                check=True, timeout=30,
            )
            verify_preview(preview, fps, count)
            with self.assertRaisesRegex(ValueError, "47 frames"):
                verify_preview(preview, fps, count - 1)
            with self.assertRaisesRegex(ValueError, "25 fps"):
                verify_preview(preview, fps + 1, count)


if __name__ == "__main__":
    unittest.main()
