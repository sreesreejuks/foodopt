"""Command-line interface for FoodOpt live sessions."""
import argparse
from dataclasses import asdict
from decimal import InvalidOperation
import json
import sqlite3

import history
import settings
from planner import compare, plan, require, start
from settings import MENU_FILE, QUOTE_FILE, SESSION, read_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('items', nargs='*')
    parser.add_argument('--limit', type=int, choices=range(1, settings.UNIT_CAP + 1))
    parser.add_argument('--profile', help='Configured meal or restaurant profile')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--profiles', action='store_true')
    mode.add_argument('--init-config', action='store_true')
    mode.add_argument('--show-profile', action='store_true')
    mode.add_argument('--menu', action='store_true')
    mode.add_argument('--quotes', action='store_true')
    mode.add_argument('--history', action='store_true', help='Last quote and payment for these items')
    mode.add_argument('--paid', metavar='INR', help='Record a confirmed total for exactly these items')
    args = parser.parse_args()
    try:
        if args.profiles:
            config = settings.configuration()
            print(json.dumps(dict(default=config['default_profile'], profiles=list(config['profiles']),
                                  local=settings.LOCAL.exists())))
            return
        if args.init_config:
            settings.initialise()
            print('Created config.local.json. Edit it before live use.')
            return
        if args.show_profile:
            profile = asdict(settings.load(args.profile))
            profile['local'] = settings.LOCAL.exists()
            print(json.dumps(profile, indent=2))
            return
        if args.history or args.paid is not None:
            profile = settings.load(args.profile)
            items = profile.items(args.items)
            print(history.summary(history.save(items, paid=args.paid, restaurant_id=profile.restaurant['id'])))
            return
        if args.menu or args.quotes:
            require(not args.items, 'Specify items only when starting')
            session = read_json(SESSION)
            require(not args.profile or args.profile == session['profile'], 'Profile mismatch')
            profile = settings.load(session['profile'])
            require(session['restaurant'] == profile.restaurant
                    and session['preferences'] == profile.preferences
                    and all(profile.menu[k] == v for k, v in session['dishes'].items()),
                    'Configuration changed. Start again.')
            if args.menu:
                result = plan(session, read_json(MENU_FILE))
            else:
                response = read_json(QUOTE_FILE)
                result = compare(session, response)
                data = history.snapshot(session, response, result)
                result['components_paise'] = data['totals']
                result['history'] = history.save(session['items'], run=session['run'], data=data,
                                                 restaurant_id=profile.restaurant['id'])
        else:
            result = start(args.items, args.limit, profile=settings.load(args.profile))
            print('Awaiting live menu via /zomato-optimizer. No prices calculated.')
        if not args.quotes:
            SESSION.write_text(json.dumps(result), encoding='utf-8')
        print(json.dumps(result, indent=2))
    except (KeyError, TypeError, AttributeError, InvalidOperation, ValueError, OSError, sqlite3.Error) as exc:
        parser.error(f'Live validation stopped: {exc}')


if __name__ == '__main__':
    main()
