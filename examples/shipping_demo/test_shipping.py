import unittest

from shipping import shipping_fee


class ShippingFeeTests(unittest.TestCase):
    def test_below_threshold_costs_eight(self):
        self.assertEqual(shipping_fee(99), 8)

    def test_at_threshold_is_free(self):
        self.assertEqual(shipping_fee(100), 0)
