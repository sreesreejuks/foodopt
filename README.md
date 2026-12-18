# FoodOpt v0.2 · Aariyaas Grand, Kottayam

Open the repository in VS Code with Python 3.9+ and your connected Zomato MCP server. In Copilot Agent chat run

```text
/zomato-optimizer masala kshake
/zomato-optimizer 2 masala, 1 poori3, 1 vshake
```

| Key | Menu item |
|---|---|
| poori1 | Single Poori with Aloo Masala |
| poori3 | Poori (3 Nos) with Aloo Masala |
| masala | Masala Dosa |
| ghee | Ghee Masala Dosa |
| roast | Special Ghee Roast Dosa |
| plain | Plain Dosa |
| vshake | Vanilla Shake |
| kshake | Tender Coconut Shake |

Legacy keys single and shake still work. Repeat a key for each unit, up to eight units. Only request food you want to buy.

## Live comparison

Copilot retrieves current menu prices, identifiers and stock. Python enumerates unique splits up to three deliveries by default. It shortlists the single cart and balanced splits by current menu value, then fills spare capacity with other feasible arrangements. This heuristic assumes no coupon thresholds, taxes or fees. Up to six unique carts are quoted sequentially with permission. The last cart may remain in Zomato.

Python sums final_amount exactly once per order in integer paise. It compares complete plans using the quoted baskets, excludes duplicate promo codes within a plan and breaks ties in favour of fewer deliveries. No ₹15 preference is applied. Identical baskets without a coupon use the same snapshot. Other arrangements can be cheaper. Check availability and the next quote again after each purchase. No automatic checkout.

## How the prompt runs Python

Python alone does not call MCP. Each run starts fresh and expires after ten minutes. Keep one session per folder. The run ID links files and cannot authenticate their source. Copilot must use only fresh responses from the same restaurant, location and payment type.

1. Run `python foodopt.py masala kshake` to initialise session.local.json. It prints a run ID and no prices.
2. Copilot writes menu.local.json with run and items keyed by menu key. Each item needs item_id, price in rupees and boolean in_stock. Then run `python foodopt.py --menu`.
3. Copilot writes quotes.local.json with run and a quotes array of successful create_cart responses reduced to cart_id, items (item_id, quantity, in_stock), promo_code (null if none) and final_amount. Keep success on the envelope. Then run `python foodopt.py --quotes`. Missing or invalid quotes stop the comparison. Local session files are Git-ignored. Delete them after use.

## Explicit offline mode

Historical estimates are isolated in offline.py. For older CLI workflows replace foodopt.py with offline.py. Its assumptions can be stale and never feed the live planner.

```powershell
python offline.py masala kshake
python offline.py --demo --limit 6
python -m unittest -v
```

## Same meal last time

A successful live comparison automatically records basket amounts, per-unit menu prices, coupon codes, available charges and the winning split in history.local.sqlite3 beside the script. Cart IDs, addresses and payment credentials are excluded. The database is local, unencrypted and Git-ignored. Keep it when switching folders if you want continuity. Do not share it. History starts with your first successful run after this update.

The comparison matches the exact multiset of menu keys for this one restaurant. Two masala dosas differ from one. Entry order, aliases and delivery grouping do not affect matching. Amounts are recorded in paise and timestamps show recording time in IST. The comparison uses the previous best quote and the most recently logged actual payment separately. Prices never feed back into live selection. A different payment method, address or shortlist can affect results.

Read the latest entries from the terminal without calling Zomato.

```powershell
python foodopt.py masala kshake --history
```

Only after paying, log the actual combined amount for the complete meal, including every delivery. Replace the example amount with your receipt total. Each invocation records a new payment. This command only writes to your local database.

```powershell
python foodopt.py masala kshake --paid 180.00
```

For fee comparisons preserve item_total, promo_discount_amount and charge_breakdown when available in each cart. The app subtracts base fee discounts and uses only top-level taxes. Missing amounts stay unknown. The authoritative payable remains final_amount.
