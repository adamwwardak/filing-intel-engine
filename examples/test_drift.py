import unittest

from drift import drift_distance


class DriftDistanceTest(unittest.TestCase):
    def test_one_sparse_period_excludes_the_pair(self):
        self.assertIsNone(
            drift_distance((0.0,), (1.0,), previous_count=10, current_count=1)
        )

    def test_thin_coverage_requires_a_larger_change(self):
        self.assertIsNone(
            drift_distance((0.0,), (0.25,), previous_count=10, current_count=2)
        )
        self.assertEqual(
            drift_distance((0.0,), (0.45,), previous_count=10, current_count=2),
            0.45,
        )

    def test_distance_equal_to_threshold_is_reported(self):
        self.assertEqual(
            drift_distance((0.0,), (0.25,), previous_count=5, current_count=5),
            0.25,
        )
