"""Local history scoped by restaurant and exact quantities."""
from datetime import datetime, timezone, timedelta
import json
import settings
from pathlib import Path
import sqlite3
from contextlib import closing
from uuid import uuid4

from baskets import money

DB = Path(__file__).with_name('history.local.sqlite3')
IST = timezone(timedelta(hours=5, minutes=30))


def breakdown(cart):
    """Count only net base fees and the top-level tax total, never nested taxes."""
    charges = cart.get('charge_breakdown') or {}
    fields = {'delivery charge': 'delivery', 'delivery partner fee': 'delivery',
              'platform fee': 'platform', 'restaurant packaging charges': 'packaging'}
    values = {}
    for line in charges.get('base_charges') or []:
        key = fields.get(line['label'].strip().lower())
        if key and line.get('amount') is not None:
            values[key] = values.get(key, 0) + money(line['amount']) - money(line.get('discount') or 0)
    taxes = charges.get('taxes')
    if taxes and all(t.get('tax_amount') is not None for t in taxes):
        values['tax'] = sum(money(t['tax_amount']) for t in taxes)
    for key in ('promo_discount_amount', 'item_total'):
        if cart.get(key) is not None:
            values[key] = money(cart[key])
    return values


def snapshot(session, response, result):
    ids = {v: k for k, v in session['ids'].items()}
    baskets = {}
    for row in response['quotes']:
        cart = row.get('cart', row)
        keys = sorted(ids[i['item_id']] for i in cart['items'] for _ in range(i['quantity']))
        baskets['+'.join(keys)] = dict(final=money(cart['final_amount']),
                                       coupon=cart['promo_code'], fees=breakdown(cart))
    orders = result['best_by_count'][result['cheapest_validated_count']]['orders']
    split = ['+'.join(o['items']) for o in orders]
    parts = [baskets[k]['fees'] for k in split]
    totals = {k: sum(p[k] for p in parts) for k in parts[0] if all(k in p for p in parts)}
    return dict(split=split, menu=session['prices'], baskets=baskets, totals=totals,
                total=sum(baskets[k]['final'] for k in split))


def save(items, run=None, data=None, paid=None, *, restaurant_id=None):
    basket = '+'.join(sorted(items))
    # Unprefixed records predate profiles and belong to the original example restaurant.
    original = settings.read_json(settings.ROOT / 'history.schema.json')['legacy_restaurant_id']
    storage_key = basket if restaurant_id in (None, original) else f'{restaurant_id}:{basket}'
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute('''CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY, run TEXT UNIQUE, basket TEXT,
            kind TEXT, recorded TEXT, total INTEGER, details TEXT)''')
        current = None
        if paid is not None or data is not None:
            kind = 'paid' if paid is not None else 'quote'
            run = uuid4().hex if paid is not None else run
            total = money(paid) if paid is not None else data['total']
            db.execute('''INSERT INTO events(run,basket,kind,recorded,total,details)
                VALUES(?,?,?,?,?,?) ON CONFLICT(run) DO NOTHING''',
                (run, storage_key, kind, datetime.now(IST).isoformat(timespec='seconds'),
                 total, json.dumps(data)))
            current, saved = db.execute('SELECT id,details FROM events WHERE run=?',(run,)).fetchone()
            if json.loads(saved) != data:
                raise ValueError('Run already recorded with different amounts. Start a fresh session.')
        report = {'basket': basket}
        for kind in ('quote', 'paid'):
            row = db.execute('''SELECT recorded,total,details FROM events
                WHERE basket=? AND kind=? AND (? IS NULL OR id<?)
                ORDER BY id DESC LIMIT 1''',(storage_key,kind,current,current)).fetchone()
            if not row:
                continue
            date, old, details = row
            entry = report['last_' + kind] = dict(recorded_ist=date, total_paise=old)
            if current:
                entry['change_paise'] = total - old
                if old:
                    entry['change_percent'] = round((total-old)*100/old, 2)
            prior = json.loads(details)
            if prior:
                entry['split'] = prior['split']
                entry['components_paise'] = prior['totals']
                entry['coupons'] = [prior['baskets'][k]['coupon'] for k in prior['split']]
                if data:
                    for field in ('menu', 'totals'):
                        entry[field+'_change_paise'] = {
                            k: v-prior[field][k] for k,v in data[field].items() if k in prior[field]}
                    entry['same_cart_change_paise'] = {
                        k: v['final']-prior['baskets'][k]['final']
                        for k,v in data['baskets'].items() if k in prior['baskets']}
        if current:
            report['recorded_paid_paise' if paid is not None else 'recorded_quote_paise'] = total
        return report


def summary(report):
    lines = [report['basket']]
    for kind in ('quote', 'paid'):
        key = 'recorded_' + kind + '_paise'
        if key in report:
            lines.append(f"Recorded {kind}: INR {report[key]/100:.2f}")
        last = report.get('last_'+kind)
        if not last:
            lines.append(f"No prior {kind} record")
            continue
        lines.append(f"Last {kind}: INR {last['total_paise']/100:.2f} ({last['recorded_ist']})")
        if 'change_paise' in last:
            lines.append(f"Change: INR {last['change_paise']/100:+.2f}")
        if 'split' in last:
            lines.append('Split: ' + ' / '.join(last['split']))
    return '\n'.join(lines)
