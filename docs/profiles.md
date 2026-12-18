# Restaurant profiles

From the repository root, run these once to create and inspect your private configuration.

```powershell
python foodopt.py --init-config
python foodopt.py --profiles
python foodopt.py --show-profile --profile dinner
```

The CLI reads config.local.json beside the script when present. Otherwise it reads [config.example.json](../config.example.json). The local file is a full replacement. Initialisation never overwrites it. Edit only the local copy. No live prices, tokens, credentials or street addresses belong in either file.

## Add lunch

Add the following member inside profiles, alongside dinner. Replace the fictional ID, city, restaurant name and exact menu labels with the ones returned by the provider. Obtain the restaurant ID from a read-only restaurant lookup. Do not create a cart for discovery.

```json
{
  "lunch": {
    "restaurant": {"id": 42, "name": "Example Kitchen", "city": "Example City"},
    "menu": {"biryani": "Vegetable Biryani", "bucket": "Vegetable Bucket Biryani"},
    "aliases": {"bir": "biryani"},
    "preferences": {"max_orders": 2, "max_test_carts": 3}
  }
}
```

Use lowercase command keys starting with a letter. Digits, hyphens and underscores may follow. Aliases must reference a canonical key and cannot replace one. To change the default edit default_profile. Use the same canonical key for the same dish at a restaurant across profiles. Choose a new key when a portion or recipe changes.

```shell
python foodopt.py --profile lunch --show-profile
python foodopt.py --profile lunch biryani bucket
python foodopt.py --profile lunch biryani bucket --history
```

The second command starts a session only. For an authorised live comparison use Copilot instead.

```text
/zomato-optimizer lunch biryani bucket
```

## Preferences and compatibility

Individual profile preferences override global preferences. The maximum units and number of orders are capped at eight for combinatorial cost. The test cart budget can be reduced from six. The session lifetime is in seconds. payment_method is for cart quotation only. Use a value supported by the provider. No payment is initiated.

History keys include the restaurant ID and sorted item quantities. Profiles sharing an ID share matching history. Delivery addresses are never stored, so a change in delivery location can affect comparisons. [history.schema.json](../history.schema.json) maps v1 unscoped records to their original restaurant. Leave it unchanged. Existing SQLite records need no conversion.

Offline mode reads offline.local.json or [offline.example.json](../offline.example.json) independently. To estimate another profile offline, copy the example to offline.local.json and change profile, restaurant_id, prices, tiers, fee, tax_base, tax_rate and delivery_preference. Only one offline ruleset is active at a time. Mismatched restaurant or profile settings stop the estimate. The synthetic demo ignores private configuration. Re-run setup for any live session started before this change.

## Upgrading the original profile

The original Aariyaas Grand breakfast profile is now called dinner. FoodOpt translates the old name in memory when dinner is absent, leaving your local files untouched. If both profiles exist, your own naming and default take precedence. Use the new name for explicit commands. History follows the restaurant ID, so no database migration is necessary.
