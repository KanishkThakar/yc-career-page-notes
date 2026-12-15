import unittest
from vendor_normalize import canonical_map, plan, apply, RateLimited

def P(i, v): return {"id": i, "handle": f"h{i}", "vendor": v}
CAT = [P(1, "Gusti Leder studio"), P(2, "Gusti Leder studio"), P(3, "Gusti Leder Studio"),
       P(4, "Gusti Leder Shoes"), P(5, "Gusti Leder Shoes"), P(6, "Gusti Leder shoes"),
       P(7, "Gusti Leder nature"), P(8, "Oskar Stag")]

class T(unittest.TestCase):
    def test_majority_spelling_wins(self):
        m = canonical_map(CAT)
        self.assertEqual(m["Gusti Leder Studio"], "Gusti Leder studio")
        self.assertEqual(m["Gusti Leder shoes"], "Gusti Leder Shoes")
    def test_distinct_lines_untouched(self):
        m = canonical_map(CAT)
        self.assertEqual(m["Gusti Leder nature"], "Gusti Leder nature")
        self.assertEqual(m["Oskar Stag"], "Oskar Stag")
    def test_plan_only_minority(self):
        self.assertEqual(sorted(c["id"] for c in plan(CAT)), [3, 6])
    def test_idempotent(self):
        fixed = [dict(p, vendor=canonical_map(CAT)[p["vendor"]]) for p in CAT]
        self.assertEqual(plan(fixed), [])
    def test_apply_sends_gid_and_vendor(self):
        sent = []
        def gql(q, v): sent.append(v["input"]); return {"productUpdate": {"userErrors": []}}
        self.assertEqual(apply(plan(CAT), gql, log=lambda *_: None), 2)
        self.assertIn({"id": "gid://shopify/Product/3", "vendor": "Gusti Leder studio"}, sent)
    def test_retries_429_with_backoff(self):
        calls, waits = [0], []
        def gql(q, v):
            calls[0] += 1
            if calls[0] < 3: raise RateLimited()
            return {"productUpdate": {"userErrors": []}}
        apply(plan(CAT)[:1], gql, sleep=waits.append, log=lambda *_: None)
        self.assertEqual(waits, [1, 2])
    def test_gives_up(self):
        def gql(q, v): raise RateLimited()
        with self.assertRaises(RuntimeError):
            apply(plan(CAT)[:1], gql, sleep=lambda s: None, log=lambda *_: None)
    def test_user_errors_raise(self):
        def gql(q, v): return {"productUpdate": {"userErrors": [{"field": ["vendor"], "message": "bad"}]}}
        with self.assertRaises(ValueError):
            apply(plan(CAT)[:1], gql, log=lambda *_: None)

if __name__ == "__main__":
    unittest.main(verbosity=0)
