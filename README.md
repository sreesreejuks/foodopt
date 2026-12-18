# Foodopt · Aariyaas Grand, Kottayam

Extract the ZIP and open the folder containing this file in VS Code. Use Python 3.9+ with no third-party packages. On Windows substitute py for python if needed.

Run the offline replay in the terminal.

```powershell
python foodopt.py --demo
python foodopt.py --demo --limit 6
python -m unittest -v
```

The first demo checks 122 arrangements with up to three deliveries. The second checks all 203. Five historical basket quotes from 18 December 2026 cover three complete arrangements. Prices can change.

## Daily use

With your existing Zomato MCP connection in Copilot Agent chat, type the following.

```text
/zomato-optimizer 2 Masala Dosas, 1 Vanilla Shake, 1 Poori (3 Nos)
```

If the shortcut is missing, open .github/prompts/zomato-optimizer.prompt.md and run it in Copilot with your meal. Add “offline only” to avoid live requests. Live testing can replace the current cart. Check each final price in the app before buying. Python never contacts Zomato.

## Local examples

```powershell
python foodopt.py masala masala vshake poori3 --price vshake=135
python foodopt.py ghee poori1 --limit 2
python foodopt.py --demo --gap 0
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

The old keys `single` and `shake` still work in commands, price overrides and quote files. Use `poori1` and `vshake` in new quotes. The offline default for `kshake` is ₹150, based on the 18 December 2026 menu. Live quotes use the current price. Override the default if the price changes.

```powershell
python foodopt.py poori1 kshake
python foodopt.py poori1 kshake --price kshake=160
```

Repeat keys for quantities, up to eight menu units. Prices and six historical flat coupon tiers are in foodopt.py. Estimates assume all items qualify, ₹27.50 fees per order and rough tax of ₹0.78 plus 4.066% of subtotal fitted to two bills. No automatic item discounts are predicted. Higher tiers can change. Only one candidate per order count is shortlisted, including when estimates tie.

For --quotes quotes.local.json use an object mapping each alphabetically sorted basket key to [final rupees, coupon code or null]. Example below.

```json
{"masala+masala":[155.20,"EXAMPLE"],"masala":[85.10,null]}
```

Use fresh prices for each session. The script sums only complete quoted arrangements and excludes repeated coupon codes unless --reuse is supplied. It assumes repeatable fees for identical baskets. The practical choice minimises payable plus a configurable ₹15 inconvenience allowance per extra delivery. This allowance never changes the printed bill. Use --gap 0 for minimum cost alone. Quotes from separate carts may change after redemption.
