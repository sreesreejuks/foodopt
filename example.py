"""Exercise the live comparison logic with invented responses, entirely in memory."""
from collections import Counter

import settings
import planner as foodopt


def example():
    session = foodopt.start(['masala', 'kshake'], limit=2, profile=settings.load(path=settings.EXAMPLE))
    menu = {'restaurant_id': session['restaurant']['id'], 'run': session['run'], 'items': {
        'masala': dict(item_id='A', price=120, in_stock=True),
        'kshake': dict(item_id='B', price=160, in_stock=True),
    }}
    plan = foodopt.plan(session, menu)
    amounts = {'A': 90, 'B': 110, 'AB': 215}
    quotes = []
    for group in plan['carts']:
        ids = sorted(plan['ids'][key] for key in group)
        label = ''.join(ids)
        quotes.append(dict(success=True, cart_id='demo-' + label,
                           promo_code='SAMPLE-' + label, final_amount=amounts[label],
                           items=[dict(item_id=k, quantity=q, in_stock=True)
                                  for k, q in Counter(ids).items()]))
    return foodopt.compare(plan, dict(restaurant_id=session['restaurant']['id'], run=session['run'], quotes=quotes))


if __name__ == '__main__':
    result = example()
    print('Synthetic example | INR')
    for count, choice in sorted(result['best_by_count'].items()):
        print(f"{count} cart(s): {choice['total_paise']/100:.2f}")
    print(f"Best: {result['cheapest_validated_count']} carts, saving {result['savings_paise']/100:.2f}")
