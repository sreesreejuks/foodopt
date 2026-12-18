"""Read and validate restaurant configuration. No provider calls or price data."""
import json
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXAMPLE = ROOT / 'config.example.json'
LOCAL = ROOT / 'config.local.json'
SESSION = Path('session.local.json')
MENU_FILE = Path('menu.local.json')
QUOTE_FILE = Path('quotes.local.json')
# Resource ceilings bound combinatorial work and remote side effects.
UNIT_CAP = 8
CART_CAP = 6


def unique_fields(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise ValueError(f'Duplicate configuration key: {name}')
        obj[name] = value
    return obj


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_fields)


def check_keys(values, label):
    if not isinstance(values, dict) or any(
        not re.fullmatch(r'[a-z][a-z0-9_-]*', key) for key in values
    ):
        raise ValueError(f'Invalid {label} keys. Use lowercase command names.')


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class Profile:
    name: str
    restaurant: dict
    menu: dict
    aliases: dict
    preferences: dict

    def canonical(self, key):
        return self.aliases.get(key, key)

    def items(self, keys):
        keys = [self.canonical(k) for k in keys]
        maximum = self.preferences['max_units']
        if not 1 <= len(keys) <= maximum or set(keys) - self.menu.keys():
            raise ValueError(f'Choose 1-{maximum} units from {", ".join(self.menu)}')
        return keys


def resolve(config, name=None):
    profiles = config['profiles']
    check_keys(profiles, 'profile')
    name = name or config['default_profile']
    if config['default_profile'] not in profiles or name not in profiles:
        raise ValueError('Unknown profile. Choose from ' + ', '.join(profiles))
    entry = profiles[name]
    restaurant = entry['restaurant']
    if (type(restaurant['id']) is not int or restaurant['id'] <= 0
            or not all(nonempty(restaurant[k]) for k in ('name', 'city'))):
        raise ValueError('Restaurant requires a positive numeric ID, name and city')
    menu = entry['menu']
    aliases = entry.get('aliases', {})
    check_keys(menu, 'menu')
    check_keys(aliases, 'alias')
    if not menu or not all(map(nonempty, menu.values())):
        raise ValueError('Each menu key must name an exact dish')
    if set(menu) & set(aliases) or set(aliases.values()) - menu.keys():
        raise ValueError('Aliases must be distinct and target existing menu keys')
    prefs = {**config['preferences'], **entry.get('preferences', {})}
    for key, cap in [('max_units', UNIT_CAP), ('max_orders', UNIT_CAP),
                     ('max_test_carts', CART_CAP), ('session_seconds', None)]:
        n = prefs[key]
        if type(n) is not int or n < 1 or (cap and n > cap):
            raise ValueError(f'Invalid {key} (positive integer, ceiling {cap or "unset"})')
    if not nonempty(prefs['payment_method']):
        raise ValueError('Missing payment method for quotations')
    return Profile(name, restaurant, menu, aliases, prefs)


def profile_name(name, restaurant_id):
    for rule in read_json(ROOT / 'profile-renames.json'):
        if rule['from'] == name and rule['restaurant_id'] == restaurant_id:
            return rule['to']
    return name


def configuration(path=None):
    source = path or (LOCAL if LOCAL.exists() else EXAMPLE)
    config = read_json(source)
    if not config['profiles']:
        raise ValueError('At least one restaurant profile is required')
    profiles = config['profiles']
    for old in list(profiles):
        new = profile_name(old, profiles[old]['restaurant']['id'])
        if new not in profiles:
            profiles[new] = profiles.pop(old)
            if config['default_profile'] == old:
                config['default_profile'] = new
    for name in config['profiles']:
        resolve(config, name)
    return config


def load(name=None, *, path=None):
    return resolve(configuration(path), name)


def initialise():
    with LOCAL.open('x', encoding='utf-8') as output:
        output.write(EXAMPLE.read_text(encoding='utf-8'))
