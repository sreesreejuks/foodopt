import settings
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import history as h
import planner as f
import test_foodopt


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = patch.object(h, 'DB', Path(tmp.name) / 'history.local.sqlite3')
        db.start()
        self.addCleanup(db.stop)
        self.items = ['masala', 'masala', 'poori3', 'vshake']

    def data(self, amounts):
        keys = ['masala+masala','poori3+vshake'] if len(amounts)==2 else ['+'.join(sorted(self.items))]
        return dict(total=sum(amounts), split=keys, menu={}, totals={},
                    baskets={k:dict(final=v,coupon=None) for k,v in zip(keys,amounts)})

    def test_delta_aliases_replay_and_quantities(self):
        h.save(self.items,'a',self.data([14000,16000]))
        h.save(self.items,paid='310.00')
        items = settings.load(path=settings.EXAMPLE).items(['shake','poori3','masala','masala'])
        for _ in range(2):
            report = h.save(items,'b',self.data([14100,16200]))
            self.assertEqual(report['last_quote']['change_paise'],300)
            self.assertEqual(report['last_paid']['change_paise'],-700)
            self.assertEqual(report['last_quote']['totals_change_paise'],{})
        self.assertNotIn('last_quote',h.save(items[:-1]))
        changed = h.save(items,'c',self.data([30000]))
        self.assertEqual(changed['last_quote']['change_paise'],-300)
        self.assertEqual(changed['last_quote']['same_cart_change_paise'],{})

    def test_fee_net_and_tax(self):
        cart = dict(charge_breakdown=dict(base_charges=[
            dict(label='Platform Fee',amount=14.99,discount=9.99,taxes=[dict(tax_amount=.9)])],
            taxes=[dict(tax_amount=12.95)]))
        self.assertEqual(h.breakdown(cart),dict(platform=500,tax=1295))

    def test_snapshot(self):
        x = test_foodopt.LiveTests()
        x.setUp()
        result = f.compare(x.session,x.response)
        data = h.snapshot(x.session,x.response,result)
        self.assertEqual(data['total'],18000)
        self.assertNotIn('cart_id', str(data))
        self.assertNotIn('last_paid',h.save(x.s['items'],'first',data))
