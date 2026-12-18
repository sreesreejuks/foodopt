"""Offline basket comparison. Money is stored as integer paise."""
import argparse
from decimal import Decimal
from pathlib import Path
import json

MENU = dict(poori1=39, poori3=115, masala=115, ghee=155, roast=145,
            plain=110, vshake=135, kshake=None)
ALIASES = {'single': 'poori1', 'shake': 'vshake'}
DEMO_ITEMS = ['poori1', 'masala', 'roast', 'vshake', 'ghee', 'poori3']


def canonical(key):
    return ALIASES.get(key, key)


def normalize_quotes(data):
    result = {}
    for basket, quote in data.items():
        key = '+'.join(sorted(canonical(k) for k in basket.split('+')))
        if key in result and result[key] != quote:
            raise ValueError(f'Conflicting quotes for {key}')
        result[key] = quote
    return result


TIERS = [(99,60),(149,80),(199,120),(249,130),(299,140),(399,180)]

def money(value):
    p = Decimal(str(value))*100
    if not p.is_finite() or p < 0 or int(p) != p:
        raise ValueError("Use nonnegative amounts with at most two decimals")
    return int(p)

def splits(items, limit):
    plans = {()}
    for item in sorted(items):
        nxt = set()
        for plan in plans:
            for i in range(min(limit,len(plan)+1)):
                groups = list(plan)
                if i == len(plan):
                    groups.append((item,))
                else:
                    groups[i] += (item,)
                nxt.add(tuple(sorted(groups)))
        plans = nxt
    return plans

def estimate(plan, prices, reuse=False):
    used = set()
    cost = 0
    # Nested thresholds allow smallest eligible cart to choose first.
    for subtotal in sorted(sum(prices[x] for x in group) for group in plan):
        off = max((d for m,d in TIERS if subtotal >= 100*m and (reuse or d not in used)), default=0)
        used.add(off)
        cost += subtotal - off*100 + 2750 + round(78 + subtotal*0.04066)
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
    cli.add_argument('--limit',type=int,choices=range(1,9),default=3)
    cli.add_argument('--gap',default='15')
    cli.add_argument('--reuse',action='store_true')
    cli.add_argument('--price',action='append',default=[])
    cli.add_argument('--quotes',type=Path)
    cli.add_argument('--demo',action='store_true')
    a = cli.parse_args()
    if a.demo:
        if a.items or a.price or a.quotes:
            cli.error('Demo uses fixed historical inputs')
        a.items = DEMO_ITEMS
        a.quotes = Path(__file__).with_name('demo.json')
    a.items = [canonical(k) for k in a.items]
    if not 1 <= len(a.items) <= 8 or set(a.items)-MENU.keys():
        cli.error('Supply 1 to 8 units, repeating keys as needed: '+', '.join(MENU))
    prices = {k:money(v) for k,v in MENU.items() if v is not None}
    for arg in a.price:
        key, _, value = arg.partition('=')
        key = canonical(key)
        if key not in MENU:
            cli.error('Unknown price key')
        try:
            prices[key] = money(value)
        except (ValueError, ArithmeticError):
            cli.error('Use --price key=amount with a valid rupee price')
    if 'kshake' in a.items and not prices.get('kshake'):
        cli.error('Tender coconut shake needs its current price. Use --price kshake=AMOUNT')
    plans = splits(a.items,a.limit)
    print('Distinct splits:',len(plans),'| estimates in INR')
    for n in range(1,min(len(a.items),a.limit)+1):
        cost,plan = min((estimate(p,prices,a.reuse),p) for p in plans if len(p)==n)
        print(n, f'{cost/100:.2f}', ' / '.join('+'.join(g) for g in plan))
    if a.quotes:
        data = json.loads(a.quotes.read_text(encoding='utf-8-sig'))
        data = normalize_quotes(data)
        best = compare(plans,data,a.reuse)
        print('Historical demo' if a.demo else 'Provided quotes only')
        for n,(cost,keys) in sorted(best.items()):
            print(n,f'{cost/100:.2f}', ' / '.join(f'{k} {data[k]}' for k in keys))
        if best:
            print('Cheapest order count:',pick(best,0),'| Recommended:',pick(best,money(a.gap)))
        else:
            print('No fully quoted arrangement.')
if __name__ == '__main__':
    main()
