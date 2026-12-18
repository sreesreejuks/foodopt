from decimal import Decimal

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
