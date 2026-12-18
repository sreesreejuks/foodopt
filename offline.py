"""Explicit offline estimates. No access to live quote sessions."""
import argparse
import json
from pathlib import Path

from baskets import money, splits
import settings

EXAMPLE = settings.ROOT / 'offline.example.json'
LOCAL = settings.ROOT / 'offline.local.json'


def normalize_quotes(data, profile):
    result = {}
    for basket, quote in data.items():
        key = '+'.join(sorted(profile.canonical(k) for k in basket.split('+')))
        if key in result and result[key] != quote:
            raise ValueError(f'Conflicting quotes for {key}')
        result[key] = quote
    return result


def estimate(plan, prices, rules, reuse=False):
    used = set()
    cost = 0
    for subtotal in sorted(sum(prices[x] for x in group) for group in plan):
        eligible = (money(d) for m, d in rules['tiers']
                    if subtotal >= money(m) and (reuse or money(d) not in used))
        off = max(eligible, default=0)
        used.add(off)
        tax = money(rules['tax_base']) + round(subtotal * rules['tax_rate'])
        cost += subtotal - off + money(rules['fee']) + tax
    return cost


def compare(plans, quotes, reuse=False):
    best = {}
    for plan in sorted(plans):
        keys = ['+'.join(group) for group in plan]
        if not all(k in quotes for k in keys):
            continue
        codes = [quotes[k][1] for k in keys if quotes[k][1]]
        if not reuse and len(set(codes)) != len(codes):
            continue
        total = sum(money(quotes[k][0]) for k in keys)
        n = len(keys)
        best[n] = min(best.get(n,(total,keys)),(total,keys))
    return best

def pick(best, gap):
    return min(best,key=lambda n:(best[n][0]+gap*(n-1),n))

def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('items',nargs='*',choices=None)
    cli.add_argument('--limit', type=int, choices=range(1, settings.UNIT_CAP + 1))
    cli.add_argument('--profile')
    cli.add_argument('--gap')
    cli.add_argument('--reuse',action='store_true')
    cli.add_argument('--price',action='append',default=[])
    cli.add_argument('--quotes',type=Path)
    cli.add_argument('--demo',action='store_true')
    a = cli.parse_args()
    try:
        rules = settings.read_json(EXAMPLE if a.demo or not LOCAL.exists() else LOCAL)
        profile = settings.load(a.profile, path=settings.EXAMPLE if a.demo else None)
        target = rules['profile']
        if target not in settings.configuration(path=settings.EXAMPLE if a.demo else None)['profiles']:
            target = settings.profile_name(target, rules['restaurant_id'])
        if profile.name != target or profile.restaurant['id'] != rules['restaurant_id']:
            raise ValueError('Provide matching offline.local.json rules for this profile')
        if a.demo:
            if a.items or a.price or a.quotes or a.profile:
                raise ValueError('Demo uses fixed example inputs')
            a.items = rules['demo_items']
            a.quotes = settings.ROOT / 'demo.json'
        a.items = profile.items(a.items)
        a.limit = a.limit or profile.preferences['max_orders']
        gap = money(a.gap if a.gap is not None else rules['delivery_preference'])
        prices = {k: money(v) for k, v in rules['prices'].items()}
        for arg in a.price:
            key, _, value = arg.partition('=')
            key = profile.canonical(key)
            if key not in profile.menu:
                raise ValueError('Unknown price key')
            prices[key] = money(value)
        if any(not prices.get(k) for k in a.items):
            raise ValueError('Supply a positive price for each requested item')
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, AttributeError) as exc:
        cli.error(str(exc))
    plans = splits(a.items,a.limit)
    print('Distinct splits:',len(plans),'| estimates in INR')
    for n in range(1,min(len(a.items),a.limit)+1):
        cost,plan = min((estimate(p,prices,rules,a.reuse),p) for p in plans if len(p)==n)
        print(n, f'{cost/100:.2f}', ' / '.join('+'.join(g) for g in plan))
    if a.quotes:
        data = json.loads(a.quotes.read_text(encoding='utf-8-sig'))
        data = normalize_quotes(data, profile)
        best = compare(plans,data,a.reuse)
        print('Synthetic demo' if a.demo else 'Provided quotes only')
        for n,(cost,keys) in sorted(best.items()):
            print(n,f'{cost/100:.2f}', ' / '.join(f'{k} {data[k]}' for k in keys))
        if best:
            print('Cheapest order count:',pick(best,0),'| Recommended:',pick(best,gap))
        else:
            print('No fully quoted arrangement.')
if __name__ == '__main__':
    main()
