import unittest
from check_head import problems
P = 'https://www.strac.io/pricing'
GOOD = '<html><head><title>Strac Pricing</title><link href="https://www.strac.io/pricing" rel="canonical"/></head><body><div class="sp-page"><style>.sp-page{}</style></div></body></html>'

class T(unittest.TestCase):
    def test_good_page_passes(self):
        self.assertEqual(problems(GOOD, P), [])
    def test_png_canonical_fails(self):
        h = GOOD.replace('https://www.strac.io/pricing"', 'https://cdn.prod.website-files.com/x/6a0f_pricing-og.png"')
        self.assertTrue(any('off-page' in p for p in problems(h, P)))
    def test_canonical_to_other_page_fails(self):
        h = GOOD.replace('/pricing" rel', '/" rel')
        self.assertTrue(any('another page' in p for p in problems(h, P)))
    def test_attribute_order_does_not_matter(self):
        h = GOOD.replace('<link href="https://www.strac.io/pricing" rel="canonical"/>', '<link rel="canonical" href="https://www.strac.io/pricing">')
        self.assertEqual(problems(h, P), [])
    def test_pasted_document_fails(self):
        h = GOOD.replace('<div class="sp-page">', '<html lang="en"><head><title>Strac Pricing | Build Your Data Security Quote</title></head><body><div class="sp-page">')
        ps = problems(h, P)
        self.assertTrue(any('2 <title>' in p for p in ps) and any('second <head>' in p for p in ps))
    def test_bare_glossary_title_fails(self):
        h = GOOD.replace('Strac Pricing', 'Strac').replace('/pricing', '/glossary/red-team')
        self.assertIn('title is just "Strac"', problems(h, 'https://www.strac.io/glossary/red-team'))
    def test_missing_canonical_fails(self):
        h = GOOD.replace('<link href="https://www.strac.io/pricing" rel="canonical"/>', '')
        self.assertIn('0 canonical tags', problems(h, P))
unittest.main(verbosity=1)
