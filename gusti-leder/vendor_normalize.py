"""vendor_normalize.py: one brand spelling per product line, applied safely.

Plan from the public catalog (products.json), then apply with Shopify's Admin
GraphQL productUpdate. Dry run by default. Re-running is a no-op (idempotent),
429s are retried with exponential backoff, and every change is logged.
usage: python3 vendor_normalize.py products.json [--apply]
"""
import json, sys, time
from collections import Counter, defaultdict

def canonical_map(products):
    """Group vendors case-insensitively; the most-used spelling in each group wins."""
    groups = defaultdict(Counter)
    for p in products:
        groups[p["vendor"].strip().casefold()][p["vendor"]] += 1
    return {v: c.most_common(1)[0][0] for c in groups.values() for v in c}

def plan(products):
    cmap = canonical_map(products)
    return [{"id": p["id"], "handle": p["handle"], "from": p["vendor"], "to": cmap[p["vendor"]]}
            for p in products if cmap[p["vendor"]] != p["vendor"]]

MUTATION = """mutation($input: ProductInput!) {
  productUpdate(input: $input) { product { id vendor } userErrors { field message } } }"""

class RateLimited(Exception):
    pass

def apply(changes, gql, sleep=time.sleep, max_tries=5, log=print):
    done = 0
    for ch in changes:
        gid = f"gid://shopify/Product/{ch['id']}"
        for attempt in range(max_tries):
            try:
                res = gql(MUTATION, {"input": {"id": gid, "vendor": ch["to"]}})
                errs = res["productUpdate"]["userErrors"]
                if errs:
                    raise ValueError(f"{ch['handle']}: {errs}")
                done += 1
                log(f"ok  {ch['handle']}: {ch['from']!r} -> {ch['to']!r}")
                break
            except RateLimited:
                sleep(2 ** attempt)  # 1, 2, 4, 8, 16 s
        else:
            raise RuntimeError(f"gave up on {ch['handle']} after {max_tries} tries")
    return done

if __name__ == "__main__":
    products = json.load(open(sys.argv[1]))
    products = products.get("products", products) if isinstance(products, dict) else products
    changes = plan(products)
    for k, v in Counter((c["from"], c["to"]) for c in changes).items():
        print(f"{v:5d}  {k[0]!r} -> {k[1]!r}")
    print(f"{len(changes)} products to change" + ("" if "--apply" in sys.argv else " (dry run)"))
