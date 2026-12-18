"""Live run validation and ranking, independent of CLI and storage."""
from collections import Counter
import secrets
import time

from baskets import money, splits
import settings


def require(condition, message):
    if not condition:
        raise ValueError(message)


def start(items, limit=None, *, profile):
    keys = profile.items(items)
    prefs = profile.preferences
    limit = prefs['max_orders'] if limit is None else limit
    require(1 <= limit <= settings.UNIT_CAP, 'Invalid order limit')
    return dict(run=secrets.token_hex(8), started=time.time(), items=keys, limit=limit,
                profile=profile.name, restaurant=profile.restaurant,
                dishes={k: profile.menu[k] for k in sorted(set(keys))},
                preferences=prefs)


def check(session, response):
    require(0 <= time.time() - session['started'] <= session['preferences']['session_seconds'], 'Expired session. Start again.')
    require(response['restaurant_id'] == session['restaurant']['id'], 'Restaurant mismatch')
    require(response['run'] == session['run'], 'Wrong session. Fetch fresh data.')


def shortlist(plans, prices, budget):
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
    groups = shortlist(plans, prices, session['preferences']['max_test_carts'])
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
        require(cart.get('restaurant_id', session['restaurant']['id']) == session['restaurant']['id'],
                'Cart restaurant mismatch')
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
