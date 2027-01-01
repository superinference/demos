import unittest

from meeting_intervals import merge_intervals


class MergeIntervalsTests(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(merge_intervals([]), [])

    def test_unsorted_nested_and_touching_intervals(self):
        intervals = [(20, 30), (2, 8), (1, 10), (10, 20), (40, 50)]
        self.assertEqual(merge_intervals(intervals), [(1, 30), (40, 50)])
        self.assertEqual(intervals[0], (20, 30))

    def test_duplicates(self):
        self.assertEqual(merge_intervals([(5, 10), (5, 10), (5, 10)]), [(5, 10)])

    def test_zero_length_intervals(self):
        self.assertEqual(merge_intervals([(5, 5), (1, 5), (7, 7)]), [(1, 5), (7, 7)])

    def test_invalid_ranges(self):
        for interval in [(5, 4), (1, 2.5), (True, 2), (1,), (1, 2, 3), None]:
            with self.subTest(interval=interval):
                with self.assertRaises(ValueError):
                    merge_intervals([(0, 1), interval])


if __name__ == "__main__":
    unittest.main()
