import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy") and find_spec("chess"), "offline dependencies")
class HumanTimingTests(unittest.TestCase):
    def test_rate_uses_control_weights_and_excludes_disconnects(self):
        from research.human import summarize

        # Same number of audits in two differently sized pools.
        groups = {
            "60+0": {"a": True, "b": True, "c": True, "d": True, "e": False},
            "120+1": {"f": True, "g": True},
        }
        checks = {"60+0": ["a", "b"], "120+1": ["f", "g"]}
        status = {"a": "outoftime", "b": "timeout", "f": "outoftime", "g": "outoftime"}
        timing = {i: (4, 4) for i in "abcdefg"}
        timing["g"] = (59, 15)
        counts = summarize(groups, checks, status, timing)
        self.assertEqual(counts["bullet"]["games"], 7)
        self.assertEqual(counts["bullet"]["flags"], 4)
        self.assertEqual(counts["bullet"]["low_flags"], 3)
        self.assertEqual(counts["bullet"]["long_final"], 1)
        self.assertEqual(counts["bullet"]["low_clock"], 6)
        self.assertEqual(counts["all"]["confirmed"], 3)

    def test_no_time_forfeits(self):
        from research.human import summarize

        counts = summarize({"600+0": {"a": False}}, {"600+0": []}, {}, {"a": (80, 30)})
        self.assertEqual(counts["all"]["games"], 1)
        self.assertEqual(counts["rapid"]["flags"], 0)
