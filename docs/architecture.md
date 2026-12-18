# How a comparison works

The calculator runs locally. Only the optional client session communicates with the provider. The example uses synthetic data at the same boundary where the client would supply menu and cart responses.

![Data flow from local Python through the authorised client to the remote service and back to local history](architecture.svg)

| Stage | Code | What to check |
|---|---|---|
| Request | planner.start | One to eight units. Aliases are normalised. Each run has its own ID and ten-minute lifetime. |
| Menu | planner.plan | Every requested item needs a distinct ID, positive price and stock confirmation. Both response envelopes include run and restaurant_id. |
| Search | baskets.splits | Enumerate unique partitions up to the delivery limit. Identical servings are interchangeable. |
| Shortlist | planner.shortlist | Start with the smallest subtotal spread for each delivery count. Add whole candidate plans while the six-basket budget permits. |
| Pricing | planner.compare | Match quantities and IDs. Reject stale, failed, duplicate or incomplete input. Use final amounts in paise without adding fees again. |
| History | history.snapshot and history.save | Store unit prices, available charges and quotes. Record payments separately on explicit request. |

## Coverage

Six different items have 203 possible partitions, or 122 with at most three deliveries. Even a perfect count of local partitions cannot guarantee that a shortlist captures every offer. Equal menu subtotals can attract different discounts. Reusing a returned coupon within one plan is excluded. The client verifies the restaurant, delivery location and payment context. Python validates the payload shape but cannot attest its origin.

## File interface

1. Run `python foodopt.py masala kshake` to create `session.local.json`. This initialises a run and obtains no prices.
2. The client writes `menu.local.json` with the same run ID, verified numeric restaurant_id and an items object keyed by dish. Each value includes item_id, price in rupees and in_stock. Run `python foodopt.py --menu` to get the shortlist.
3. The client writes `quotes.local.json` with the run ID, verified numeric restaurant_id and a quotes array. Each successful quote needs success, cart_id, items with item_id, quantity and in_stock, promo_code (null when absent) and final_amount. Optional item_total, promo_discount_amount and charge_breakdown support fee comparisons. The cart can be nested under cart.
4. Run `python foodopt.py --quotes` for integer paise results. For example, 21500 means INR 215.00. One session per working directory prevents file collisions.

See [example.py](../example.py) for a runnable in-memory version. Only the CLI writes successful runs to SQLite. History separates restaurants by ID. The CLI loads [profiles](profiles.md) via settings.py. planner.py handles sessions and scoring. The selected restaurant, meal mappings and preferences must remain unchanged until completion. Never infer payment from a cart.
