import unittest
from check_public_host import problems
H='https://www.airfordable.com'
class T(unittest.TestCase):
    def test_v2_canonical_flagged(self): self.assertEqual(problems('<link rel="canonical" href="https://v2.airfordable.com/faq/"/>',H),['canonical https://v2.airfordable.com/faq/'])
    def test_www_canonical_ok(self): self.assertEqual(problems('<link rel="canonical" href="https://www.airfordable.com/faq/"/>',H),[])
    def test_v2_sitemap_flagged(self): self.assertEqual(len(problems('<loc>https://v2.airfordable.com/sitemap-pages.xml</loc>',H)),1)
    def test_www_sitemap_ok(self): self.assertEqual(problems('<loc>https://www.airfordable.com/faq</loc>',H),[])
    def test_og_url_ok(self): self.assertEqual(problems('<meta property="og:url" content="https://www.airfordable.com/"/>',H),[])
    def test_bare_host_flagged(self): self.assertEqual(len(problems('<link rel="canonical" href="https://airfordable.com/"/>',H)),1)
if __name__=='__main__': unittest.main(verbosity=2)
