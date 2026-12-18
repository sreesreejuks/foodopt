import unittest

from example import example


class QuickStartTests(unittest.TestCase):
    def test_documented_result(self):
        result = example()
        self.assertEqual(result['cheapest_validated_count'], 2)
        self.assertEqual(result['savings_paise'], 1500)
        self.assertEqual(result['best_by_count'][1]['total_paise'], 21500)
