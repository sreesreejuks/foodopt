# FoodOpt

Compare one delivery with several smaller orders for the same meal. FoodOpt ranks complete cart quotes by **final amount payable**, including fees and taxes. It never places an order.

[Quick start](#quick-start) · [Architecture](docs/architecture.md) · [MCP setup](docs/mcp-setup.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Quick start

Use Git and Python 3.11 or newer. The calculator uses the Python standard library. No package installation, account, AI subscription or API key is required for the example.

```shell
git clone https://github.com/sreesreejuks/foodopt.git
cd foodopt
python example.py
python -m unittest discover -v
```

On Windows replace python with py if needed. On Linux or macOS use python3. The example runs in memory with synthetic quotes and leaves your cart and history untouched.

| Same two dishes | Synthetic payable |
|---|---:|
| One cart | ₹215.00 |
| Two carts | ₹90.00 + ₹110.00 |
| Saving | **₹15.00** |

To explore a larger example run `python offline.py --demo --limit 6`. It enumerates 203 arrangements. Only three have complete sample quotes. Offline estimates use fixed assumptions and may be stale. They never supply prices for a live recommendation.

## How it works

![FoodOpt architecture with local and remote components](docs/architecture.svg)

1. Provide the exact items, quantities, available menu and stock. The planner enumerates unique splits for up to eight units, with three deliveries by default.
2. Shortlist baskets by balancing menu subtotals. A comparison requests at most six distinct baskets. Only the client can obtain quotes.
3. Compare final amounts in integer paise. Reject incomplete runs and repeated promo codes within a split. Prefer fewer deliveries only when totals tie.
4. Show the cheapest validated split and compare it with a single delivery. Unquoted combinations might be cheaper. Separate quotes can change after an offer is redeemed.

See the [data flow and CLI contract](docs/architecture.md) for the full protocol.

## Choose a restaurant

The [example configuration](config.example.json) keeps the original breakfast menu working. No Python or prompt edits are needed to change it. Create your Git-ignored local copy once.

```shell
python foodopt.py --init-config
python foodopt.py --profiles
python foodopt.py --show-profile --profile breakfast
```

Use the [profile guide](docs/profiles.md) to add another restaurant, change menu shortcuts or adjust limits. Live prices always come from the provider.

## Optional Zomato MCP testing

**Check permission first.** [Zomato’s published terms](https://github.com/Zomato/mcp-server-manifest#disclaimer) describe testing-only access and restrict third-party apps. Contact Zomato before connecting an integration. This independent project does not grant service access.

The [VS Code setup guide](docs/mcp-setup.md) covers Copilot, OAuth, the optional Node.js bridge, a read-only test and troubleshooting. The [prompt](.github/prompts/zomato-optimizer.prompt.md) uses the selected profile, defaulting to the Aariyaas Grand example in Kottayam. After authorised setup, use Copilot Agent chat from this folder.

```text
/zomato-optimizer breakfast masala kshake
/zomato-optimizer 2 masala, 1 poori3, 1 vshake
```

Cart testing requires your approval and can replace your active cart. Keep checkout disabled. If a provider call fails, stop and check the app. Verify each total before purchasing.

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

## Local history

Successful CLI comparisons save quotes in a local SQLite file. Use the same item quantities in any order to see the last quote and last recorded payment.

```shell
python foodopt.py masala kshake --history
```

Only after paying, record the actual combined bill in rupees. Replace the example amount below. Each invocation logs one local payment record. It cannot transfer money.

```shell
python foodopt.py masala kshake --paid 180.00
```

History uses the recording time in IST. It matches item keys and quantities within one restaurant context. The previous split, charges and discounts can change. History never affects ranking. The unencrypted database and temporary files belong on your own machine. Read [data handling](SECURITY.md) before sharing anything.

## Licence

[MIT](LICENSE) covers this project’s code. Third-party services, brands and data remain subject to their respective owners’ terms.
