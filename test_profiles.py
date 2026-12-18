import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import history
import planner
import settings


class ProfileTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        for module, key, path in [(settings, 'LOCAL', root/'config.local.json'),
                                  (history, 'DB', root/'history.local.sqlite3')]:
            active = patch.object(module, key, path)
            active.start()
            self.addCleanup(active.stop)
        self.cfg = settings.read_json(settings.EXAMPLE)
        self.cfg['profiles']['lunch'] = {
            'restaurant': {'id': 42, 'name': 'Sample', 'city': 'Town'},
            'menu': {'rice': 'Rice', 'masala': 'Masala'},
            'aliases': {'bowl': 'rice'},
            'preferences': {'max_orders': 2, 'max_test_carts': 1},
        }

    def test_local_file_is_optional_and_never_overwritten(self):
        self.assertEqual(settings.load().name, self.cfg['default_profile'])
        settings.initialise()
        with self.assertRaises(FileExistsError):
            settings.initialise()
        settings.LOCAL.write_text('{')
        with self.assertRaises(ValueError):
            settings.load()

    def test_custom_menu_aliases_and_budget(self):
        settings.LOCAL.write_text(json.dumps(self.cfg))
        profile = settings.load('lunch')
        run = planner.start(['bowl','masala'], profile=profile)
        self.assertEqual(run['limit'], 2)
        self.assertEqual(run['items'], ['rice','masala'])
        menu = dict(run=run['run'], restaurant_id=42, items={
            k: dict(item_id=k, price=123, in_stock=True) for k in run['items']})
        plan = planner.plan(run, menu)
        self.assertEqual(len(plan['carts']), 1)
        with self.assertRaisesRegex(ValueError, 'Restaurant mismatch'):
            planner.plan(run, dict(menu, restaurant_id=999))
        with self.assertRaisesRegex(ValueError, 'Restaurant mismatch'):
            planner.compare(plan, dict(run=run['run'], restaurant_id=999, quotes=[]))

    def test_invalid_settings(self):
        for field, value in [('aliases', {'rice':'masala'}), ('aliases', {'x':'missing'}),
                             ('preferences', {'max_test_carts': 99}), ('menu', {'a+b':'dish'})]:
            config = self.cfg['profiles']['lunch']
            with self.subTest(field=field), patch.dict(config, {field:value}):
                with self.assertRaises(ValueError):
                    settings.resolve(self.cfg,'lunch')

    def test_history_does_not_cross_restaurants(self):
        original = settings.load().restaurant['id']
        history.save(['masala'], paid=120)
        self.assertNotIn('last_paid',history.save(['masala'], restaurant_id=42))
        history.save(['masala'], paid=130, restaurant_id=42)
        self.assertEqual(history.save(['masala'], restaurant_id=original)['last_paid']['total_paise'],12000)

    def test_cli_rejects_edited_profile_mid_run(self):
        import contextlib
        import io
        import os
        import sys
        import foodopt

        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(settings.LOCAL.parent)
        settings.LOCAL.write_text(json.dumps(self.cfg))
        with patch.object(sys, 'argv', ['foodopt.py', '--profile', 'lunch', 'rice']):
            with contextlib.redirect_stdout(io.StringIO()):
                foodopt.main()
        self.cfg['profiles']['lunch']['restaurant']['id'] = 77
        settings.LOCAL.write_text(json.dumps(self.cfg))
        errors = io.StringIO()
        with patch.object(sys, 'argv', ['foodopt.py', '--menu']):
            with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit):
                foodopt.main()
        self.assertIn('Configuration changed', errors.getvalue())

    def test_dinner_upgrade(self):
        self.assertEqual(settings.load().name, 'dinner')
        profiles = self.cfg['profiles']
        profiles['breakfast'] = profiles.pop('dinner')
        self.cfg['default_profile'] = 'breakfast'
        original = json.dumps(self.cfg)
        settings.LOCAL.write_text(original)
        self.assertEqual(settings.load().name, 'dinner')
        self.assertEqual(settings.LOCAL.read_text(), original)
        profiles['dinner'] = profiles['lunch']
        settings.LOCAL.write_text(json.dumps(self.cfg))
        self.assertEqual(settings.load().name, 'breakfast')
        self.assertEqual(settings.load('dinner').restaurant['id'], 42)
