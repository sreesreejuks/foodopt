import settings
from decimal import InvalidOperation
import unittest
from collections import Counter
import planner as f


class LiveTests(unittest.TestCase):
    def setUp(self):
        self.profile = settings.load(path=settings.EXAMPLE)
        self.s = f.start(['masala', 'kshake'], 3, profile=self.profile)
        self.menu = dict(run=self.s['run'], restaurant_id=self.profile.restaurant['id'], items={
            k: dict(item_id=k, price=p, in_stock=True)
            for k, p in [('masala', 115), ('kshake', 150)]})
        self.session = f.plan(self.s, self.menu)
        self.response = dict(run=self.s['run'], restaurant_id=self.profile.restaurant['id'], quotes=[])
        for group in self.session['carts']:
            amount = {'kshake+masala': 180.00, 'masala': 90.00, 'kshake': 110.00}
            key = '+'.join(group)
            self.response['quotes'].append(dict(success=True, cart=dict(
                cart_id=key, promo_code=key, final_amount=amount[key],
                items=[dict(item_id=k, quantity=q, in_stock=True)
                       for k, q in Counter(group).items()])))

    def test_current_total_and_small_saving(self):
        result = f.compare(self.session, self.response)
        self.assertEqual(result['savings_paise'], 0)
        self.assertEqual(result['best_by_count'][1]['total_paise'], 18000)
        self.response['quotes'][0]['cart']['final_amount'] = 200.01
        self.assertEqual(f.compare(self.session, self.response)['savings_paise'], 1)
        for q in self.response['quotes']:
            q['cart']['promo_code'] = 'SAME'
        self.assertEqual(f.compare(self.session, self.response)['cheapest_validated_count'], 1)

    def test_menu_required(self):
        for value in (0, None):
            self.menu['items']['masala']['price'] = value
            with self.assertRaises((ValueError, InvalidOperation)):
                f.plan(self.s, self.menu)
        self.menu['items']['masala'].update(price=100, in_stock=False)
        with self.assertRaises(ValueError):
            f.plan(self.s, self.menu)

    def test_incomplete_or_stale(self):
        for field, value in [('run','old'), ('quotes',self.response['quotes'][:1])]:
            with self.assertRaises(ValueError):
                f.compare(self.session, dict(self.response, **{field:value}))
        self.session['started'] -= 601
        with self.assertRaises(ValueError):
            f.compare(self.session, self.response)

    def test_quantity_mismatch(self):
        self.response['quotes'][0]['cart']['items'][0]['quantity'] = 2
        with self.assertRaises(ValueError):
            f.compare(self.session, self.response)

    def test_shortlist_responds_to_prices(self):
        plans = f.splits(list(self.profile.menu)[:6], 3)
        prices = dict.fromkeys(self.profile.menu, 100)
        a = f.shortlist(plans, prices, self.profile.preferences["max_test_carts"])
        self.assertLessEqual(len(a), 6)
        prices['poori1'] = 800
        self.assertNotEqual(a, f.shortlist(plans, prices, self.profile.preferences["max_test_carts"]))
