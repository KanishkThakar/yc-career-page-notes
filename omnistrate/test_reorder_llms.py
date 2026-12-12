import unittest
from reorder_llms import reorder
NAV=['https://d/a/overview/','https://d/a/setup/','https://d/a/build/']
SRC="""# Docs

> intro

## Getting Started

- [Step 2: Build](https://d/a/build/index.md): b
- [Overview](https://d/a/overview/index.md)
- [Step 1: Setup](https://d/a/setup/index.md): s
"""
class T(unittest.TestCase):
    def setUp(self): self.out=reorder(SRC,NAV)
    def test_header_kept(self): self.assertTrue(self.out.startswith('# Docs'))
    def test_nav_order(self):
        i=[self.out.index(x) for x in ('a/overview/','a/setup/','a/build/')]; self.assertEqual(i,sorted(i))
    def test_overview_named(self): self.assertIn('[Getting Started: Overview]',self.out)
    def test_descriptions_kept(self): self.assertIn('index.md): s',self.out); self.assertIn('index.md): b',self.out)
    def test_unknown_urls_last(self):
        out=reorder(SRC.replace('- [Step 1','- [X](https://d/zz/index.md)\n- [Step 1'),NAV); self.assertGreater(out.index('d/zz/'),out.index('a/build/'))
if __name__=='__main__': unittest.main(verbosity=2)
