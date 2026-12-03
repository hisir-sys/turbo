import unittest
from pathlib import Path
import sys

SCRIPTS = Path(__file__).parents[1] / "skills" / "public-reel-intelligence" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from inspect_media import combine_frame_times


class SceneSamplingTests(unittest.TestCase):
    def test_scene_times_are_merged_under_hard_frame_cap(self):
        result = combine_frame_times(60, 5, 8, [2.0, 4.0, 11.0, 22.0, 45.0])
        self.assertLessEqual(len(result), 8)
        self.assertEqual(result, sorted(set(result)))

    def test_scene_boundaries_are_included_when_under_cap(self):
        result = combine_frame_times(20, 5, 10, [2.5, 7.5, 12.5])
        for timestamp in (2.5, 7.5, 12.5):
            self.assertIn(timestamp, result)


if __name__ == "__main__":
    unittest.main()
