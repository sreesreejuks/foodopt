# FoodOpt

Compare the cost of buying the same meal in one or several orders. Python 3.9+ runs the calculator offline without dependencies. All examples use fictional prices.

## Quick start

Open this folder in VS Code. Run these commands in the terminal.

```powershell
python foodopt.py --demo --limit 6
python foodopt.py soup soup rice --price soup=85
python -m unittest -v
```

The demo estimates 203 splits and compares three completely quoted plans. The cheapest is ₹390 across three orders. With a ₹15 convenience allowance per additional delivery, two at ₹395 are recommended. Use --gap 0 to select purely by cost.

## Copilot workflow

With a connected Zomato MCP client, type /zomato-optimizer followed by the restaurant and items. Specify quantities and variants. Add “offline only” to skip live requests. Review the prompt under .github/prompts before use. Live quotes can overwrite a cart. Verify the final price manually before any purchase. This project has no checkout or payment code.

## Inputs and assumptions

Repeat a key for quantity, up to eight units. The sample keys are tea, soup, salad, juice, rice, wrap and fruit. Use --price key=amount to override each price. Keep personal mappings and offers local. TIERS in foodopt.py holds example (minimum, flat discount) pairs in rupees. Estimates assume ₹15 charges plus 5% of subtotal per order and all items eligible. Actual fees and offers may differ.

Default --limit 3 evaluates up to three orders. Only one candidate per order count is shortlisted. Live validation can miss a better split. Use --quotes quotes.local.json for a fresh mapping of alphabetically sorted keys joined by + to [final amount in rupees, coupon code or null]. See demo.json for the format. Only fully quoted plans qualify. Repeated coupon codes are excluded unless --reuse is supplied. Separate quotes may change after redemption. Never commit private data.
