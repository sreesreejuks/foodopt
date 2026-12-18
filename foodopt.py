"""FoodOpt live session planner. Copilot supplies Zomato responses."""
import argparse
import history
import sqlite3
import json
import secrets
import time
from collections import Counter
from decimal import InvalidOperation
from pathlib import Path

from baskets import money, splits

KEYS = 'poori1 poori3 masala ghee roast plain vshake kshake'.split()
ALIASES = {'single': 'poori1', 'shake': 'vshake'}
SESSION = Path('session.local.json')
TTL = 600


def require(condition, message):
    if not condition:
        raise ValueError(message)


def start(items, limit):
    items = [ALIASES.get(k, k) for k in items]
    require(1 <= len(items) <= 8 and set(items) <= set(KEYS), 'Use 1-8 menu units')
    return dict(run=secrets.token_hex(8), started=time.time(), items=items, limit=limit)


def check(session, response):
    require(0 <= time.time() - session['started'] <= TTL, 'Expired session. Start again.')
    require(response['run'] == session['run'], 'Wrong session. Fetch fresh data.')


def shortlist(plans, prices, budget=6):
    """Cover delivery counts first. Prefer balanced baskets, then fill spare capacity."""
    def score(plan):
        totals = [sum(prices[k] for k in group) for group in plan]
        return max(totals) - min(totals), plan

    ranked = sorted(plans, key=score)
    first = [next(p for p in ranked if len(p) == n)
             for n in sorted({len(p) for p in plans})]
    selected = []
    for plan in first + ranked:
        missing = [g for g in dict.fromkeys(plan) if g not in selected]
        if len(selected) + len(missing) <= budget:
            selected.extend(missing)
    return selected


def plan(session, menu):
    check(session, menu)
    prices, ids = {}, {}
    for key in sorted(set(session['items'])):
        row = menu['items'][key]
        require(row['in_stock'] is True, f'Unavailable: {key}')
        require(isinstance(row['item_id'], str) and row['item_id'].strip(), 'Missing item ID')
        ids[key] = row['item_id']
        prices[key] = money(row['price'])
        require(prices[key] > 0, f'Check price for {key}')
    require(len(set(ids.values())) == len(ids), 'Ambiguous item mapping')
    plans = splits(session['items'], session['limit'])
    groups = shortlist(plans, prices)
    return dict(session, prices=prices, ids=ids, carts=[list(g) for g in groups], split_count=len(plans))


def compare(session, response):
    check(session, response)
    lookup = {}
    for group in session['carts']:
        signature = tuple(sorted(Counter(session['ids'][k] for k in group).items()))
        lookup[signature] = tuple(group)
    quotes = {}
    seen = set()
    for row in response['quotes']:
        require(row['success'] is True, 'Quote failed')
        cart = row.get('cart', row)
        require(cart['cart_id'] and cart['cart_id'] not in seen, 'Duplicate or missing cart ID')
        seen.add(cart['cart_id'])
        counts = Counter()
        for item in cart['items']:
            require(item['in_stock'] is True and type(item['quantity']) is int
                    and item['quantity'] > 0, 'Invalid quantity or stock')
            counts[item['item_id']] += item['quantity']
        key = lookup.get(tuple(sorted(counts.items())))
        require(key and key not in quotes, 'Unexpected or duplicate basket')
        code = cart['promo_code']
        require(code is None or isinstance(code, str), 'Invalid coupon')
        quotes[key] = money(cart['final_amount']), (code or '').strip().upper()
    require(len(quotes) == len(lookup), 'Incomplete shortlist. No recommendation.')
    plans = splits(session['items'], session['limit'])
    best = {}
    for groups in sorted(plans):
        if any(g not in quotes for g in groups):
            continue
        codes = [quotes[g][1] for g in groups if quotes[g][1]]
        if len(codes) != len(set(codes)):
            continue
        amount = sum(quotes[g][0] for g in groups)
        n = len(groups)
        if n not in best or amount < best[n]['total_paise']:
            best[n] = dict(total_paise=amount, orders=[
                dict(items=g, final_paise=quotes[g][0], coupon=quotes[g][1]) for g in groups])
    require(1 in best, 'Missing single-cart baseline')
    winner = min(best, key=lambda n: (best[n]['total_paise'], n))
    return dict(best_by_count=best, cheapest_validated_count=winner,
                savings_paise=best[1]['total_paise'] - best[winner]['total_paise'])


def read(path):
    return Path(path).read_text(encoding='utf-8-sig')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('items', nargs='*')
    parser.add_argument('--limit', type=int, choices=range(1, 9), default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--menu', action='store_true')
    mode.add_argument('--quotes', action='store_true')
    mode.add_argument('--history', action='store_true', help='Last quote and payment for these items')
    mode.add_argument('--paid', metavar='INR', help='Record a confirmed total for exactly these items')
    args = parser.parse_args()
    try:
        if args.history or args.paid is not None:
            items = start(args.items, args.limit)['items']
            print(history.summary(history.save(items, paid=args.paid)))
            return
        if args.menu or args.quotes:
            require(not args.items, 'Specify items only when starting')
            session = json.loads(read(SESSION))
            if args.menu:
                result = plan(session, json.loads(read('menu.local.json')))
            else:
                response = json.loads(read('quotes.local.json'))
                result = compare(session, response)
                data = history.snapshot(session, response, result)
                result['components_paise'] = data['totals']
                result['history'] = history.save(session['items'], run=session['run'], data=data)
        else:
            result = start(args.items, args.limit)
            print('Awaiting live menu via /zomato-optimizer. No prices calculated.')
        if not args.quotes:
            SESSION.write_text(json.dumps(result), encoding='utf-8')
        print(json.dumps(result, indent=2))
    except (KeyError, TypeError, AttributeError, InvalidOperation, ValueError, OSError, sqlite3.Error) as exc:
        parser.error(f'Live validation stopped: {exc}')


if __name__ == '__main__':
    main()
